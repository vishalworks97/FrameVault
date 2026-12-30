import atexit
from collections import deque
from contextlib import contextmanager
from functools import lru_cache
import hashlib
import logging
import os
from pathlib import Path
import re
import sqlite3
import ssl
import threading
import time
from typing import Any, Iterable, Optional
from urllib.parse import parse_qs, unquote, urlparse
import weakref

import pymysql

from app.core import config as app_config

logger = logging.getLogger("framevault.db")

DB_PATH = Path(app_config.DEFAULT_DB_PATH)
_DB_PATH_STR = str(DB_PATH)
_DB_PATH_KEY = str(DB_PATH.resolve())
_INIT_LOCK = threading.Lock()
_INITIALIZED_DBS: set[str] = set()
_VALID_DB_NAME_RE = re.compile(r"^[A-Za-z0-9_]{1,64}$")
_INIT_LOCK_TIMEOUT = int(os.getenv("FRAMEVAULT_INIT_LOCK_TIMEOUT", "30") or "30")
_EXPECTED_TABLES = frozenset({
    "movies",
    "actors",
    "directors",
    "genres",
    "users",
    "movie_cast",
    "movie_directors",
    "movie_genres",
    "watchlist",
    "reviews",
})
_REQUIRED_INDEXES: tuple[tuple[str, str, tuple[str, ...]], ...] = (
    ("idx_directors_name", "directors", ("FullName",)),
    ("idx_movie_cast_actor", "movie_cast", ("ActorID", "MovieID")),
    ("idx_movie_directors_director", "movie_directors", ("DirectorID", "MovieID")),
    ("idx_movie_genres_genre", "movie_genres", ("GenreID", "MovieID")),
)
_REQUIRED_INDEX_NAMES = frozenset(name for name, _, _ in _REQUIRED_INDEXES)
_MYSQL_DISCONNECT_CODES = frozenset({2006, 2013, 2014, 2055, 4031})
_SESSION_TAINT_RE = re.compile(
    r"\b(GET_LOCK|RELEASE_ALL_LOCKS|LOCK\s+TABLES|CREATE\s+TEMPORARY\s+TABLE)\b|^\s*SET\b",
    re.IGNORECASE,
)
_POOLS_LOCK = threading.Lock()
_MYSQL_POOLS: dict[str, "_MySQLConnectionPool"] = {}

INTEGRITY_ERRORS = (sqlite3.IntegrityError, pymysql.err.IntegrityError)


class CaseInsensitiveRow:
    """Row wrapper supporting both positional indexing (row[0]) and case-insensitive key lookup (row['MovieID'])."""

    __slots__ = ("_values", "_col_index", "_by_lower")

    def __init__(
        self,
        columns: list[str],
        values: tuple[Any, ...],
        _col_index: Optional[dict[str, int]] = None,
    ):
        self._values = values if isinstance(values, tuple) else tuple(values)
        self._col_index = _col_index
        self._by_lower = (
            None
            if _col_index is not None
            else {col.lower(): val for col, val in zip(columns, self._values)}
        )

    def __getitem__(self, key: int | str) -> Any:
        if isinstance(key, int):
            return self._values[key]
        if self._col_index is not None:
            return self._values[self._col_index[key.lower()]]
        return self._by_lower[key.lower()]


class CursorAdapter:
    def __init__(self, raw_cursor: Any, dialect: str):
        self._cur = raw_cursor
        self._dialect = dialect
        self._columns = [d[0] for d in (raw_cursor.description or [])]
        self._col_index = {col.lower(): idx for idx, col in enumerate(self._columns)}
        self._closed = False

    @property
    def lastrowid(self) -> Optional[int]:
        return getattr(self._cur, "lastrowid", None)

    @property
    def rowcount(self) -> int:
        return getattr(self._cur, "rowcount", -1)

    def fetchone(self) -> Optional[CaseInsensitiveRow]:
        row = self._cur.fetchone()
        if row is None:
            return None
        vals = row if isinstance(row, tuple) else tuple(row)
        return CaseInsensitiveRow(self._columns, vals, self._col_index)

    def fetchall(self) -> list[CaseInsensitiveRow]:
        try:
            rows = self._cur.fetchall()
            cols = self._columns
            col_index = self._col_index
            return [
                CaseInsensitiveRow(cols, r if isinstance(r, tuple) else tuple(r), col_index)
                for r in rows
            ]
        finally:
            self.close()

    def close(self) -> None:
        if self._closed:
            return
        self._closed = True
        close_fn = getattr(self._cur, "close", None)
        if callable(close_fn):
            try:
                close_fn()
            except Exception:
                pass


@lru_cache(maxsize=256)
def _translate_mysql_placeholders(sql: str) -> str:
    # Translate ? placeholders to %s outside single-quoted string literals,
    # and escape literal % characters as %% so PyMySQL formatting works safely.
    out: list[str] = []
    in_quote = False
    i = 0
    length = len(sql)
    while i < length:
        ch = sql[i]
        if ch == "'":
            if in_quote and i + 1 < length and sql[i + 1] == "'":
                out.append("''")
                i += 2
                continue
            in_quote = not in_quote
            out.append(ch)
        elif ch == "%":
            out.append("%%")
        elif ch == "?" and not in_quote:
            out.append("%s")
        else:
            out.append(ch)
        i += 1
    return "".join(out)


def _translate_placeholders(sql: str, dialect: str) -> str:
    if dialect != "mysql" or ("?" not in sql and "%" not in sql):
        return sql
    return _translate_mysql_placeholders(sql)


