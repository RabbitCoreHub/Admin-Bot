import aiosqlite
import logging
from datetime import datetime

logger = logging.getLogger(__name__)


class Database:
    def __init__(self, db_path: str):
        self.db_path = db_path
        self._conn: aiosqlite.Connection | None = None

    async def init(self) -> None:
        self._conn = await aiosqlite.connect(self.db_path)
        self._conn.row_factory = aiosqlite.Row
        await self._create_tables()
        logger.info("Database initialised at %s", self.db_path)

    async def close(self) -> None:
        if self._conn:
            await self._conn.close()

    async def _create_tables(self) -> None:
        await self._conn.executescript("""
            CREATE TABLE IF NOT EXISTS users (
                user_id    INTEGER PRIMARY KEY,
                username   TEXT,
                full_name  TEXT,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS requests (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id     INTEGER NOT NULL,
                message     TEXT NOT NULL,
                replied     INTEGER NOT NULL DEFAULT 0,
                created_at  TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users(user_id)
            );
        """)
        await self._conn.commit()

    # ── Users ────────────────────────────────────────────────────────────────

    async def upsert_user(
        self, user_id: int, username: str | None, full_name: str
    ) -> None:
        await self._conn.execute(
            """
            INSERT INTO users (user_id, username, full_name, created_at)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(user_id) DO UPDATE SET
                username  = excluded.username,
                full_name = excluded.full_name
            """,
            (user_id, username, full_name, datetime.utcnow().isoformat()),
        )
        await self._conn.commit()

    # ── Requests ─────────────────────────────────────────────────────────────

    async def add_request(self, user_id: int, message: str) -> int:
        cursor = await self._conn.execute(
            """
            INSERT INTO requests (user_id, message, created_at)
            VALUES (?, ?, ?)
            """,
            (user_id, message, datetime.utcnow().isoformat()),
        )
        await self._conn.commit()
        return cursor.lastrowid

    async def get_request(self, request_id: int) -> aiosqlite.Row | None:
        cursor = await self._conn.execute(
            "SELECT * FROM requests WHERE id = ?", (request_id,)
        )
        return await cursor.fetchone()

    async def mark_replied(self, request_id: int) -> None:
        await self._conn.execute(
            "UPDATE requests SET replied = 1 WHERE id = ?", (request_id,)
        )
        await self._conn.commit()
