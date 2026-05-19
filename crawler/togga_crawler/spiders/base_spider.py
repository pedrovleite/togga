import logging
import os
import re
from urllib.parse import urljoin

import psycopg2
import scrapy

from parsers.acordao_parser import parse_acordao
from parsers.index_parser import parse_index_page
from togga_crawler import cursor_debug
from togga_crawler.delta_mode_logic import (
    DEFAULT_DELTA_THRESHOLD_PCT,
    DEFAULT_LOOKBACK_BUFFER,
    compute_cursor_mode,
)
from togga_crawler.full_pass_logic import compute_full_pass_decision

logger = logging.getLogger(__name__)


class BaseDGSISpider(scrapy.Spider):
    """Base spider for scraping acordaos from DGSI.pt courts.

    Subclasses must define:
        name: str           - spider name
        tribunal: str       - tribunal code (e.g. "STJ")
        base_url: str       - base DGSI URL (e.g. "https://www.dgsi.pt/jstj.nsf")
        view_id: str        - DGSI view identifier for the index listing

    Two-phase crawl (PRD backfill US-2.1/2.2/4.1):

      A normal run emite duas streams paralelas:

      1. **Phase delta** (sempre activa) — Start=1, até DEFAULT_DELTA_PAGES
         páginas no topo. Apanha publicações novas que aparecem no DGSI em
         posições baixas (índice ordenado por data desc). Não toca no cursor.

      2. **Phase continue** (só se ainda há backfill) — Start=cursor.last_start,
         continua o backfill incremental. Cursor avança e marca full_pass
         quando atinge o fim. Após `last_completed_full_pass_at` ficar
         preenchido, Phase continue desliga automaticamente — daí em
         diante só corre Phase delta nocturna (US-4.1).

      Overrides:
        -a delta_pages=N      — só Phase delta de N páginas (não toca cursor).
        -a mode=update        — alias para delta_pages=1.
        -a start_from=N       — Phase continue arranca em N (em vez do cursor).
        -a two_phase=false    — desliga Phase delta, força só continue.
        -a force_backfill=true — ignora full_pass e força Phase continue.
    """

    tribunal: str = ""
    base_url: str = ""
    view_id: str = ""

    custom_settings = {
        "DOWNLOAD_DELAY": 2.0,
        "CONCURRENT_REQUESTS": 1,
        "RANDOMIZE_DOWNLOAD_DELAY": True,
    }

    # Post priority-fix (PR #114): cada page parse demora ~2.5min porque
    # esperamos pelos 100 details antes do next-index. Persist a cada 5
    # pages = 12.5 min, mas o watchdog mata @ 10min. Baixar para 2 pages
    # = ~5min entre persists, dá margem ao watchdog e checkpoints mais
    # frequentes (menos perda de progresso em SIGTERM).
    PERSIST_EVERY_N_PAGES = 2
    DEFAULT_DELTA_PAGES = 10  # ~99 acórdãos/página → ~990 acórdãos no topo
    # Quando DGSI dá timeout fatal num next-index (RETRY_TIMES exhausted),
    # saltamos Start+99 para preservar a chain de paginação. Cap previne
    # runaway: até 5 fallbacks = max 495 positions skipped por run.
    MAX_INDEX_FALLBACKS = 5

    def __init__(self, *args, limit=None, mode=None, start_from=None,
                 delta_pages=None, two_phase="true", force_backfill="false",
                 audit_urls_file=None,
                 **kwargs):
        super().__init__(*args, **kwargs)
        self.limit = int(limit) if limit else None
        self.mode = mode  # "update" = only first index page (alias for delta_pages=1)
        self._count = 0

        self._start_from_override = int(start_from) if start_from else None

        # Audit mode: skip walk do índice por completo, processa só uma
        # lista pré-construída de URLs detail. Usado pelo
        # `scripts/audit_coverage.py` para apanhar items que ficaram
        # missing por causa do bug de paginação instável do DGSI (items
        # que deslizam entre Start=N windows). O ficheiro tem 1 URL
        # absoluto por linha. Cursor / full_pass logic não corre.
        self._audit_urls_file = audit_urls_file

        # delta_pages=N força modo "delta-only" (não toca o cursor).
        # Usado pelo daily-update.py e por re-runs manuais focados no topo.
        # Se definido, two_phase é ignorado — não há phase continue.
        if delta_pages is not None:
            self._delta_pages_override = int(delta_pages)
        elif mode == "update":
            self._delta_pages_override = 1
        else:
            self._delta_pages_override = None

        # Two-phase é default. False só para casos especiais (debug, etc.).
        self._two_phase = str(two_phase).lower() != "false"
        self._force_backfill = str(force_backfill).lower() == "true"

        self._initial_start = 1
        # _max_start_seen é o max Start visto pela Phase continue
        # apenas — é o que avança o cursor para a próxima run. A Phase
        # delta vê sempre os mesmos números (1..delta_pages*99) e não
        # deve mexer no progress do backfill.
        self._max_start_seen = 1
        self._max_start_persisted = 1
        # Para diagnóstico/log; rastreia ambas as fases.
        self._max_start_any_phase = 1
        self._index_pages_seen_continue = 0
        self._delta_pages_visited = 0
        # Story 4.2: contador de inserts_new neste run, populado pela
        # pipeline a cada item processado. Lido em _persist_cursor para
        # decidir a sequência de zero_inserts consecutivos.
        self._run_inserts_count = 0
        self._reached_end_of_index = False
        # Story 1.1: run_id estável por instância, correlaciona persist
        # events com next_page events no NDJSON debug log.
        self._cursor_debug_run_id = cursor_debug.new_run_id()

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

    def _read_cursor_full(self) -> dict:
        """Read cursor state + decide mode (delta vs backfill).

        Story 1.1: usa `coverage_pct` + `had_full_pass` para escolher
        entre delta-only (`cursor_start = max(0, last_start - LOOKBACK_BUFFER)`)
        e backfill clássico. Env `DELTA_ONLY_ENABLED=0` força backfill
        (kill-switch para rollback).

        Returns dict with keys:
          last_start: int — cursor de backfill clássico
          cursor_start: int — onde este run vai começar (depende do modo)
          mode: str — "delta" | "backfill"
          had_full_pass: bool
        """
        if self._start_from_override is not None:
            logger.info("%s: cursor override start_from=%d",
                        self.tribunal, self._start_from_override)
            return {
                "last_start": self._start_from_override,
                "cursor_start": self._start_from_override,
                "mode": "backfill",
                "had_full_pass": False,
            }

        conn = self._db_conn()
        if conn is None:
            return {"last_start": 1, "cursor_start": 1, "mode": "backfill",
                    "had_full_pass": False}
        try:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT cc.last_start, cc.last_completed_full_pass_at,
                           cc.estimated_universe_size,
                           (SELECT COUNT(*) FROM acordaos a
                              WHERE a.tribunal = cc.tribunal
                                AND a.removed_at IS NULL)
                    FROM crawl_cursor cc WHERE cc.tribunal = %s
                    """,
                    (self.tribunal,),
                )
                row = cur.fetchone()
                last_start = row[0] if row and row[0] and row[0] > 0 else 1
                had_full_pass = bool(row and row[1]) if row else False
                universe_size = row[2] if row else None
                count_in_db = row[3] if row else 0

                cur.execute(
                    """
                    INSERT INTO crawl_cursor (tribunal, last_start, last_run_started_at, updated_at)
                    VALUES (%s, %s, NOW(), NOW())
                    ON CONFLICT (tribunal) DO UPDATE
                    SET last_run_started_at = NOW(), updated_at = NOW()
                    """,
                    (self.tribunal, last_start),
                )
            conn.commit()

            coverage_pct = (
                (count_in_db / universe_size) * 100.0
                if universe_size and universe_size > 0
                else None
            )
            delta_only_enabled = (
                os.environ.get("DELTA_ONLY_ENABLED", "1").strip() != "0"
            )
            try:
                lookback_buffer = int(
                    os.environ.get("DELTA_LOOKBACK_BUFFER", DEFAULT_LOOKBACK_BUFFER)
                )
            except ValueError:
                lookback_buffer = DEFAULT_LOOKBACK_BUFFER

            cursor_start, mode = compute_cursor_mode(
                last_start=last_start,
                coverage_pct=coverage_pct,
                had_full_pass=had_full_pass,
                delta_only_enabled=delta_only_enabled,
                lookback_buffer=lookback_buffer,
            )

            logger.info(
                "%s: [mode: %s] cursor_start=%d last_start=%d "
                "coverage=%s%% full_pass=%s delta_enabled=%s",
                self.tribunal, mode, cursor_start, last_start,
                f"{coverage_pct:.1f}" if coverage_pct is not None else "?",
                had_full_pass, delta_only_enabled,
            )

            return {
                "last_start": last_start,
                "cursor_start": cursor_start,
                "mode": mode,
                "had_full_pass": had_full_pass,
            }
        except Exception as e:
            logger.warning(
                "crawl_cursor: read failed (%s) — defaulting to 1", e
            )
            return {"last_start": 1, "cursor_start": 1, "mode": "backfill",
                    "had_full_pass": False}
        finally:
            conn.close()

    def _persist_cursor(self, *, finished=False):
        """Persiste o estado do cursor da Phase continue.

        PRD backfill US-2.1: deixa de resetar para 1 após full_pass.
        Em vez disso preserva `_max_start_seen` (que reflecte o fim do
        índice visitado pela Phase continue). O sinal `full_pass` é
        registado em `last_completed_full_pass_at` e a Phase delta
        encarrega-se de apanhar publicações novas no topo a partir
        daí — não precisamos resetar.
        """
        # Só persiste se houve actividade de Phase continue. Modo
        # delta-only explícito (delta_pages_override) não toca cursor.
        if self._delta_pages_override is not None:
            return

        conn = self._db_conn()
        if conn is None:
            return
        try:
            inserts_this_run = getattr(self, "_run_inserts_count", 0)

            # Story 4.2: full_pass DB-driven.
            # Só conta para `consecutive_zero_inserts` se este run chegou
            # ao fim do índice (last_start >= estimated_universe_size).
            # Runs aborted (timeout, itemcount cap antes do fim) NÃO tocam
            # o contador. `full_pass` só marca após 2 runs consecutivos.
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT consecutive_zero_inserts, estimated_universe_size,
                           last_completed_full_pass_at, last_start,
                           max_cursor_jump_per_persist
                    FROM crawl_cursor WHERE tribunal = %s
                    """,
                    (self.tribunal,),
                )
                row = cur.fetchone()
            prev_consecutive = row[0] if row and row[0] is not None else 0
            universe_size = row[1] if row else None
            had_full_pass = bool(row[2]) if row and row[2] else False
            prev_last_start = row[3] if row and row[3] else 1
            max_jump = row[4] if row and row[4] else 1000

            # Story 1.1 safety: em delta mode, `_max_start_seen` arranca
            # em `cursor_start = last_start - LOOKBACK`. Se o run terminou
            # cedo (timeout, cap), `_max_start_seen` pode ficar abaixo do
            # high water mark anterior. NUNCA regredir o cursor — usar
            # max do que vimos contra o que já estava persistido.
            new_start = max(self._max_start_seen, prev_last_start)
            jump = new_start - prev_last_start

            cursor_debug.emit(
                "persist",
                spider=self.tribunal,
                run_id=self._cursor_debug_run_id,
                prev_last_start=prev_last_start,
                max_start_seen=self._max_start_seen,
                new_start=new_start,
                jump=jump,
                inserts_this_run=inserts_this_run,
                reached_end_hint=self._reached_end_of_index,
                finished=finished,
            )

            # Story 1.3 hard limit: rejeita advance > max_cursor_jump_per_persist.
            # Bypass se:
            #  - prev_last_start == 0/1 (first-ever run — bootstrap legítimo)
            #  - jump <= 0 (full_pass reset ou no-op — não é advance)
            # Quando bloqueia, mantém prev_last_start no DB (cursor não anda),
            # emite NDJSON `jump_rejected` + logger.error e RETORNA sem
            # tocar mais nada. O re-run subsequente vai re-tentar e o
            # operador vê o evento no cursor-debug-*.log.
            if jump > max_jump and prev_last_start > 1:
                logger.error(
                    "%s: cursor jump BLOCKED — prev=%d, attempted=%d, "
                    "jump=%d > max=%d (run_id=%s)",
                    self.tribunal, prev_last_start, new_start, jump,
                    max_jump, self._cursor_debug_run_id,
                )
                cursor_debug.emit(
                    "jump_rejected",
                    spider=self.tribunal,
                    run_id=self._cursor_debug_run_id,
                    prev_last_start=prev_last_start,
                    attempted_new_start=new_start,
                    jump=jump,
                    max_allowed=max_jump,
                    max_start_seen=self._max_start_seen,
                    reached_end_hint=self._reached_end_of_index,
                )
                return

            new_consecutive, should_mark_full_pass = compute_full_pass_decision(
                new_start=new_start,
                inserts_this_run=inserts_this_run,
                prev_consecutive=prev_consecutive,
                universe_size=universe_size,
                had_full_pass=had_full_pass,
                reached_end_hint=self._reached_end_of_index,
            )
            reached_end = self._reached_end_of_index or (
                universe_size is not None and new_start >= universe_size
            )

            sets = [
                "last_start = %s",
                "consecutive_zero_inserts = %s",
                "updated_at = NOW()",
            ]
            params = [new_start, new_consecutive]

            if finished:
                sets.append("last_run_finished_at = NOW()")
            if should_mark_full_pass:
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
                "%s: cursor persisted (last_start=%d, inserts=%d, "
                "reached_end=%s, consecutive_zero=%d, marked_full_pass=%s)",
                self.tribunal, new_start, inserts_this_run,
                reached_end, new_consecutive, should_mark_full_pass,
            )
        except Exception as e:
            logger.warning("%s: cursor persist failed (%s)", self.tribunal, e)
        finally:
            conn.close()

    def closed(self, reason):
        """Scrapy hook called once the spider is done — final cursor flush.
        Skipped in delta-only override mode (cursor é só para backfill).
        Audit mode também skipa: não tocou no índice, cursor stays como está.
        """
        if self._delta_pages_override is None and not self._audit_urls_file:
            self._persist_cursor(finished=True)
        logger.info(
            "%s spider closed (reason=%s, max_start_seen=%d, "
            "max_any_phase=%d, delta_pages_visited=%d, "
            "delta_only=%s, two_phase=%s)",
            self.tribunal, reason, self._max_start_seen,
            self._max_start_any_phase, self._delta_pages_visited,
            self._delta_pages_override is not None, self._two_phase,
        )

    # ---------------- crawling ----------------

    def start_requests(self):
        """Begin crawling.

        Modos:
        - `audit_urls_file=PATH` (CLI): processa só URLs do ficheiro,
          sem walk do índice. Cursor / full_pass intactos.
        - `delta_pages=N` (CLI): só Phase delta de N páginas, sem
          tocar cursor.
        - Two-phase (default): emite Phase delta (Start=1) +
          opcionalmente Phase continue (Start=last_start). Phase
          continue só corre se ainda não houve full_pass (ou
          force_backfill=true).
        - `two_phase=false`: só Phase continue (debug/manual).
        """
        # --- Modo audit: bypass walk, processa URLs explícitos ---
        if self._audit_urls_file:
            self.crawl_mode = "audit"
            n = 0
            with open(self._audit_urls_file) as f:
                for line in f:
                    url = line.strip()
                    if not url or url.startswith("#"):
                        continue
                    n += 1
                    yield scrapy.Request(
                        url,
                        callback=self.parse_acordao,
                        priority=10,
                        dont_filter=True,
                    )
            logger.info(
                "%s: audit mode — %d URLs queued from %s",
                self.tribunal, n, self._audit_urls_file,
            )
            return

        # --- Modo delta-only explícito (compat retro) ---
        if self._delta_pages_override is not None:
            self._initial_start = 1
            self._max_start_seen = 1
            self._max_start_any_phase = 1
            self.crawl_mode = "delta"  # Story 3.4: regista ingestion_lag
            logger.info(
                "%s: delta-only run — Start=1, cap %d page(s)",
                self.tribunal, self._delta_pages_override,
            )
            url = f"{self.base_url}?OpenDatabase&Start=1"
            yield scrapy.Request(
                url,
                callback=self.parse_index,
                meta={"phase": "delta_only"},
                dont_filter=True,
            )
            return

        # --- Modo normal (two-phase) ---
        cursor_info = self._read_cursor_full()
        last_start = cursor_info["last_start"]
        cursor_start = cursor_info["cursor_start"]
        mode = cursor_info["mode"]
        had_full_pass = cursor_info["had_full_pass"]
        # Story 3.4: expor `crawl_mode` ao pipeline para condicionar o
        # cálculo de ingestion_lag_seconds (só em delta — em backfill o
        # lag é artificial enorme).
        self.crawl_mode = mode

        # Story 1.1: Phase continue corre em ambos os modos:
        #   - backfill: Start=last_start (avança o cursor)
        #   - delta:    Start=cursor_start (= last_start - LOOKBACK_BUFFER)
        # force_backfill mantém-se como override de emergência.
        run_continue = mode in ("backfill", "delta") or self._force_backfill

        self._initial_start = cursor_start
        self._max_start_seen = cursor_start
        self._max_start_any_phase = max(1, cursor_start)

        # Phase delta (sempre activa em modo two-phase).
        if self._two_phase:
            logger.info(
                "%s: phase delta — Start=1, cap %d page(s)",
                self.tribunal, self.DEFAULT_DELTA_PAGES,
            )
            yield scrapy.Request(
                f"{self.base_url}?OpenDatabase&Start=1",
                callback=self.parse_index,
                meta={"phase": "delta"},
                dont_filter=True,
            )

        # Phase continue (só se há backfill por fazer ou se two_phase
        # está desligado — único request neste caso).
        #
        # Story 5.2 fix: usar `cursor_start`, não `last_start`. Em backfill
        # mode são iguais (cursor_start == last_start); em delta mode
        # cursor_start = max(0, last_start - LOOKBACK_BUFFER), portanto o
        # spider arranca o scan com margem para capturar publicações já
        # vistas (caso o tribunal tenha retroactivamente alterado posições)
        # mas sem fazer full re-scan. Bug original: hardcode de
        # `last_start` ignorava completamente o lookback computado.
        if run_continue:
            phase = "continue" if self._two_phase else "continue_only"
            logger.info(
                "%s: phase %s — Start=%d (mode=%s, last_start=%d)",
                self.tribunal, phase, cursor_start, mode, last_start,
            )
            yield scrapy.Request(
                f"{self.base_url}?OpenDatabase&Start={cursor_start}",
                callback=self.parse_index,
                meta={"phase": phase},
                dont_filter=True,
            )
        else:
            logger.info(
                "%s: full_pass=%s, force_backfill=%s — skipping phase continue",
                self.tribunal, had_full_pass, self._force_backfill,
            )

    def parse_index(self, response):
        """Parse the index page: extract acordao links and follow pagination."""
        phase = response.meta.get("phase", "delta")
        links = parse_index_page(response)

        # Track current Start to know how far we've paginated.
        current_start = 1
        m = re.search(r"Start=(\d+)", response.url)
        if m:
            current_start = int(m.group(1))

        # Só Phase continue avança o cursor — Phase delta vê sempre o
        # topo e não é representativa do progresso do backfill.
        if phase in ("continue", "continue_only"):
            if current_start > self._max_start_seen:
                self._max_start_seen = current_start
        if current_start > self._max_start_any_phase:
            self._max_start_any_phase = current_start

        # Empty index page → fim da paginação. Só relevante para Phase
        # continue (Phase delta termina por cap, não por fim de índice).
        if not links:
            logger.info(
                "%s: index page at Start=%d (phase=%s) returned no acordao links.",
                self.tribunal, current_start, phase,
            )
            if phase in ("continue", "continue_only"):
                self._reached_end_of_index = True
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
            # Priority 10 (HIGH): garante que details são processados antes
            # do próximo index. Sem isto, Scrapy LIFO + queue mete next-index
            # à frente de 100 details ainda por correr → cursor corre à frente
            # dos items e quando CLOSESPIDER_TIMEOUT bate, ~99% dos details
            # ficam na queue e morrem. Root cause do coverage gap.
            yield scrapy.Request(
                full_url, callback=self.parse_acordao,
                dont_filter=False, priority=10,
            )

        # Cap por fase
        if phase in ("delta", "delta_only"):
            self._delta_pages_visited += 1
            cap = (self._delta_pages_override
                   if phase == "delta_only"
                   else self.DEFAULT_DELTA_PAGES)
            if self._delta_pages_visited >= cap:
                logger.info(
                    "%s: phase %s cap reached (%d page(s)) — stopping pagination.",
                    self.tribunal, phase, cap,
                )
                return
        else:
            self._index_pages_seen_continue += 1
            if (self._index_pages_seen_continue % self.PERSIST_EVERY_N_PAGES) == 0:
                self._persist_cursor()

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

        # Story 1.1: regista o universo de Start values descobertos na
        # página + qual o picked (best_href) + se a response veio da cache.
        # Crítico para H5 (HTTPCACHE poison) e H2 (Lotus Notes "Last page").
        if cursor_debug.is_enabled():
            all_starts = []
            for href in next_links:
                m = re.search(r"Start=(\d+)", href)
                if m:
                    all_starts.append(int(m.group(1)))
            cursor_debug.emit(
                "next_page",
                spider=self.tribunal,
                run_id=self._cursor_debug_run_id,
                phase=phase,
                current_start=current_start,
                picked_href=best_href,
                best_start=best_start,
                all_next_starts=sorted(set(all_starts)),
                next_links_count=len(next_links),
                response_from_cache=cursor_debug.response_from_cache(response),
                response_url=response.url,
            )

        if best_href:
            next_url = urljoin(response.url, best_href)
            # Priority -10 (LOW): garante que next-index só corre depois de
            # TODOS os details já yieldados estarem processados. Cursor
            # passa a avançar 1:1 com items completados.
            # `errback` apanha timeouts fatais (RETRY_TIMES exhausted) e
            # salta Start+99 para preservar paginação (ver
            # `handle_index_failure`). `fallback_count=0` inicia o
            # contador — herdado/incrementado em cada fallback.
            yield scrapy.Request(
                next_url,
                callback=self.parse_index,
                errback=self.handle_index_failure,
                meta={
                    "phase": phase,
                    "fallback_count": response.meta.get("fallback_count", 0),
                },
                dont_filter=True,
                priority=-10,
            )
            return

        # Page had acordão links but no Next pagination → natural end.
        # Story 12.2: TC/TCON/TRL hit this branch and previously fell
        # through without marking full_pass.
        logger.info(
            "%s: index page at Start=%d (phase=%s) has no further pagination — end of index.",
            self.tribunal, current_start, phase,
        )
        if phase in ("continue", "continue_only"):
            self._reached_end_of_index = True
            self._persist_cursor()

    def handle_index_failure(self, failure):
        """Errback para next-index requests que esgotaram RETRY_TIMES.

        Sem este handler, um timeout fatal numa index page mata a chain de
        paginação: spider fica sem next-index na queue, drena os details
        pendentes, fecha "finished" com cursor parado. Recovery perde
        2-3h até próximo cron slot.

        Estratégia: saltar Start+99 (a próxima página esperada). Perde os
        99 acordaos da página falhada nesta run; serão capturados na
        próxima full re-scan ou se o watchdog re-fizer recovery. Mas
        preserva o resto do slot (~4h × ~30 pos/min = ~7k positions).

        Cap em MAX_INDEX_FALLBACKS para prevenir runaway se DGSI estiver
        totalmente down (saltar 5 × 99 = 495 positions e desistir).
        """
        request = failure.request
        meta = request.meta or {}
        phase = meta.get("phase", "continue")
        fallback_count = meta.get("fallback_count", 0)

        m = re.search(r"Start=(\d+)", request.url)
        failed_start = int(m.group(1)) if m else 0

        if fallback_count >= self.MAX_INDEX_FALLBACKS:
            logger.error(
                "%s: index fallback cap reached (%d) at failed Start=%d — "
                "giving up paginação para este slot",
                self.tribunal, self.MAX_INDEX_FALLBACKS, failed_start,
            )
            cursor_debug.emit(
                "index_fallback_capped",
                spider=self.tribunal,
                run_id=self._cursor_debug_run_id,
                failed_start=failed_start,
                fallback_count=fallback_count,
                failure_type=str(failure.type.__name__) if failure.type else None,
            )
            return

        next_start = failed_start + 99
        new_url = re.sub(r"Start=\d+", f"Start={next_start}", request.url)
        logger.warning(
            "%s: next-index timeout @ Start=%d — fallback para Start=%d "
            "(fallback #%d/%d)",
            self.tribunal, failed_start, next_start,
            fallback_count + 1, self.MAX_INDEX_FALLBACKS,
        )
        cursor_debug.emit(
            "index_fallback",
            spider=self.tribunal,
            run_id=self._cursor_debug_run_id,
            failed_start=failed_start,
            next_start=next_start,
            fallback_count=fallback_count + 1,
            failure_type=str(failure.type.__name__) if failure.type else None,
        )
        return scrapy.Request(
            new_url,
            callback=self.parse_index,
            errback=self.handle_index_failure,
            meta={"phase": phase, "fallback_count": fallback_count + 1},
            dont_filter=True,
            priority=-10,
        )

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
