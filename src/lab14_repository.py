import json
import sqlite3
from contextlib import closing, contextmanager
from dataclasses import asdict, dataclass, replace
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Protocol

from journey import RATES, Journey, calculate, rub, trip_from, trip_parser


@dataclass(frozen=True)
class Estimate:
    key: str
    trip: Journey
    mode: str
    cents: int
    revision: int = 0


class Repository(Protocol):
    def save(self, estimate: Estimate) -> None: ...
    def find(self, key: str) -> Estimate | None: ...
    def cheapest(self, limit: int) -> list[Estimate]: ...


class SQLiteRepository:
    def __init__(self, connection):
        self._connection = connection
        with connection:
            connection.execute("""
                CREATE TABLE IF NOT EXISTS quotes (
                    id TEXT PRIMARY KEY, payload TEXT NOT NULL, mode TEXT NOT NULL,
                    cents INTEGER NOT NULL CHECK(cents >= 0),
                    revision INTEGER NOT NULL CHECK(revision > 0)
                )
            """)

    def save(self, estimate):
        with self._connection:
            self._connection.execute("""
                INSERT INTO quotes (id, payload, mode, cents, revision)
                VALUES (?, ?, ?, ?, 1)
                ON CONFLICT(id) DO UPDATE SET
                    payload=excluded.payload, mode=excluded.mode,
                    cents=excluded.cents, revision=quotes.revision + 1
                WHERE quotes.payload <> excluded.payload
                   OR quotes.mode <> excluded.mode OR quotes.cents <> excluded.cents
            """, (estimate.key, json.dumps(asdict(estimate.trip), sort_keys=True),
                  estimate.mode, estimate.cents))

    @staticmethod
    def _read(record):
        key, payload, mode, cents, revision = record
        return Estimate(key, Journey(**json.loads(payload)), mode, cents, revision)

    def find(self, key):
        row = self._connection.execute(
            "SELECT id, payload, mode, cents, revision FROM quotes WHERE id = ?", (key,)
        ).fetchone()
        return self._read(row) if row is not None else None

    def cheapest(self, limit):
        rows = self._connection.execute(
            "SELECT id, payload, mode, cents, revision FROM quotes "
            "ORDER BY cents, id LIMIT ?", (limit,)
        )
        return [self._read(row) for row in rows]


class QuoteBook:
    def __init__(self, repo: Repository):
        self._repo = repo

    def store(self, key, trip, mode):
        bill = calculate(trip, mode, "web")
        self._repo.save(Estimate(key, trip, mode, bill.total))

    def show(self, key):
        saved = self._repo.find(key)
        if saved is not None:
            return f"{saved.key}: {rub(saved.cents)}, редакция {saved.revision}"
        return f"{key}: запись не найдена"

    def ranking(self):
        return [f"{row.key}: {rub(row.cents)}" for row in self._repo.cheapest(3)]


@contextmanager
def database_path(path):
    if path is not None:
        yield path
        return
    with NamedTemporaryFile(suffix=".sqlite3", delete=False) as handle:
        scratch = Path(handle.name)
    try:
        yield scratch
    finally:
        scratch.unlink(missing_ok=True)


def main():
    parser = trip_parser("Архив расчётов в SQLite")
    parser.add_argument("--db", type=Path)
    parser.add_argument("--mode", choices=RATES, default="taxi")
    parser.add_argument("--key", default="A-101")
    args = parser.parse_args()
    try:
        trip = trip_from(args)
        changed = replace(trip, waiting=trip.waiting - 1 if trip.waiting == 180
                          else max(6, trip.waiting + 9))
        with database_path(args.db) as path:
            with closing(sqlite3.connect(path)) as db:
                book = QuoteBook(SQLiteRepository(db))
                book.store(args.key, trip, args.mode)
                book.store(args.key, changed, args.mode)
                print(book.show(args.key))
                book.store(args.key, changed, args.mode)
                print(f"Повтор: {book.show(args.key)}")
                book.store(f"{args.key}-alt", trip, "shuttle")
            with closing(sqlite3.connect(path)) as db:
                book = QuoteBook(SQLiteRepository(db))
                print(f"После открытия: {book.show(args.key)}")
                print("По возрастанию цены")
                for line in book.ranking():
                    print(f"  {line}")
    except (ValueError, sqlite3.Error) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
