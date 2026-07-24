"""
SQL Query Runner & Validator
=============================
Discovers every .sql file under sql/queries/, splits each file into individual
queries (delimited by '-- Q0xx:' markers), executes each one against the live
DuckDB database, and records whether it ran successfully and how many rows it
returned. This is what turns "we wrote N queries" into "we verified N queries
actually run against real data" — every query in the catalog is checked here.
"""
from __future__ import annotations
import re
import json
from pathlib import Path
from dataclasses import dataclass, asdict
from typing import List

import duckdb

from src.config.settings import DB_PATH, SQL_QUERIES_DIR, REPORTS_DIR
from src.utils.logger import get_logger

log = get_logger("database.query_runner")

QUERY_SPLIT_PATTERN = re.compile(r"--\s*(Q\d+):\s*(.*)")


@dataclass
class QueryResult:
    query_id: str
    description: str
    source_file: str
    status: str
    row_count: int
    error: str = ""


def discover_sql_files() -> List[Path]:
    return sorted(Path(SQL_QUERIES_DIR).rglob("*.sql"))


def parse_queries(sql_text: str, source_file: str) -> List[tuple[str, str, str]]:
    """Splits a .sql file into (query_id, description, sql_body) tuples using the
    '-- Q001: description' comment convention used throughout sql/queries/."""
    lines = sql_text.splitlines()
    entries = []
    current_id, current_desc, buffer = None, "", []

    def flush():
        if current_id and buffer:
            body = "\n".join(buffer).strip()
            # strip leading comment lines from the body
            body_lines = [l for l in body.splitlines() if not l.strip().startswith("--")]
            body = "\n".join(body_lines).strip().rstrip(";")
            if body:
                entries.append((current_id, current_desc, body))

    for line in lines:
        m = QUERY_SPLIT_PATTERN.match(line.strip())
        if m:
            flush()
            current_id, current_desc, buffer = m.group(1), m.group(2), []
        elif current_id:
            buffer.append(line)
    flush()
    return entries


def run_all_queries() -> List[QueryResult]:
    con = duckdb.connect(str(DB_PATH), read_only=True)
    files = discover_sql_files()
    log.info("Discovered %d SQL files under %s", len(files), SQL_QUERIES_DIR)

    results: List[QueryResult] = []
    for f in files:
        text = f.read_text()
        queries = parse_queries(text, f.name)
        for qid, desc, body in queries:
            try:
                out = con.execute(body).fetchall()
                results.append(QueryResult(qid, desc, f.name, "PASS", len(out)))
            except Exception as e:
                results.append(QueryResult(qid, desc, f.name, "FAIL", 0, str(e)))
                log.error(f"{qid} [{f.name}] FAILED: {e}")

    con.close()

    n_pass = sum(1 for r in results if r.status == "PASS")
    n_fail = len(results) - n_pass
    log.info("Query validation complete: %d/%d passed, %d failed", n_pass, len(results), n_fail)

    out_path = Path(REPORTS_DIR) / "sql_query_validation_report.json"
    with open(out_path, "w") as f:
        json.dump([asdict(r) for r in results], f, indent=2)
    log.info("Report written to %s", out_path)

    return results


if __name__ == "__main__":
    res = run_all_queries()
    failed = [r for r in res if r.status == "FAIL"]
    print(f"\n{'='*70}\nSQL QUERY VALIDATION: {len(res)} total | {len(res)-len(failed)} passed | {len(failed)} failed\n{'='*70}")
    if failed:
        for r in failed:
            print(f"  FAIL {r.query_id} ({r.source_file}): {r.error}")
        raise SystemExit(1)
    print("All queries executed successfully against the live database.")