class DatabaseConnection:
    """Unified connection facade supporting MySQL (Cloud/Local via PyMySQL) and SQLite fallback."""

    def __init__(
        self,
        raw_conn: Any,
        dialect: str,
        target_key: str,
        *,
        pool: Optional["_MySQLConnectionPool"] = None,
        created_at: float = 0.0,
    ):
        self.raw_conn = raw_conn
        self.dialect = dialect
        self.target_key = target_key
        self._pool = pool
        self._created_at = created_at or time.monotonic()
        self._closed = False
        self._tx_active = False
        self._broken = False
        self._pool_discard = False
        self._in_init_lock = False
        self._open_cursors: weakref.WeakSet[CursorAdapter] = weakref.WeakSet()

    def _check_disconnect_error(self, exc: Exception) -> None:
        if self.dialect == "mysql" and isinstance(
            exc, (pymysql.err.OperationalError, pymysql.err.InterfaceError)
        ):
            code = exc.args[0] if exc.args else None
            if code in _MYSQL_DISCONNECT_CODES or not getattr(self.raw_conn, "open", True):
                self._broken = True

    def execute(self, sql: str, params: Iterable[Any] = ()) -> CursorAdapter:
        translated = _translate_placeholders(sql, self.dialect)
        if self._pool is not None and not self._in_init_lock and _SESSION_TAINT_RE.search(sql):
            self._pool_discard = True
        cur = self.raw_conn.cursor()
        try:
            cur.execute(translated, tuple(params))
        except Exception as exc:
            self._check_disconnect_error(exc)
            close_fn = getattr(cur, "close", None)
            if callable(close_fn):
                try:
                    close_fn()
                except Exception:
                    pass
            raise
        self._tx_active = True
        adapter = CursorAdapter(cur, self.dialect)
        self._open_cursors.add(adapter)
        return adapter

    def insert_returning_id(self, sql: str, params: Iterable[Any], id_col: str) -> int:
        cur = self.execute(sql, params)
        try:
            return int(cur.lastrowid)
        finally:
            cur.close()

    def insert_ignore(
        self,
        table: str,
        columns: tuple[str, ...] | list[str],
        params: Iterable[Any],
    ) -> CursorAdapter:
        cols_sql = ", ".join(columns)
        placeholders = ", ".join("?" for _ in columns)
        if self.dialect == "mysql":
            # ON DUPLICATE KEY UPDATE ignores duplicate unique keys while still enforcing FK/NOT NULL checks.
            col0 = columns[0]
            sql = (
                f"INSERT INTO {table} ({cols_sql}) VALUES ({placeholders}) "
                f"ON DUPLICATE KEY UPDATE {col0} = {col0}"
            )
        else:
            sql = f"INSERT INTO {table} ({cols_sql}) VALUES ({placeholders}) ON CONFLICT DO NOTHING"
        return self.execute(sql, params)

    def executemany(self, sql: str, params_seq: Iterable[Iterable[Any]]) -> int:
        params_list = [tuple(p) for p in params_seq]
        if not params_list:
            return 0
        translated = _translate_placeholders(sql, self.dialect)
        if self._pool is not None and not self._in_init_lock and _SESSION_TAINT_RE.search(sql):
            self._pool_discard = True
        cur = self.raw_conn.cursor()
        try:
            cur.executemany(translated, params_list)
            self._tx_active = True
            return int(getattr(cur, "rowcount", 0))
        except Exception as exc:
            self._check_disconnect_error(exc)
            raise
        finally:
            close_fn = getattr(cur, "close", None)
            if callable(close_fn):
                try:
                    close_fn()
                except Exception:
                    pass

    def insert_ignore_many(
        self,
        table: str,
        columns: tuple[str, ...] | list[str],
        params_seq: Iterable[Iterable[Any]],
    ) -> int:
        cols_sql = ", ".join(columns)
        placeholders = ", ".join("?" for _ in columns)
        if self.dialect == "mysql":
            col0 = columns[0]
            sql = (
                f"INSERT INTO {table} ({cols_sql}) VALUES ({placeholders}) "
                f"ON DUPLICATE KEY UPDATE {col0} = {col0}"
            )
        else:
            sql = f"INSERT INTO {table} ({cols_sql}) VALUES ({placeholders}) ON CONFLICT DO NOTHING"
        return self.executemany(sql, params_seq)

    def executescript(self, script: str) -> None:
        if self.dialect == "sqlite":
            self.raw_conn.executescript(script)
            self._tx_active = False
            return
        cur = self.raw_conn.cursor()
        try:
            for stmt in script.split(";"):
                clean = stmt.strip()
                if clean:
                    cur.execute(clean)
            self._tx_active = True
        except Exception as exc:
            self._check_disconnect_error(exc)
            raise
        finally:
            close_fn = getattr(cur, "close", None)
            if callable(close_fn):
                try:
                    close_fn()
                except Exception:
                    pass

    def commit(self) -> None:
        try:
            self.raw_conn.commit()
            self._tx_active = False
        except Exception as exc:
            self._check_disconnect_error(exc)
            raise

    def rollback(self) -> None:
        try:
            self.raw_conn.rollback()
            self._tx_active = False
        except Exception as exc:
            self._broken = True
            raise

    def close(self) -> None:
        if self._closed:
            return
        self._closed = True
        for cur in list(self._open_cursors):
            cur.close()
        self._open_cursors.clear()
        if self._pool is not None:
            self._pool.release(
                self.raw_conn,
                created_at=self._created_at,
                discard=self._broken or self._pool_discard,
                needs_rollback=self._tx_active,
            )
            return
        self.raw_conn.close()


def _is_mysql_url(url: str) -> bool:
    lowered = url.strip().lower()
    return (
        lowered.startswith("mysql://")
        or lowered.startswith("mysql+pymysql://")
        or lowered.startswith("mysql2://")
    )


