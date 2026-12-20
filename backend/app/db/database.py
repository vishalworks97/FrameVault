from contextlib import contextmanager
import hashlib
import logging
import os
from pathlib import Path
import re
import sqlite3
import ssl
import threading
from typing import Any, Iterable, Optional
from urllib.parse import parse_qs, unquote, urlparse

import pymysql

from app.core import config as app_config

logger = logging.getLogger("framevault.db")

DB_PATH = Path(app_config.DEFAULT_DB_PATH)
_INIT_LOCK = threading.Lock()
_INITIALIZED_DBS: set[str] = set()
_VALID_DB_NAME_RE = re.compile(r"^[A-Za-z0-9_]{1,64}$")
_INIT_LOCK_TIMEOUT = int(os.getenv("FRAMEVAULT_INIT_LOCK_TIMEOUT", "30") or "30")

INTEGRITY_ERRORS = (sqlite3.IntegrityError, pymysql.err.IntegrityError)


class CaseInsensitiveRow:
    """Row wrapper supporting both positional indexing (row[0]) and case-insensitive key lookup (row['MovieID'])."""

    def __init__(self, columns: list[str], values: tuple[Any, ...]):
        self._values = tuple(values)
        self._by_lower = {col.lower(): val for col, val in zip(columns, values)}

    def __getitem__(self, key: int | str) -> Any:
        if isinstance(key, int):
            return self._values[key]
        return self._by_lower[key.lower()]


class CursorAdapter:
    def __init__(self, raw_cursor: Any, dialect: str):
        self._cur = raw_cursor
        self._dialect = dialect
        self._columns = [d[0] for d in (raw_cursor.description or [])]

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
        return CaseInsensitiveRow(self._columns, tuple(row))

    def fetchall(self) -> list[CaseInsensitiveRow]:
        rows = self._cur.fetchall()
        return [CaseInsensitiveRow(self._columns, tuple(r)) for r in rows]


def _translate_placeholders(sql: str, dialect: str) -> str:
    if dialect != "mysql":
        return sql
    # Translate ? placeholders to %s outside single-quoted string literals,
    # and escape literal % characters as %% so PyMySQL formatting works safely.
    out: list[str] = []
    in_quote = False
    i = 0
    while i < len(sql):
        ch = sql[i]
        if ch == "'":
            if in_quote and i + 1 < len(sql) and sql[i + 1] == "'":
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


class DatabaseConnection:
    """Unified connection facade supporting MySQL (Cloud/Local via PyMySQL) and SQLite fallback."""

    def __init__(self, raw_conn: Any, dialect: str, target_key: str):
        self.raw_conn = raw_conn
        self.dialect = dialect
        self.target_key = target_key

    def execute(self, sql: str, params: Iterable[Any] = ()) -> CursorAdapter:
        translated = _translate_placeholders(sql, self.dialect)
        cur = self.raw_conn.cursor()
        cur.execute(translated, tuple(params))
        return CursorAdapter(cur, self.dialect)

    def insert_returning_id(self, sql: str, params: Iterable[Any], id_col: str) -> int:
        cur = self.execute(sql, params)
        return int(cur.lastrowid)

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

    def executescript(self, script: str) -> None:
        if self.dialect == "sqlite":
            self.raw_conn.executescript(script)
            return
        cur = self.raw_conn.cursor()
        for stmt in script.split(";"):
            clean = stmt.strip()
            if clean:
                cur.execute(clean)

    def commit(self) -> None:
        self.raw_conn.commit()

    def rollback(self) -> None:
        self.raw_conn.rollback()

    def close(self) -> None:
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


def _connect_mysql(params: dict[str, Any]) -> DatabaseConnection:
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
        conn = pymysql.connect(**connect_kwargs)
    except pymysql.err.OperationalError as exc:
        # Automatically create the target database if it does not exist yet (e.g., fresh local MySQL or TiDB Cloud).
        db_name = params["database"]
        if exc.args and exc.args[0] == 1049 and _VALID_DB_NAME_RE.match(db_name):
            bootstrap_kwargs = {k: v for k, v in connect_kwargs.items() if k != "database"}
            boot_conn = pymysql.connect(**bootstrap_kwargs)
            try:
                cur = boot_conn.cursor()
                cur.execute(
                    f"CREATE DATABASE IF NOT EXISTS `{db_name}` "
                    "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
                )
                boot_conn.commit()
            finally:
                boot_conn.close()
            conn = pymysql.connect(**connect_kwargs)
        else:
            raise

    target_key = f"mysql:{params['host']}:{params['port']}/{params['database']}"
    return DatabaseConnection(conn, "mysql", target_key)


def get_db_path() -> Path:
    return DB_PATH


def set_db_path(path: Path) -> None:
    global DB_PATH
    DB_PATH = Path(path)
    with _INIT_LOCK:
        _INITIALIZED_DBS.discard(str(DB_PATH.resolve()))


def create_connection(db_path: Path | None = None) -> DatabaseConnection:
    if db_path is None:
        mysql_params = _parse_mysql_connection_params()
        if mysql_params is not None:
            return _connect_mysql(mysql_params)

    target = Path(db_path or DB_PATH)
    target.parent.mkdir(parents=True, exist_ok=True)
    raw = sqlite3.connect(str(target), check_same_thread=False)
    raw.execute("PRAGMA foreign_keys = ON;")
    return DatabaseConnection(raw, "sqlite", str(target.resolve()))


