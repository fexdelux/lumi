"""Measure indexed SQLite access to synthetic data on the reference Pi."""
import json
from pathlib import Path
import sqlite3
from statistics import median, quantiles
from tempfile import TemporaryDirectory
from time import perf_counter


def main():
    with TemporaryDirectory(prefix="lumi-sqlite-") as directory:
        path = Path(directory) / "probe.db"
        db = sqlite3.connect(path)
        db.executescript("""
            PRAGMA foreign_keys=ON;
            CREATE TABLE profiles(id INTEGER PRIMARY KEY);
            CREATE TABLE messages(
                id INTEGER PRIMARY KEY,
                owner INTEGER NOT NULL REFERENCES profiles(id),
                content TEXT NOT NULL
            );
            CREATE INDEX messages_owner ON messages(owner, id DESC);
        """)
        fts5 = True
        try:
            db.execute("CREATE VIRTUAL TABLE temp.fts_probe USING fts5(content)")
        except sqlite3.OperationalError:
            fts5 = False
        started = perf_counter()
        with db:
            db.executemany("INSERT INTO profiles VALUES (?)", [(1,), (2,)])
            db.executemany(
                "INSERT INTO messages(owner, content) VALUES (?, ?)",
                ((index % 2 + 1, "conteúdo sintético " * 12) for index in range(10_000)),
            )
        write_ms = (perf_counter() - started) * 1000
        samples = []
        for _ in range(200):
            started = perf_counter()
            rows = db.execute(
                "SELECT owner, content FROM messages WHERE owner=? ORDER BY id DESC LIMIT 8",
                (1,),
            ).fetchall()
            samples.append((perf_counter() - started) * 1000)
            if len(rows) != 8 or any(owner != 1 for owner, _ in rows):
                raise RuntimeError("unexpected scoped query results")
        db.close()
        print(json.dumps({
            "sqlite": sqlite3.sqlite_version, "fts5": fts5, "rows": 10000,
            "bytes": path.stat().st_size, "batch_write_ms": round(write_ms, 3),
            "read_p50_ms": round(median(samples), 3),
            "read_p95_ms": round(quantiles(samples, n=100)[94], 3),
        }))


if __name__ == "__main__":
    main()
