#!/usr/bin/env python3
"""Display scraping statistics from the database.

Shows counts of acordaos per tribunal, recent scraping activity,
and descritor coverage.

Usage:
    python -m scripts.stats
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def main():
    database_url = os.environ.get("DATABASE_URL")
    if not database_url:
        print("ERROR: DATABASE_URL environment variable is not set.")
        sys.exit(1)

    try:
        import psycopg2
    except ImportError:
        print("ERROR: psycopg2 is not installed. Run: pip install psycopg2-binary")
        sys.exit(1)

    conn = psycopg2.connect(database_url)
    cursor = conn.cursor()

    print("=" * 60)
    print("TOGGA CRAWLER STATISTICS")
    print("=" * 60)

    # Total acordaos
    cursor.execute("SELECT COUNT(*) FROM acordaos")
    total = cursor.fetchone()[0]
    print(f"\nTotal acordaos: {total:,}")

    # Per tribunal
    print("\nAcordaos per tribunal:")
    cursor.execute(
        "SELECT tribunal, COUNT(*) as cnt FROM acordaos "
        "GROUP BY tribunal ORDER BY cnt DESC"
    )
    for row in cursor.fetchall():
        print(f"  {row[0]}: {row[1]:,}")

    # Recent activity (last 7 days)
    print("\nRecent activity (last 7 days):")
    cursor.execute(
        "SELECT tribunal, COUNT(*) as cnt FROM acordaos "
        "WHERE created_at >= NOW() - INTERVAL '7 days' "
        "GROUP BY tribunal ORDER BY cnt DESC"
    )
    rows = cursor.fetchall()
    if rows:
        for row in rows:
            print(f"  {row[0]}: {row[1]:,} new")
    else:
        print("  No new acordaos in the last 7 days.")

    # Descritor stats
    cursor.execute("SELECT COUNT(*) FROM descritores")
    total_descritores = cursor.fetchone()[0]
    print(f"\nUnique descritores: {total_descritores:,}")

    # Top 10 descritores
    print("\nTop 10 descritores:")
    cursor.execute(
        "SELECT d.nome, COUNT(ad.acordao_id) as cnt "
        "FROM descritores d "
        "JOIN acordao_descritores ad ON d.id = ad.descritor_id "
        "GROUP BY d.id, d.nome "
        "ORDER BY cnt DESC LIMIT 10"
    )
    for row in cursor.fetchall():
        print(f"  {row[0]}: {row[1]:,}")

    # Date range
    print("\nDate range of acordaos:")
    cursor.execute(
        "SELECT MIN(data_sessao), MAX(data_sessao) FROM acordaos "
        "WHERE data_sessao IS NOT NULL"
    )
    row = cursor.fetchone()
    if row[0]:
        print(f"  Earliest: {row[0]}")
        print(f"  Latest:   {row[1]}")
    else:
        print("  No dates available.")

    print("\n" + "=" * 60)

    cursor.close()
    conn.close()


if __name__ == "__main__":
    main()