def _build_mysql_ssl_context(host: str, ssl_mode: str = "", ssl_ca: str = "") -> Optional[ssl.SSLContext]:
    mode = ssl_mode.strip().lower()
    if mode in ("disable", "disabled", "false", "0", "no"):
        return None
    if ssl_ca:
        ctx = ssl.create_default_context(cafile=ssl_ca)
        ctx.verify_flags &= ~ssl.VERIFY_X509_STRICT
        return ctx
    is_local = host in ("localhost", "127.0.0.1", "::1")
    if mode in ("require", "required", "verify_ca", "verify_identity", "true", "1", "yes") or not is_local:
        ctx = ssl.create_default_context()
        ctx.verify_flags &= ~ssl.VERIFY_X509_STRICT
        return ctx
    return None


def _parse_mysql_connection_params() -> Optional[dict[str, Any]]:
    raw_url = app_config.MYSQL_URL or app_config.DATABASE_URL
    if raw_url and _is_mysql_url(raw_url):
        parsed = urlparse(raw_url)
        query = parse_qs(parsed.query)
        host = parsed.hostname or "localhost"
        port = parsed.port or 3306
        user = unquote(parsed.username or "root")
        password = unquote(parsed.password or "")
        database = parsed.path.lstrip("/") or "framevault"
        ssl_mode = (
            query.get("sslmode")
            or query.get("ssl-mode")
            or query.get("ssl")
            or [app_config.MYSQL_SSL_MODE]
        )[0]
        ssl_ca = unquote((query.get("sslca") or query.get("ssl-ca") or [""])[0])
        return {
            "host": host,
            "port": port,
            "user": user,
            "password": password,
            "database": database,
            "ssl": _build_mysql_ssl_context(host, ssl_mode, ssl_ca),
        }

    if raw_url and (raw_url.startswith("postgres://") or raw_url.startswith("postgresql://")):
        logger.warning(
            "Ignoring legacy PostgreSQL DATABASE_URL; configure MYSQL_URL or a mysql:// DATABASE_URL."
        )

    if app_config.MYSQL_HOST and app_config.MYSQL_USER:
        host = app_config.MYSQL_HOST
        return {
            "host": host,
            "port": app_config.MYSQL_PORT,
            "user": app_config.MYSQL_USER,
            "password": app_config.MYSQL_PASSWORD,
            "database": app_config.MYSQL_DATABASE,
            "ssl": _build_mysql_ssl_context(host, app_config.MYSQL_SSL_MODE),
        }
    return None


def _read_pool_int(name: str, default: int) -> int:
    raw = os.getenv(name, "").strip()
    if not raw:
        return default
    try:
        return max(0, int(raw))
    except ValueError:
        return default


def _read_pool_float(name: str, default: float) -> float:
    raw = os.getenv(name, "").strip()
    if not raw:
        return default
    try:
        val = float(raw)
        return val if val > 0 else default
    except ValueError:
        return default


def _open_mysql_raw_conn(params: dict[str, Any]) -> Any:
    connect_kwargs: dict[str, Any] = {
        "host": params["host"],
        "port": params["port"],
        "user": params["user"],
        "password": params["password"],
        "database": params["database"],
        "charset": "utf8mb4",
        "autocommit": False,
        "connect_timeout": 10,
    }
    if params.get("ssl") is not None:
        connect_kwargs["ssl"] = params["ssl"]

    try:
        return pymysql.connect(**connect_kwargs)
    except pymysql.err.OperationalError as exc:
        # Automatically create the target database if it does not exist yet (e.g., fresh local MySQL or TiDB Cloud).
        db_name = params["database"]
        if exc.args and exc.args[0] == 1049 and _VALID_DB_NAME_RE.match(db_name):
            bootstrap_kwargs = {k: v for k, v in connect_kwargs.items() if k != "database"}
            boot_conn = pymysql.connect(**bootstrap_kwargs)
            try:
                with boot_conn.cursor() as cur:
                    cur.execute(
                        f"CREATE DATABASE IF NOT EXISTS `{db_name}` "
                        "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
                    )
                boot_conn.commit()
            finally:
                boot_conn.close()
            return pymysql.connect(**connect_kwargs)
        raise


def _close_raw_quietly(raw_conn: Any) -> None:
    try:
        raw_conn.close()
    except Exception:
        pass