def _init_lock_name(target_key: str) -> str:
    """Return a deterministic, MySQL-safe (<= 64 chars) initialization lock name per database."""
    digest = hashlib.sha256(target_key.encode("utf-8")).hexdigest()[:32]
    return f"fv_init_{digest}"


def ensure_initialized(conn: DatabaseConnection) -> None:
    if conn.target_key in _INITIALIZED_DBS:
        return
    with _INIT_LOCK:
        if conn.target_key in _INITIALIZED_DBS:
            return
        if conn.dialect == "mysql":
            # Prevent concurrent serverless cold-start instances from racing on schema/seed.
            lock_name = _init_lock_name(conn.target_key)
            lock_row = conn.execute(
                "SELECT GET_LOCK(?, ?)", (lock_name, _INIT_LOCK_TIMEOUT)
            ).fetchone()
            lock_val = lock_row[0] if lock_row is not None else None
            if lock_val != 1:
                raise RuntimeError(
                    f"Failed to acquire MySQL initialization lock '{lock_name}' "
                    f"(result={lock_val!r}, timeout={_INIT_LOCK_TIMEOUT}s)"
                )
            try:
                init_schema(conn)
                from app.db.seed import seed_database
                seed_database(conn)
                conn.commit()
            except Exception:
                try:
                    conn.rollback()
                except Exception as rb_exc:
                    logger.warning("Rollback after failed initialization raised: %s", rb_exc)
                raise
            finally:
                try:
                    rel_row = conn.execute("SELECT RELEASE_LOCK(?)", (lock_name,)).fetchone()
                    rel_val = rel_row[0] if rel_row is not None else None
                    if rel_val != 1:
                        logger.warning(
                            "Unexpected RELEASE_LOCK result for '%s': %r", lock_name, rel_val
                        )
                except Exception as rel_exc:
                    logger.warning(
                        "Failed to release MySQL initialization lock '%s': %s", lock_name, rel_exc
                    )
        else:
            try:
                init_schema(conn)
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
    conn = create_connection()
    try:
        ensure_initialized(conn)
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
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
        users_idx = ",\n            UNIQUE KEY uq_users_username_nocase (Username)"
        watchlist_idx = ",\n            INDEX idx_watchlist_user (UserID)"
        reviews_idx = ",\n            INDEX idx_reviews_movie (MovieID)"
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
        users_idx = ""
        watchlist_idx = ""
        reviews_idx = ""
        post_indexes = """
        CREATE INDEX IF NOT EXISTS idx_movies_title ON movies(Title);
        CREATE INDEX IF NOT EXISTS idx_movies_year ON movies(ReleaseYear);
        CREATE INDEX IF NOT EXISTS idx_actors_name ON actors(FullName);
        CREATE INDEX IF NOT EXISTS idx_reviews_movie ON reviews(MovieID);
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
            BirthDate  {date_type}
        ){table_suffix};

        CREATE TABLE IF NOT EXISTS genres (
            GenreID   {pk_type},
            GenreName {genre_type} NOT NULL UNIQUE
        ){table_suffix};

        CREATE TABLE IF NOT EXISTS users (
            UserID   {pk_type},
            Username {username_type} NOT NULL UNIQUE,
            Password {password_type} NOT NULL,
            JoinDate {date_type} NOT NULL{users_idx}
        ){table_suffix};

        CREATE TABLE IF NOT EXISTS movie_cast (
            CastID  {pk_type},
            MovieID {fk_int} NOT NULL,
            ActorID {fk_int} NOT NULL,
            UNIQUE (MovieID, ActorID),
            FOREIGN KEY (MovieID) REFERENCES movies(MovieID) ON DELETE CASCADE ON UPDATE CASCADE,
            FOREIGN KEY (ActorID) REFERENCES actors(ActorID) ON DELETE CASCADE ON UPDATE CASCADE
        ){table_suffix};

        CREATE TABLE IF NOT EXISTS movie_directors (
            MovieDirectorID {pk_type},
            MovieID         {fk_int} NOT NULL,
            DirectorID      {fk_int} NOT NULL,
            UNIQUE (MovieID, DirectorID),
            FOREIGN KEY (MovieID) REFERENCES movies(MovieID) ON DELETE CASCADE ON UPDATE CASCADE,
            FOREIGN KEY (DirectorID) REFERENCES directors(DirectorID) ON DELETE CASCADE ON UPDATE CASCADE
        ){table_suffix};

        CREATE TABLE IF NOT EXISTS movie_genres (
            MovieGenreID {pk_type},
            MovieID      {fk_int} NOT NULL,
            GenreID      {fk_int} NOT NULL,
            UNIQUE (MovieID, GenreID),
            FOREIGN KEY (MovieID) REFERENCES movies(MovieID) ON DELETE CASCADE ON UPDATE CASCADE,
            FOREIGN KEY (GenreID) REFERENCES genres(GenreID) ON DELETE CASCADE ON UPDATE CASCADE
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
