#!/usr/bin/env python3
"""
smoke_test.py

Runs a few queries to verify the index and tool calls.
"""

import os
import sqlite3
import sys

from apps.mcp_server.config.settings import Settings

DB_PATH = Settings().index_path


def test_index_exists():
    if not os.path.exists(DB_PATH):
        print(f"FAIL: Index not found at {DB_PATH}")
        sys.exit(1)
    print("PASS: Index exists")


def test_query_patient():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT name, fhir_version FROM fhir_resources WHERE name='Patient'")
    row = cur.fetchone()
    conn.close()
    if row:
        print(f"PASS: Found Patient resource (FHIR {row[1]})")
    else:
        print("FAIL: Patient resource not found")
        sys.exit(1)


def test_fts_search():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT name FROM fhir_resources_fts WHERE fhir_resources_fts MATCH 'Patient'")
    row = cur.fetchone()
    conn.close()
    if row:
        print(f"PASS: FTS search for 'Patient' returned {row[0]}")
    else:
        print("FAIL: FTS search for 'Patient' returned nothing")
        sys.exit(1)


def main():
    test_index_exists()
    test_query_patient()
    test_fts_search()
    print("All smoke tests passed.")


if __name__ == "__main__":
    main()