class _MySQLConnectionPool:
    """Bounded, thread-safe LIFO pool for PyMySQL connections."""

    def __init__(self, params: dict[str, Any]):
        self._params = dict(params)
        self.max_size = _read_pool_int("FRAMEVAULT_DB_POOL_SIZE", 5)
        self.acquire_timeout = _read_pool_float("FRAMEVAULT_DB_POOL_TIMEOUT", 10.0)
        self.idle_timeout = _read_pool_float("FRAMEVAULT_DB_POOL_IDLE_TIMEOUT", 60.0)
        self.max_lifetime = _read_pool_float("FRAMEVAULT_DB_POOL_MAX_LIFETIME", 1800.0)
        self.ping_interval = _read_pool_float("FRAMEVAULT_DB_POOL_PING_INTERVAL", 15.0)
        self._cond = threading.Condition()
        self._idle: deque[tuple[Any, float, float]] = deque()
        self._in_use = 0
        self._creating = 0
        self._closed = False

    def acquire(self, timeout: Optional[float] = None) -> tuple[Any, float]:
        wait_timeout = self.acquire_timeout if timeout is None else timeout
        deadline = time.monotonic() + wait_timeout

        while True:
            stale_to_close: list[Any] = []
            candidate: Optional[tuple[Any, float, float]] = None
            should_create = False

            with self._cond:
                if self._closed:
                    raise RuntimeError("MySQL connection pool is closed")
                now = time.monotonic()
                while self._idle:
                    raw_conn, created_at, last_used_at = self._idle.pop()
                    if (
                        not getattr(raw_conn, "open", True)
                        or (now - created_at) >= self.max_lifetime
                        or (now - last_used_at) >= self.idle_timeout
                    ):
                        stale_to_close.append(raw_conn)
                        continue
                    candidate = (raw_conn, created_at, last_used_at)
                    self._in_use += 1
                    break

                if candidate is None:
                    if self._in_use + self._creating < self.max_size:
                        self._creating += 1
                        should_create = True
                    else:
                        remaining = deadline - time.monotonic()
                        if remaining <= 0:
                            for raw in stale_to_close:
                                _close_raw_quietly(raw)
                            raise TimeoutError(
                                f"Timed out waiting for a MySQL connection after {wait_timeout:.2f}s "
                                f"(max_size={self.max_size})"
                            )
                        self._cond.wait(timeout=remaining)

            for raw in stale_to_close:
                _close_raw_quietly(raw)

            if candidate is not None:
                raw_conn, created_at, last_used_at = candidate
                if (time.monotonic() - last_used_at) >= self.ping_interval:
                    try:
                        raw_conn.ping(reconnect=False)
                    except Exception:
                        _close_raw_quietly(raw_conn)
                        with self._cond:
                            self._in_use -= 1
                            self._cond.notify()
                        continue
                return raw_conn, created_at

            if should_create:
                try:
                    raw_conn = _open_mysql_raw_conn(self._params)
                except Exception:
                    with self._cond:
                        self._creating -= 1
                        self._cond.notify()
                    raise
                created_at = time.monotonic()
                with self._cond:
                    self._creating -= 1
                    if self._closed:
                        self._cond.notify()
                        _close_raw_quietly(raw_conn)
                        raise RuntimeError("MySQL connection pool was closed during connect")
                    self._in_use += 1
                return raw_conn, created_at

    def release(
        self,
        raw_conn: Any,
        *,
        created_at: float,
        discard: bool = False,
        needs_rollback: bool = False,
    ) -> None:
        now = time.monotonic()
        should_close = (
            discard
            or not getattr(raw_conn, "open", True)
            or (now - created_at) >= self.max_lifetime
        )
        if not should_close and needs_rollback:
            try:
                raw_conn.rollback()
            except Exception:
                should_close = True

        returned = False
        with self._cond:
            self._in_use = max(0, self._in_use - 1)
            if not should_close and not self._closed and len(self._idle) + self._in_use < self.max_size:
                self._idle.append((raw_conn, created_at, time.monotonic()))
                returned = True
            self._cond.notify()

        if not returned:
            _close_raw_quietly(raw_conn)

    def close_all(self) -> None:
        with self._cond:
            self._closed = True
            to_close = [entry[0] for entry in self._idle]
            self._idle.clear()
            self._cond.notify_all()
        for raw in to_close:
            _close_raw_quietly(raw)


def _mysql_pool_key(params: dict[str, Any]) -> str:
    ssl_obj = params.get("ssl")
    ssl_sig = (
        app_config.MYSQL_URL,
        app_config.DATABASE_URL,
        app_config.MYSQL_SSL_MODE,
        params["host"],
        params["port"],
        params["user"],
        params["password"],
        params["database"],
        ssl_obj is not None,
    )
    return hashlib.sha256(repr(ssl_sig).encode("utf-8")).hexdigest()


def _get_mysql_pool(params: dict[str, Any]) -> _MySQLConnectionPool:
    key = _mysql_pool_key(params)
    with _POOLS_LOCK:
        pool = _MYSQL_POOLS.get(key)
        if pool is None or pool._closed:
            pool = _MySQLConnectionPool(params)
            _MYSQL_POOLS[key] = pool
        return pool


def close_all_pools() -> None:
    """Close all idle pooled MySQL connections (safe to call on shutdown or in tests)."""
    with _POOLS_LOCK:
        pools = list(_MYSQL_POOLS.values())
        _MYSQL_POOLS.clear()
    for pool in pools:
        pool.close_all()


atexit.register(close_all_pools)


def _connect_mysql(params: dict[str, Any]) -> DatabaseConnection:
    conn = _open_mysql_raw_conn(params)
    target_key = f"mysql:{params['host']}:{params['port']}/{params['database']}"
    return DatabaseConnection(conn, "mysql", target_key)


def _acquire_connection() -> DatabaseConnection:
    mysql_params = _parse_mysql_connection_params()
    if mysql_params is not None:
        if _read_pool_int("FRAMEVAULT_DB_POOL_SIZE", 5) == 0:
            return _connect_mysql(mysql_params)
        pool = _get_mysql_pool(mysql_params)
        raw_conn, created_at = pool.acquire()
        target_key = f"mysql:{mysql_params['host']}:{mysql_params['port']}/{mysql_params['database']}"
        return DatabaseConnection(
            raw_conn,
            "mysql",
            target_key,
            pool=pool,
            created_at=created_at,
        )
    return create_connection()


def get_db_path() -> Path:
    return DB_PATH


def set_db_path(path: Path) -> None:
    global DB_PATH, _DB_PATH_STR, _DB_PATH_KEY
    DB_PATH = Path(path)
    _DB_PATH_STR = str(DB_PATH)
    _DB_PATH_KEY = str(DB_PATH.resolve())
    with _INIT_LOCK:
        _INITIALIZED_DBS.discard(_DB_PATH_KEY)


def create_connection(db_path: Path | None = None) -> DatabaseConnection:
    if db_path is None:
        mysql_params = _parse_mysql_connection_params()
        if mysql_params is not None:
            return _connect_mysql(mysql_params)
        target_str = _DB_PATH_STR
        target_key = _DB_PATH_KEY
        target_parent = DB_PATH.parent
    else:
        target = Path(db_path)
        target_str = str(target)
        target_key = str(target.resolve())
        target_parent = target.parent

    if target_key not in _INITIALIZED_DBS and not target_parent.exists():
        target_parent.mkdir(parents=True, exist_ok=True)
    # timeout=15.0 configures SQLite's busy_timeout to 15000 ms in C without an extra PRAGMA query.
    raw = sqlite3.connect(target_str, timeout=15.0, check_same_thread=False)
    raw.execute("PRAGMA foreign_keys = ON;")
    return DatabaseConnection(raw, "sqlite", target_key)


