#!/usr/bin/env python3
"""Index acordaos from PostgreSQL into Meilisearch for full-text search.

TODO: Implement the following:
    1. Connect to PostgreSQL (DATABASE_URL env var)
    2. Query acordaos (all or since last indexed timestamp)
    3. Transform rows into Meilisearch documents
    4. Push documents to Meilisearch in batches
    5. Configure searchable/filterable attributes
    6. Update the last-indexed watermark

Usage:
    python -m scripts.index_meilisearch
    # or with options:
    python -m scripts.index_meilisearch --full    # full reindex
    python -m scripts.index_meilisearch --since 2024-01-01
"""

import argparse
import sys


def main():
    parser = argparse.ArgumentParser(description="Index acordaos into Meilisearch.")
    parser.add_argument(
        "--full", action="store_true", help="Full reindex (ignore watermark)."
    )
    parser.add_argument(
        "--since", type=str, help="Index acordaos updated since this date (YYYY-MM-DD)."
    )
    args = parser.parse_args()

    # TODO: Implement Meilisearch indexing
    print("Meilisearch indexing is not yet implemented.")
    print(f"  --full: {args.full}")
    print(f"  --since: {args.since}")
    sys.exit(1)


if __name__ == "__main__":
    main()
