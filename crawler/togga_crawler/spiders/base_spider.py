import logging
import os
import re
from urllib.parse import urljoin

import psycopg2
import scrapy

from parsers.acordao_parser import parse_acordao
from parsers.index_parser import parse_index_page

logger = logging.getLogger(__name__)


class BaseDGSISpider(scrapy.Spider):
    """Base spider for scraping acordaos from DGSI.pt courts.

    Subclasses must define:
        name: str           - spider name
        tribunal: str       - tribunal code (e.g. "STJ")
        base_url: str       - base DGSI URL (e.g. "https://www.dgsi.pt/jstj.nsf")
        view_id: str        - DGSI view identifier for the index listing

    Pagination cursor (Story 11.1):
      The spider reads `crawl_cursor.last_start` for its tribunal at
      startup and resumes pagination from there. While paginating, it
      tracks the highest `Start` seen and persists it (every
      PERSIST_EVERY_N_PAGES and on close) so the next run continues
      forward instead of restarting from page 1. When the index runs
      out (an index page returns no acordao links), `last_start` is
      reset to 1 and `last_completed_full_pass_at` is stamped — the
      next run picks up newly-published acórdãos.

      Override with `-a start_from=N` for manual control.
    """

    tribunal: str = ""
    base_url: str = ""
    view_id: str = ""

    custom_settings = {
        "DOWNLOAD_DELAY": 2.0,
        "CONCURRENT_REQUESTS": 1,
        "RANDOMIZE_DOWNLOAD_DELAY": True,
    }

    PERSIST_EVERY_N_PAGES = 5

    def __init__(self, *args, limit=None, mode=None, start_from=None,
                 delta_pages=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.limit = int(limit) if limit else None
        self.mode = mode  # "update" = only first index page (alias for delta_pages=1)
        self._count = 0

        self._start_from_override = int(start_from) if start_from else None

        # delta_pages=N caps how many index pages this run will visit
        # (1 page ≈ 99 acórdãos). Used for the daily/intra-day delta
        # passes that just want the freshest acórdãos at the top of
        # the index. None = unlimited (full backfill mode).
        if delta_pages is not None:
            self._delta_pages = int(delta_pages)
        elif mode == "update":
            self._delta_pages = 1
        else:
            self._delta_pages = None

        self._initial_start = 1
        self._max_start_seen = 1
        self._max_start_persisted = 1
        self._index_pages_seen = 0
        self._reached_end_of_index = False

    # ---------------- cursor persistence ----------------

    def _db_conn(self):
        url = os.environ.get("DATABASE_URL")
        if not url:
            return None
        try:
            return psycopg2.connect(url)
        except Exception as e:
            logger.warning("crawl_cursor: cannot connect to DB (%s)", e)
            return None

    def _read_cursor(self) -> int:
        """Return the start offset to begin from. CLI override wins."""
        if self._start_from_override is not None:
            logger.info("%s: cursor override start_from=%d",
                        self.tribunal, self._start_from_override)
            return self._start_from_override

        conn = self._db_conn()
        if conn is None:
            return 1
        try:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT last_start FROM crawl_cursor WHERE tribunal = %s",
                    (self.tribunal,),
                )
                row = cur.fetchone()
                start = row[0] if row and row[0] and row[0] > 0 else 1

                cur.execute(
                    """
                    INSERT INTO crawl_cursor (tribunal, last_start, last_run_started_at, updated_at)
                    VALUES (%s, %s, NOW(), NOW())
                    ON CONFLICT (tribunal) DO UPDATE
                    SET last_run_started_at = NOW(), updated_at = NOW()
                    """,
                    (self.tribunal, start),
                )
            conn.commit()
            return start
        except Exception as e:
            logger.warning("crawl_cursor: read failed (%s) — defaulting to 1", e)
            return 1
        finally:
            conn.close()

    def _persist_cursor(self, *, finished=False):
        """Write the current cursor state to the DB. No-op if no DB."""
        conn = self._db_conn()
        if conn is None:
            return
        try:
            # If we hit the end of the index, reset to 1 so the next
            # run picks up newly-published acórdãos at the top.
            new_start = 1 if self._reached_end_of_index else self._max_start_seen

            sets = [
                "last_start = %s",
                "updated_at = NOW()",
            ]
            params = [new_start]

            if finished:
                sets.append("last_run_finished_at = NOW()")
            if self._reached_end_of_index:
                sets.append("last_completed_full_pass_at = NOW()")

            params.append(self.tribunal)
            with conn.cursor() as cur:
                cur.execute(
                    f"UPDATE crawl_cursor SET {', '.join(sets)} WHERE tribunal = %s",
                    params,
                )
            conn.commit()
            self._max_start_persisted = new_start
            logger.info(
                "%s: cursor persisted (last_start=%d, full_pass=%s)",
                self.tribunal, new_start, self._reached_end_of_index,
            )
        except Exception as e:
            logger.warning("%s: cursor persist failed (%s)", self.tribunal, e)
        finally:
            conn.close()

    def closed(self, reason):
        """Scrapy hook called once the spider is done — final cursor flush.
        Skipped in delta mode (cursor is for backfill only).
        """
        if self._delta_pages is None:
            self._persist_cursor(finished=True)
        logger.info("%s spider closed (reason=%s, max_start_seen=%d, delta=%s)",
                    self.tribunal, reason, self._max_start_seen,
                    self._delta_pages is not None)

    # ---------------- crawling ----------------

    def start_requests(self):
        """Begin crawling.

        - Backfill mode (delta_pages is None): resume from crawl_cursor.
        - Delta mode (delta_pages=N): always start at Start=1 (top of index =
          freshest acórdãos) and don't touch the cursor — delta runs are
          orthogonal to the long-running backfill cursor.
        """
        if self._delta_pages is not None:
            self._initial_start = 1
            logger.info("%s: delta run — fetching %d index page(s) from Start=1",
                        self.tribunal, self._delta_pages)
        else:
            self._initial_start = (
                self._start_from_override
                if self._start_from_override is not None
                else self._read_cursor()
            )
            logger.info("%s: backfill run — starting at Start=%d",
                        self.tribunal, self._initial_start)

        self._max_start_seen = self._initial_start
        self._max_start_persisted = self._initial_start

        url = f"{self.base_url}?OpenDatabase&Start={self._initial_start}"
        yield scrapy.Request(url, callback=self.parse_index, dont_filter=True)

    def parse_index(self, response):
        """Parse the index page: extract acordao links and follow pagination."""
        links = parse_index_page(response)

        # Track current Start to know how far we've paginated.
        current_start = 1
        m = re.search(r"Start=(\d+)", response.url)
        if m:
            current_start = int(m.group(1))
        if current_start > self._max_start_seen:
            self._max_start_seen = current_start

        # Empty index page → end of pagination. Mark for reset.
        # In delta mode we don't persist (cursor stays untouched).
        if not links:
            logger.info(
                "%s: index page at Start=%d returned no acordao links — end of index.",
                self.tribunal, current_start,
            )
            self._reached_end_of_index = True
            if self._delta_pages is None:
                self._persist_cursor()
            return

        for href in links:
            if self.limit and self._count >= self.limit:
                logger.info(
                    "Reached limit of %d acordaos. Stopping.", self.limit
                )
                return

            full_url = urljoin(self.base_url + "/", href)
            full_url = self._with_expand_section(full_url)
            self._count += 1
            yield scrapy.Request(
                full_url, callback=self.parse_acordao, dont_filter=False
            )

        self._index_pages_seen += 1
        if self._delta_pages is None and self._index_pages_seen % self.PERSIST_EVERY_N_PAGES == 0:
            self._persist_cursor()

        # Delta cap: stop paginating after N pages.
        if self._delta_pages is not None and self._index_pages_seen >= self._delta_pages:
            logger.info("%s: delta cap reached (%d page(s)) — stopping pagination.",
                        self.tribunal, self._delta_pages)
            return

        if self.limit and self._count >= self.limit:
            return

        # Look for "Next" pagination link.
        # DGSI uses ?OpenDatabase&Start=N for pagination.
        next_links = response.xpath(
            '//a[contains(@href, "Start=")]/@href'
        ).getall()

        best_start = None
        best_href = None
        for href in next_links:
            m = re.search(r"Start=(\d+)", href)
            if m:
                start_val = int(m.group(1))
                if start_val > current_start and (best_start is None or start_val < best_start):
                    best_start = start_val
                    best_href = href

        if best_href:
            next_url = urljoin(response.url, best_href)
            yield scrapy.Request(
                next_url, callback=self.parse_index, dont_filter=True
            )
            return

        # Page had acordão links but no Next pagination → natural end.
        # Story 12.2: TC/TCON/TRL hit this branch and previously fell
        # through without marking full_pass.
        logger.info(
            "%s: index page at Start=%d has no further pagination — end of index.",
            self.tribunal, current_start,
        )
        self._reached_end_of_index = True
        if self._delta_pages is None:
            self._persist_cursor()

    @staticmethod
    def _with_expand_section(url: str) -> str:
        """Append ExpandSection=1 to a DGSI URL if not already present.

        DGSI runs on Lotus Notes Domino, which collapses the "Texto
        Integral" section by default. The bare ?OpenDocument response
        only contains a label and a sentinel ("S"); the actual text is
        inlined when the request includes ExpandSection=1.
        """
        if "ExpandSection" in url:
            return url
        sep = "&" if "?" in url else "?"
        return f"{url}{sep}ExpandSection=1"

    @staticmethod
    def _strip_expand_section(url: str) -> str:
        """Inverse of _with_expand_section — for the canonical form
        stored in url_original (so the UNIQUE constraint matches old
        rows and "Ver original na DGSI" shows a clean URL).
        """
        out = re.sub(r"[?&]ExpandSection=\d+", "", url)
        out = re.sub(r"\?&", "?", out)
        return out.rstrip("?&")

    def parse_acordao(self, response):
        """Parse a single acordao page and yield an AcordaoItem."""
        from togga_crawler.items import AcordaoItem

        data = parse_acordao(response.body, self.tribunal)
        if not data:
            logger.warning("Failed to parse acordao at %s", response.url)
            return

        data["url_original"] = self._strip_expand_section(response.url)

        item = AcordaoItem()
        for key, value in data.items():
            if key in item.fields:
                item[key] = value

        yield item