def _init_lock_name(target_key: str) -> str:
    """Return a deterministic, MySQL-safe (<= 64 chars) initialization lock name per database."""
    digest = hashlib.sha256(target_key.encode("utf-8")).hexdigest()[:32]
    return f"fv_init_{digest}"


def _fetch_existing_indexes(conn: DatabaseConnection) -> set[str]:
    if conn.dialect == "mysql":
        rows = conn.execute(
            "SELECT DISTINCT INDEX_NAME FROM information_schema.STATISTICS WHERE TABLE_SCHEMA = DATABASE()"
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='index' AND name NOT LIKE 'sqlite_%'"
        ).fetchall()
    return {str(r[0]).lower() for r in rows if r[0]}


def _ensure_indexes(conn: DatabaseConnection) -> None:
    """Safely add required query indexes on existing databases without altering table data."""
    existing = _fetch_existing_indexes(conn)
    created = False
    for idx_name, table_name, cols in _REQUIRED_INDEXES:
        if idx_name.lower() in existing:
            continue
        cols_sql = ", ".join(cols)
        sql = (
            f"CREATE INDEX {idx_name} ON {table_name} ({cols_sql})"
            if conn.dialect == "mysql"
            else f"CREATE INDEX IF NOT EXISTS {idx_name} ON {table_name} ({cols_sql})"
        )
        try:
            conn.execute(sql).close()
            created = True
        except pymysql.err.OperationalError as exc:
            # Error 1061: Duplicate key name (safe if another instance created it concurrently).
            if conn.dialect == "mysql" and exc.args and exc.args[0] == 1061:
                continue
            raise
    if created:
        conn.commit()


def _is_db_initialized(conn: DatabaseConnection) -> bool:
    """Return True if all expected tables/required indexes exist and movies already has seed data."""
    try:
        if conn.dialect == "mysql":
            table_rows = conn.execute(
                "SELECT TABLE_NAME FROM information_schema.TABLES WHERE TABLE_SCHEMA = DATABASE()"
            ).fetchall()
            existing_tables = {str(r[0]).lower() for r in table_rows}
            if not _EXPECTED_TABLES.issubset(existing_tables):
                return False
            existing_indexes = _fetch_existing_indexes(conn)
        else:
            meta_rows = conn.execute(
                "SELECT type, name FROM sqlite_master WHERE type IN ('table', 'index') AND name NOT LIKE 'sqlite_%'"
            ).fetchall()
            existing_tables = {str(r[1]).lower() for r in meta_rows if r[0] == "table"}
            if not _EXPECTED_TABLES.issubset(existing_tables):
                return False
            existing_indexes = {str(r[1]).lower() for r in meta_rows if r[0] == "index"}
        if not _REQUIRED_INDEX_NAMES.issubset(existing_indexes):
            return False
        cur = conn.execute("SELECT 1 FROM movies LIMIT 1")
        try:
            return cur.fetchone() is not None
        finally:
            cur.close()
    except (sqlite3.OperationalError, pymysql.err.OperationalError, pymysql.err.ProgrammingError) as exc:
        if conn._broken:
            raise
        logger.debug("Fast-path initialization check fell back to full init: %s", exc)
        return False


# Shared query bodies: MySQL stores them as procedures. SQLite runs the
# same queries directly with a bound movie ID. Each query returns one row.
REVIEW_INSIGHTS_SQL = """
    SELECT COUNT(*) AS ReviewCount,
           ROUND(AVG(Rating), 2) AS MeanRating,
           COUNT(CASE WHEN Rating >= 8 THEN 1 END) AS HighCount,
           COUNT(CASE WHEN Rating >= 5 AND Rating < 8 THEN 1 END) AS MidCount,
           COUNT(CASE WHEN Rating < 5 THEN 1 END) AS LowCount,
           ROUND(100.0 * COUNT(CASE WHEN Rating >= 8 THEN 1 END)
                 / NULLIF(COUNT(*), 0), 1) AS HighPercent
    FROM reviews
    WHERE MovieID = p_movie_id
"""

WATCHLIST_INSIGHTS_SQL = """
    WITH film_saves AS (
        SELECT m.MovieID, COUNT(w.WatchlistID) AS SaveTotal
        FROM movies m
        LEFT JOIN watchlist w ON w.MovieID = m.MovieID
        GROUP BY m.MovieID
    ), ranked_films AS (
        SELECT MovieID, SaveTotal,
               RANK() OVER (ORDER BY SaveTotal DESC) AS SaveRank,
               COUNT(*) OVER () AS FilmTotal,
               COUNT(*) OVER (PARTITION BY SaveTotal) AS TieSize,
               ROUND(AVG(SaveTotal) OVER (), 2) AS MeanSaves
        FROM film_saves
    )
    SELECT SaveTotal AS WatchlistCount, SaveRank, FilmTotal, TieSize, MeanSaves
    FROM ranked_films
    WHERE MovieID = p_movie_id
"""


# MySQL catalog history and reports. Each statement is sent directly through
# PyMySQL, so no client-side DELIMITER commands or separate SQL file are needed.
_MYSQL_CATALOG_DDL = {
    # Keep a snapshot without a foreign key so deletion preserves the history.
    "movie_activity": """
        CREATE TABLE IF NOT EXISTS movie_activity (
            ActivityID BIGINT AUTO_INCREMENT PRIMARY KEY,
            MovieID INT NOT NULL,
            Title VARCHAR(255) NOT NULL,
            ReleaseYear INT NOT NULL,
            EventType ENUM('ADDED', 'REMOVED') NOT NULL,
            OccurredAt TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
    """,
    "fv_movie_added": """
        CREATE TRIGGER fv_movie_added AFTER INSERT ON movies
        FOR EACH ROW
        INSERT INTO movie_activity (MovieID, Title, ReleaseYear, EventType)
        VALUES (NEW.MovieID, NEW.Title, NEW.ReleaseYear, 'ADDED')
    """,
    "fv_movie_removed": """
        CREATE TRIGGER fv_movie_removed AFTER DELETE ON movies
        FOR EACH ROW
        INSERT INTO movie_activity (MovieID, Title, ReleaseYear, EventType)
        VALUES (OLD.MovieID, OLD.Title, OLD.ReleaseYear, 'REMOVED')
    """,
        "fv_review_count": """
        CREATE PROCEDURE fv_review_count(IN p_movie_id INT)
        READS SQL DATA
        SQL SECURITY INVOKER
        COMMENT 'FrameVault insights v2'
        SELECT
            COUNT(*) AS ReviewCount,
            ROUND(AVG(Rating), 2) AS MeanRating,
            COUNT(CASE
                WHEN Rating >= 8 THEN 1
            END) AS HighCount,
            COUNT(CASE
                WHEN Rating >= 5 AND Rating < 8 THEN 1
            END) AS MidCount,
            COUNT(CASE
                WHEN Rating < 5 THEN 1
            END) AS LowCount,
            ROUND(
                100.0 * COUNT(
                    CASE WHEN Rating >= 8 THEN 1 END
                ) / NULLIF(COUNT(*), 0),
                1
            ) AS HighPercent
        FROM reviews
        WHERE MovieID = p_movie_id
    """,

    "fv_watchlist_count": """
        CREATE PROCEDURE fv_watchlist_count(IN p_movie_id INT)
        READS SQL DATA
        SQL SECURITY INVOKER
        COMMENT 'FrameVault insights v2'
        WITH film_saves AS (
            SELECT
                m.MovieID,
                COUNT(w.WatchlistID) AS SaveTotal
            FROM movies m
            LEFT JOIN watchlist w
                ON w.MovieID = m.MovieID
            GROUP BY m.MovieID
        ),
        ranked_films AS (
            SELECT
                MovieID,
                SaveTotal,
                RANK() OVER (
                    ORDER BY SaveTotal DESC
                ) AS SaveRank,
                COUNT(*) OVER () AS FilmTotal,
                COUNT(*) OVER (
                    PARTITION BY SaveTotal
                ) AS TieSize,
                ROUND(
                    AVG(SaveTotal) OVER (), 2
                ) AS MeanSaves
            FROM film_saves
        )

        SELECT
            SaveTotal AS WatchlistCount,
            SaveRank,
            FilmTotal,
            TieSize,
            MeanSaves
        FROM ranked_films
        WHERE MovieID = p_movie_id
    """,
}


def _missing_mysql_catalog_objects(conn: DatabaseConnection) -> set[str]:
    """Check all five objects in one round trip, including on existing databases."""
    rows = conn.execute("""
        SELECT 'movie_activity' WHERE NOT EXISTS (
            SELECT 1 FROM information_schema.`TABLES`
            WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'movie_activity'
        )
        UNION ALL
        SELECT names.obj FROM (
            SELECT 'fv_movie_added' AS obj UNION ALL SELECT 'fv_movie_removed'
        ) AS names WHERE NOT EXISTS (
            SELECT 1 FROM information_schema.TRIGGERS t
            WHERE t.TRIGGER_SCHEMA = DATABASE() AND t.TRIGGER_NAME = names.obj
        )
        UNION ALL
        SELECT names.obj FROM (
            SELECT 'fv_review_count' AS obj UNION ALL SELECT 'fv_watchlist_count'
        ) AS names WHERE NOT EXISTS (
            SELECT 1 FROM information_schema.ROUTINES r
            WHERE r.ROUTINE_SCHEMA = DATABASE() AND r.ROUTINE_TYPE = 'PROCEDURE'
              AND r.ROUTINE_NAME = names.obj
              AND r.ROUTINE_COMMENT = 'FrameVault insights v2'
        )
    """).fetchall()
    return {str(row[0]) for row in rows}


def _upgrade_count_procedure(conn: DatabaseConnection, name: str) -> None:
    """Replace only the original count-only routines under the init lock."""
    originals = {
        "fv_review_count": "SELECT COUNT(*) AS ReviewCount FROM reviews WHERE MovieID = p_movie_id",
        "fv_watchlist_count": "SELECT COUNT(*) AS WatchlistCount FROM watchlist WHERE MovieID = p_movie_id",
    }
    rows = conn.execute("""
        SELECT ROUTINE_DEFINITION FROM information_schema.ROUTINES
        WHERE ROUTINE_SCHEMA = DATABASE() AND ROUTINE_TYPE = 'PROCEDURE'
          AND ROUTINE_NAME = ?
    """, (name,)).fetchall()
    if not rows:
        return
    body = " ".join((rows[0][0] or "").split()).rstrip(";")
    if body.casefold() != originals[name].casefold():
        raise RuntimeError(
            f"Cannot safely upgrade {name}. Check the existing procedure definition "
            "and the MySQL account's routine visibility."
        )
    conn.execute(f"DROP PROCEDURE `{name}`").close()


def ensure_initialized(conn: DatabaseConnection) -> None:
    if conn.target_key in _INITIALIZED_DBS:
        return
    with _INIT_LOCK:
        if conn.target_key in _INITIALIZED_DBS:
            return
        if _is_db_initialized(conn) and (
            conn.dialect != "mysql" or not _missing_mysql_catalog_objects(conn)
        ):
            _INITIALIZED_DBS.add(conn.target_key)
            return
        if conn.dialect == "mysql":
            # Prevent concurrent serverless cold-start instances from racing on schema/seed.
            lock_name = _init_lock_name(conn.target_key)
            conn._in_init_lock = True
            lock_acquired = False
            try:
                lock_cur = conn.execute(
                    "SELECT GET_LOCK(?, ?)", (lock_name, _INIT_LOCK_TIMEOUT)
                )
                try:
                    lock_row = lock_cur.fetchone()
                finally:
                    lock_cur.close()
            except Exception:
                # Ownership is ambiguous if GET_LOCK raised; avoid returning connection to pool.
                conn._pool_discard = True
                conn._in_init_lock = False
                raise

            lock_val = lock_row[0] if lock_row is not None else None
            if lock_val != 1:
                conn._in_init_lock = False
                raise RuntimeError(
                    f"Failed to acquire MySQL initialization lock '{lock_name}' "
                    f"(result={lock_val!r}, timeout={_INIT_LOCK_TIMEOUT}s)"
                )
            lock_acquired = True
            try:
                if not _is_db_initialized(conn):
                    init_schema(conn)
                    _ensure_indexes(conn)
                    from app.db.seed import seed_database
                    seed_database(conn)
                    conn.commit()
                # Recheck under the existing MySQL lock. Install after seeding
                # so the initial sample movies are not reported as user actions.
                missing = _missing_mysql_catalog_objects(conn)
                for name, statement in _MYSQL_CATALOG_DDL.items():
                    if name in missing:
                        if name in ("fv_review_count", "fv_watchlist_count"):
                            _upgrade_count_procedure(conn, name)
                        conn.execute(statement).close()
            except Exception:
                try:
                    conn.rollback()
                except Exception as rb_exc:
                    conn._broken = True
                    logger.warning("Rollback after failed initialization raised: %s", rb_exc)
                raise
            finally:
                if lock_acquired:
                    try:
                        rel_cur = conn.execute("SELECT RELEASE_LOCK(?)", (lock_name,))
                        try:
                            rel_row = rel_cur.fetchone()
                        finally:
                            rel_cur.close()
                        rel_val = rel_row[0] if rel_row is not None else None
                        if rel_val != 1:
                            conn._pool_discard = True
                            logger.warning(
                                "Unexpected RELEASE_LOCK result for '%s': %r", lock_name, rel_val
                            )
                    except Exception as rel_exc:
                        conn._pool_discard = True
                        conn._broken = True
                        logger.warning(
                            "Failed to release MySQL initialization lock '%s': %s", lock_name, rel_exc
                        )
                conn._in_init_lock = False
        else:
            try:
                try:
                    conn.execute("PRAGMA journal_mode = WAL;").close()
                except sqlite3.OperationalError:
                    pass
                init_schema(conn)
                _ensure_indexes(conn)
                from app.db.seed import seed_database
                seed_database(conn)
            except Exception:
                try:
                    conn.rollback()
                except Exception as rb_exc:
                    logger.warning("Rollback after failed SQLite initialization raised: %s", rb_exc)
                raise
        _INITIALIZED_DBS.add(conn.target_key)


@contextmanager
def get_db():
    conn = _acquire_connection()
    try:
        ensure_initialized(conn)
        yield conn
        if not conn._broken:
            conn.commit()
    except Exception:
        try:
            conn.rollback()
        except Exception as rb_exc:
            conn._broken = True
            logger.warning("Rollback on request error raised: %s", rb_exc)
        raise
    finally:
        conn.close()


def build_schema_ddl(dialect: str) -> str:
    """Return the normalized 3NF relational DDL script for MySQL or SQLite."""
    if dialect == "mysql":
        pk_type = "INT NOT NULL AUTO_INCREMENT PRIMARY KEY"
        fk_int = "INT"
        float_type = "DOUBLE"
        title_type = "VARCHAR(255)"
        name_type = "VARCHAR(150)"
        genre_type = "VARCHAR(100)"
        username_type = "VARCHAR(64)"
        password_type = "VARCHAR(255)"
        date_type = "VARCHAR(32)"
        url_type = "VARCHAR(512)"
        rating_label_type = "VARCHAR(20)"
        table_suffix = " ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci"
        pragma_line = ""
        movies_idx = ",\n            INDEX idx_movies_title (Title),\n            INDEX idx_movies_year (ReleaseYear)"
        actors_idx = ",\n            INDEX idx_actors_name (FullName)"
        directors_idx = ",\n            INDEX idx_directors_name (FullName)"
        username_unique = ""
        users_idx = ",\n            UNIQUE KEY uq_users_username_nocase (Username)"
        cast_idx = ",\n            INDEX idx_movie_cast_actor (ActorID, MovieID)"
        movie_directors_idx = ",\n            INDEX idx_movie_directors_director (DirectorID, MovieID)"
        movie_genres_idx = ",\n            INDEX idx_movie_genres_genre (GenreID, MovieID)"
        watchlist_idx = ",\n            INDEX idx_watchlist_user (UserID)"
        reviews_idx = ",\n            INDEX idx_reviews_movie (MovieID, ReviewDate, ReviewID)"
        post_indexes = ""
    else:
        pk_type = "INTEGER PRIMARY KEY AUTOINCREMENT"
        fk_int = "INTEGER"
        float_type = "REAL"
        title_type = "TEXT"
        name_type = "TEXT"
        genre_type = "TEXT"
        username_type = "TEXT"
        password_type = "TEXT"
        date_type = "TEXT"
        url_type = "TEXT"
        rating_label_type = "TEXT"
        table_suffix = ""
        pragma_line = "PRAGMA foreign_keys = ON;"
        movies_idx = ""
        actors_idx = ""
        directors_idx = ""
        username_unique = " UNIQUE"
        users_idx = ""
        cast_idx = ""
        movie_directors_idx = ""
        movie_genres_idx = ""
        watchlist_idx = ""
        reviews_idx = ""
        post_indexes = """
        CREATE INDEX IF NOT EXISTS idx_movies_title ON movies(Title);
        CREATE INDEX IF NOT EXISTS idx_movies_year ON movies(ReleaseYear);
        CREATE INDEX IF NOT EXISTS idx_actors_name ON actors(FullName);
        CREATE INDEX IF NOT EXISTS idx_directors_name ON directors(FullName);
        CREATE INDEX IF NOT EXISTS idx_movie_cast_actor ON movie_cast(ActorID, MovieID);
        CREATE INDEX IF NOT EXISTS idx_movie_directors_director ON movie_directors(DirectorID, MovieID);
        CREATE INDEX IF NOT EXISTS idx_movie_genres_genre ON movie_genres(GenreID, MovieID);
        CREATE INDEX IF NOT EXISTS idx_reviews_movie ON reviews(MovieID, ReviewDate, ReviewID);
        CREATE INDEX IF NOT EXISTS idx_watchlist_user ON watchlist(UserID);
        CREATE UNIQUE INDEX IF NOT EXISTS uq_users_username_nocase ON users(LOWER(Username));
        """

    return f"""
        {pragma_line}

        CREATE TABLE IF NOT EXISTS movies (
            MovieID       {pk_type},
            Title         {title_type} NOT NULL,
            ReleaseYear   {fk_int} NOT NULL CHECK (ReleaseYear >= 1888),
            Runtime       {fk_int} CHECK (Runtime IS NULL OR Runtime > 0),
            Description   TEXT,
            PosterURL     {url_type},
            ContentRating {rating_label_type}{movies_idx}
        ){table_suffix};

        CREATE TABLE IF NOT EXISTS actors (
            ActorID   {pk_type},
            FullName  {name_type} NOT NULL,
            BirthDate {date_type},
            PhotoURL  {url_type}{actors_idx}
        ){table_suffix};

        CREATE TABLE IF NOT EXISTS directors (
            DirectorID {pk_type},
            FullName   {name_type} NOT NULL,
            BirthDate  {date_type}{directors_idx}
        ){table_suffix};

        CREATE TABLE IF NOT EXISTS genres (
            GenreID   {pk_type},
            GenreName {genre_type} NOT NULL UNIQUE
        ){table_suffix};

        CREATE TABLE IF NOT EXISTS users (
            UserID   {pk_type},
            Username {username_type} NOT NULL{username_unique},
            Password {password_type} NOT NULL,
            JoinDate {date_type} NOT NULL{users_idx}
        ){table_suffix};

        CREATE TABLE IF NOT EXISTS movie_cast (
            CastID  {pk_type},
            MovieID {fk_int} NOT NULL,
            ActorID {fk_int} NOT NULL,
            UNIQUE (MovieID, ActorID),
            FOREIGN KEY (MovieID) REFERENCES movies(MovieID) ON DELETE CASCADE ON UPDATE CASCADE,
            FOREIGN KEY (ActorID) REFERENCES actors(ActorID) ON DELETE CASCADE ON UPDATE CASCADE{cast_idx}
        ){table_suffix};

        CREATE TABLE IF NOT EXISTS movie_directors (
            MovieDirectorID {pk_type},
            MovieID         {fk_int} NOT NULL,
            DirectorID      {fk_int} NOT NULL,
            UNIQUE (MovieID, DirectorID),
            FOREIGN KEY (MovieID) REFERENCES movies(MovieID) ON DELETE CASCADE ON UPDATE CASCADE,
            FOREIGN KEY (DirectorID) REFERENCES directors(DirectorID) ON DELETE CASCADE ON UPDATE CASCADE{movie_directors_idx}
        ){table_suffix};

        CREATE TABLE IF NOT EXISTS movie_genres (
            MovieGenreID {pk_type},
            MovieID      {fk_int} NOT NULL,
            GenreID      {fk_int} NOT NULL,
            UNIQUE (MovieID, GenreID),
            FOREIGN KEY (MovieID) REFERENCES movies(MovieID) ON DELETE CASCADE ON UPDATE CASCADE,
            FOREIGN KEY (GenreID) REFERENCES genres(GenreID) ON DELETE CASCADE ON UPDATE CASCADE{movie_genres_idx}
        ){table_suffix};

        CREATE TABLE IF NOT EXISTS watchlist (
            WatchlistID {pk_type},
            UserID      {fk_int} NOT NULL,
            MovieID     {fk_int} NOT NULL,
            UNIQUE (UserID, MovieID),
            FOREIGN KEY (UserID) REFERENCES users(UserID) ON DELETE CASCADE ON UPDATE CASCADE,
            FOREIGN KEY (MovieID) REFERENCES movies(MovieID) ON DELETE CASCADE ON UPDATE CASCADE{watchlist_idx}
        ){table_suffix};

        CREATE TABLE IF NOT EXISTS reviews (
            ReviewID   {pk_type},
            UserID     {fk_int} NOT NULL,
            MovieID    {fk_int} NOT NULL,
            Rating     {float_type} NOT NULL CHECK (Rating >= 1.0 AND Rating <= 10.0),
            ReviewText TEXT,
            ReviewDate {date_type} NOT NULL,
            UNIQUE (UserID, MovieID),
            FOREIGN KEY (UserID) REFERENCES users(UserID) ON DELETE CASCADE ON UPDATE CASCADE,
            FOREIGN KEY (MovieID) REFERENCES movies(MovieID) ON DELETE CASCADE ON UPDATE CASCADE{reviews_idx}
        ){table_suffix};
        {post_indexes}
    """


def init_schema(conn: DatabaseConnection) -> None:
    """Create the normalized 3NF relational schema for either MySQL or SQLite."""
    conn.executescript(build_schema_ddl(conn.dialect))
    conn.commit()
