from pathlib import Path
import sys
import threading
import time
from unittest import mock
import pymysql
import pytest

BACKEND_DIR = Path(__file__).resolve().parents[1]
PROJECT_ROOT = BACKEND_DIR.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core import config as app_config  # noqa: E402
from app.db import database as db_mod  # noqa: E402
from app.db import seed as seed_mod  # noqa: E402
from app.db.database import (  # noqa: E402
    INTEGRITY_ERRORS,
    CaseInsensitiveRow,
    CursorAdapter,
    DatabaseConnection,
    _INITIALIZED_DBS,
    _init_lock_name,
    _is_mysql_url,
    _parse_mysql_connection_params,
    _translate_placeholders,
    build_schema_ddl,
    close_all_pools,
    create_connection,
    ensure_initialized,
    get_db,
    set_db_path,
)


@pytest.fixture(autouse=True)
def isolate_mysql_config(monkeypatch):
    """Prevent database tests from ever inheriting external MySQL configuration."""
    monkeypatch.setattr(app_config, "MYSQL_URL", "")
    monkeypatch.setattr(app_config, "DATABASE_URL", "")
    monkeypatch.setattr(app_config, "MYSQL_HOST", "")
    monkeypatch.setattr(app_config, "MYSQL_USER", "")
    monkeypatch.setattr(app_config, "MYSQL_PASSWORD", "")
    monkeypatch.setattr(app_config, "MYSQL_SSL_MODE", "")
    yield
    close_all_pools()


@pytest.fixture()
def db_conn(tmp_path):
    test_db = tmp_path / "db_audit.db"
    set_db_path(test_db)
    conn = create_connection(test_db)
    ensure_initialized(conn)
    try:
        yield conn
    finally:
        conn.close()


def test_schema_tables_indexes_and_seed_integrity(db_conn):
    tables = {
        r[0]
        for r in db_conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
        ).fetchall()
    }
    expected_tables = {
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
    }
    assert expected_tables == tables

    indexes = {
        r[0]
        for r in db_conn.execute(
            "SELECT name FROM sqlite_master WHERE type='index' AND name NOT LIKE 'sqlite_%'"
        ).fetchall()
    }
    assert {
        "idx_movies_title",
        "idx_movies_year",
        "idx_actors_name",
        "idx_reviews_movie",
        "idx_watchlist_user",
        "uq_users_username_nocase",
    }.issubset(indexes)

    # Foreign keys pragma active
    assert db_conn.execute("PRAGMA foreign_keys").fetchone()[0] == 1

    # Seed counts & every movie has >=1 genre and >=1 director
    assert db_conn.execute("SELECT COUNT(*) FROM movies").fetchone()[0] == 97
    assert db_conn.execute("SELECT COUNT(*) FROM actors").fetchone()[0] == 101
    assert db_conn.execute("SELECT COUNT(*) FROM genres").fetchone()[0] == 17

    movies_without_genre = db_conn.execute(
        "SELECT COUNT(*) FROM movies m LEFT JOIN movie_genres mg ON m.MovieID = mg.MovieID WHERE mg.MovieID IS NULL"
    ).fetchone()[0]
    movies_without_director = db_conn.execute(
        "SELECT COUNT(*) FROM movies m LEFT JOIN movie_directors md ON m.MovieID = md.MovieID WHERE md.MovieID IS NULL"
    ).fetchone()[0]
    assert movies_without_genre == 0
    assert movies_without_director == 0

    # Verify all seeded PosterURL and PhotoURL files exist on disk
    for row in db_conn.execute("SELECT PosterURL FROM movies").fetchall():
        rel = row["PosterURL"].lstrip("/")
        assert (PROJECT_ROOT / rel).is_file(), f"Missing poster asset: {rel}"

    for row in db_conn.execute("SELECT PhotoURL FROM actors").fetchall():
        rel = row["PhotoURL"].lstrip("/")
        assert (PROJECT_ROOT / rel).is_file(), f"Missing actor asset: {rel}"


def test_unique_check_and_foreign_key_constraints(db_conn):
    # Duplicate genre rejected
    with pytest.raises(INTEGRITY_ERRORS):
        db_conn.execute("INSERT INTO genres (GenreName) VALUES (?)", ("Sci-Fi",))

    # Case-insensitive duplicate username rejected
    with pytest.raises(INTEGRITY_ERRORS):
        db_conn.execute(
            "INSERT INTO users (Username, Password, JoinDate) VALUES (?, ?, ?)",
            ("NOIR_CRITIC", "hash", "2026-12-13"),
        )

    # CHECK constraints on movies (ReleaseYear >= 1888, Runtime > 0)
    with pytest.raises(INTEGRITY_ERRORS):
        db_conn.execute(
            "INSERT INTO movies (Title, ReleaseYear, Runtime) VALUES (?, ?, ?)",
            ("Invalid Era", 1800, 90),
        )
    with pytest.raises(INTEGRITY_ERRORS):
        db_conn.execute(
            "INSERT INTO movies (Title, ReleaseYear, Runtime) VALUES (?, ?, ?)",
            ("Zero Runtime", 2020, 0),
        )

    # CHECK constraints on reviews (Rating in [1.0, 10.0])
    with pytest.raises(INTEGRITY_ERRORS):
        db_conn.execute(
            "INSERT INTO reviews (UserID, MovieID, Rating, ReviewText, ReviewDate) VALUES (?, ?, ?, ?, ?)",
            (1, 4, 0.5, "Too low", "2026-12-13"),
        )
    with pytest.raises(INTEGRITY_ERRORS):
        db_conn.execute(
            "INSERT INTO reviews (UserID, MovieID, Rating, ReviewText, ReviewDate) VALUES (?, ?, ?, ?, ?)",
            (1, 4, 10.5, "Too high", "2026-12-13"),
        )

    # Foreign key constraint rejects invalid UserID / MovieID
    with pytest.raises(INTEGRITY_ERRORS):
        db_conn.execute(
            "INSERT INTO watchlist (UserID, MovieID) VALUES (?, ?)",
            (99999, 1),
        )
    with pytest.raises(INTEGRITY_ERRORS):
        db_conn.execute(
            "INSERT INTO reviews (UserID, MovieID, Rating, ReviewText, ReviewDate) VALUES (?, ?, ?, ?, ?)",
            (1, 99999, 8.0, "Ghost movie", "2026-12-13"),
        )

    # Unique composite constraints on junction/interaction tables
    with pytest.raises(INTEGRITY_ERRORS):
        db_conn.execute("INSERT INTO movie_cast (MovieID, ActorID) VALUES (?, ?)", (1, 1))
        db_conn.execute("INSERT INTO movie_cast (MovieID, ActorID) VALUES (?, ?)", (1, 1))


def test_cascading_deletes_and_zero_orphans(db_conn):
    # Deleting a movie must cascade across movie_cast, movie_directors, movie_genres, reviews, watchlist
    target_movie = db_conn.execute(
        "SELECT MovieID FROM movies WHERE Title = ?", ("The Dark Knight",)
    ).fetchone()[0]

    assert db_conn.execute("SELECT COUNT(*) FROM reviews WHERE MovieID = ?", (target_movie,)).fetchone()[0] > 0
    assert db_conn.execute("SELECT COUNT(*) FROM movie_cast WHERE MovieID = ?", (target_movie,)).fetchone()[0] > 0

    db_conn.execute("DELETE FROM movies WHERE MovieID = ?", (target_movie,))
    db_conn.commit()

    for table in ("movie_cast", "movie_directors", "movie_genres", "reviews", "watchlist"):
        leftovers = db_conn.execute(
            f"SELECT COUNT(*) FROM {table} WHERE MovieID = ?", (target_movie,)
        ).fetchone()[0]
        assert leftovers == 0, f"Orphan rows remained in {table}"

    # Verify query performance on core catalog + details joins
    start = time.perf_counter()
    rows = db_conn.execute(
        """
        SELECT m.MovieID, m.Title, COALESCE(AVG(r.Rating), 0.0) AS avg_rating
        FROM movies m
        LEFT JOIN reviews r ON m.MovieID = r.MovieID
        GROUP BY m.MovieID, m.Title
        ORDER BY avg_rating DESC
        """
    ).fetchall()
    elapsed_ms = (time.perf_counter() - start) * 1000
    assert len(rows) == 96
    assert elapsed_ms < 250.0


def test_mysql_ddl_url_parsing_and_dialect_sql(monkeypatch):
    from app.core import config as app_config

    ddl = build_schema_ddl("mysql")
    assert "INT NOT NULL AUTO_INCREMENT PRIMARY KEY" in ddl
    assert "ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci" in ddl
    assert "CREATE INDEX IF NOT EXISTS" not in ddl
    assert "AUTOINCREMENT" not in ddl
    assert "SERIAL" not in ddl
    assert "UNIQUE KEY uq_users_username_nocase (Username)" in ddl
    assert "INDEX idx_movies_title (Title)" in ddl

    # URL & TLS parsing for cloud MySQL vs localhost MySQL
    assert _is_mysql_url("mysql://user:pass@localhost:3306/framevault")
    assert _is_mysql_url("mysql+pymysql://u:p@db.tidbcloud.com:4000/test?sslmode=require")
    assert not _is_mysql_url("postgresql://user:pass@neon.tech/neondb")

    monkeypatch.setattr(app_config, "MYSQL_URL", "mysql://myuser:s%40cret@cloud.example.com:3307/framevault")
    monkeypatch.setattr(app_config, "DATABASE_URL", "")
    params = _parse_mysql_connection_params()
    assert params is not None
    assert params["host"] == "cloud.example.com"
    assert params["port"] == 3307
    assert params["user"] == "myuser"
    assert params["password"] == "s@cret"
    assert params["database"] == "framevault"
    assert params["ssl"] is not None

    monkeypatch.setattr(app_config, "MYSQL_URL", "mysql://root:pw@localhost:3306/framevault")
    local_params = _parse_mysql_connection_params()
    assert local_params is not None and local_params["ssl"] is None

    # Verify MySQL insert_ignore & query placeholder translation
    executed: list[tuple[str, tuple]] = []

    class FakeRawCursor:
        description = []
        lastrowid = 7
        rowcount = 1

        def execute(self, sql, args):
            executed.append((sql, args))

        def fetchone(self):
            return None

        def fetchall(self):
            return []

    class FakeRawConn:
        def cursor(self):
            return FakeRawCursor()

    mysql_conn = DatabaseConnection(FakeRawConn(), "mysql", "mysql:fake")
    mysql_conn.insert_ignore("watchlist", ("UserID", "MovieID"), (3, 9))
    assert executed[-1][0] == "INSERT INTO watchlist (UserID, MovieID) VALUES (%s, %s) ON DUPLICATE KEY UPDATE UserID = UserID"
    assert executed[-1][1] == (3, 9)

    # Search wildcard escaping should avoid backslashes and translate cleanly to %s
    assert _translate_placeholders("LOWER(Title) LIKE ? ESCAPE '!'", "mysql") == "LOWER(Title) LIKE %s ESCAPE '!'"


def _make_fake_mysql_conn(target_key: str, *, get_lock_result=(1,), release_lock_result=(1,), get_lock_exc=None, release_lock_exc=None, initialized=False):
    """Create a lightweight mocked MySQL DatabaseConnection for lock/rollback tests."""
    events: list[str] = []

    class FakeCur:
        def __init__(self, rows):
            self._rows = list(rows)
            self._idx = 0
            self.description = [("v",)] if rows else []
            self.lastrowid = 1
            self.rowcount = len(rows)

        def execute(self, sql, args=()):
            u = sql.upper()
            if "GET_LOCK" in u:
                events.append("GET_LOCK")
                if get_lock_exc is not None:
                    raise get_lock_exc
                self._rows = [] if get_lock_result is None else [get_lock_result]
            elif "RELEASE_LOCK" in u:
                events.append("RELEASE_LOCK")
                if release_lock_exc is not None:
                    raise release_lock_exc
                self._rows = [] if release_lock_result is None else [release_lock_result]
            elif "INFORMATION_SCHEMA.TABLES" in u:
                events.append("CHECK_TABLES")
                self._rows = [(t,) for t in db_mod._EXPECTED_TABLES] if initialized else []
            elif "INFORMATION_SCHEMA.STATISTICS" in u:
                events.append("CHECK_INDEXES")
                self._rows = [(n,) for n in db_mod._REQUIRED_INDEX_NAMES] if initialized else []
            elif "SELECT 1 FROM MOVIES" in u:
                events.append("CHECK_MOVIES")
                self._rows = [(1,)] if initialized else []
            else:
                events.append(f"SQL:{sql.strip().split()[0].upper()}")
                self._rows = []
            self.description = [("v",)] if self._rows else []
            self._idx = 0

        def fetchone(self):
            if self._idx < len(self._rows):
                r = self._rows[self._idx]
                self._idx += 1
                return r
            return None

        def fetchall(self):
            rem = self._rows[self._idx:]
            self._idx = len(self._rows)
            return rem

        def close(self):
            pass

    class FakeRaw:
        open = True

        def cursor(self):
            return FakeCur([])

        def commit(self):
            events.append("COMMIT")

        def rollback(self):
            events.append("ROLLBACK")

        def close(self):
            self.open = False
            events.append("CLOSE")

    conn = DatabaseConnection(FakeRaw(), "mysql", target_key)
    return conn, events


def test_seed_complete_dataset_and_idempotency(db_conn):
    expected_counts = {
        "movies": 97,
        "actors": 101,
        "directors": 49,
        "genres": 17,
        "users": 2,
        "reviews": 15,
        "watchlist": 4,
        "movie_genres": 266,
        "movie_directors": 104,
        "movie_cast": 275,
    }
    for table, expected in expected_counts.items():
        actual = db_conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        assert actual == expected, f"{table}: expected {expected}, got {actual}"

    # Add user-generated record and verify re-seeding/re-init preserves it without duplicates
    db_conn.execute(
        "INSERT INTO users (Username, Password, JoinDate) VALUES (?, ?, ?)",
        ("custom_user", "hash", "2026-12-15"),
    )
    db_conn.commit()
    _INITIALIZED_DBS.discard(db_conn.target_key)
    ensure_initialized(db_conn)
    seed_mod.seed_database(db_conn)

    assert db_conn.execute("SELECT COUNT(*) FROM movies").fetchone()[0] == 97
    assert db_conn.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 3
    assert db_conn.execute("SELECT COUNT(*) FROM users WHERE Username = ?", ("custom_user",)).fetchone()[0] == 1


def test_seed_partial_failure_rolls_back_and_retry_succeeds(tmp_path):
    test_db = tmp_path / "seed_rollback.db"
    set_db_path(test_db)
    conn = create_connection(test_db)
    try:
        orig_insert_ignore_many = conn.insert_ignore_many

        def fail_on_cast(table, columns, params_seq):
            if table == "movie_cast":
                raise RuntimeError("Simulated midpoint seed failure")
            return orig_insert_ignore_many(table, columns, params_seq)

        with mock.patch.object(conn, "insert_ignore_many", side_effect=fail_on_cast):
            with pytest.raises(RuntimeError, match="Simulated midpoint seed failure"):
                ensure_initialized(conn)

        assert conn.target_key not in _INITIALIZED_DBS

        # Verify zero partial rows remain on both the same connection and a fresh connection
        check_conn = create_connection(test_db)
        try:
            for table in (
                "genres", "directors", "actors", "movies",
                "movie_genres", "movie_directors", "movie_cast",
                "users", "reviews", "watchlist",
            ):
                assert conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0] == 0, f"dirty {table}"
                assert check_conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0] == 0, f"committed {table}"
        finally:
            check_conn.close()

        # Retry after failure succeeds cleanly with full dataset and no duplicates
        ensure_initialized(conn)
        assert conn.target_key in _INITIALIZED_DBS
        assert conn.execute("SELECT COUNT(*) FROM movies").fetchone()[0] == 97
        assert conn.execute("SELECT COUNT(*) FROM movie_cast").fetchone()[0] == 275
    finally:
        conn.close()


def test_seed_partial_existing_db_preserves_data(tmp_path):
    test_db = tmp_path / "partial_existing.db"
    set_db_path(test_db)
    conn = create_connection(test_db)
    try:
        db_mod.init_schema(conn)
        conn.execute("INSERT INTO genres (GenreName) VALUES (?)", ("Action",))
        conn.execute("INSERT INTO directors (FullName, BirthDate) VALUES (?, ?)", ("Christopher Nolan", "1970-07-30"))
        conn.execute(
            "INSERT INTO actors (FullName, BirthDate, PhotoURL) VALUES (?, ?, ?)",
            ("Christian Bale", "1974-01-30", "/assets/actors/bale.jpg"),
        )
        conn.execute(
            "INSERT INTO users (Username, Password, JoinDate) VALUES (?, ?, ?)",
            ("existing_member", "kept_hash", "2026-10-10"),
        )
        conn.commit()

        seed_mod.seed_database(conn)

        assert conn.execute("SELECT COUNT(*) FROM genres").fetchone()[0] == 17
        assert conn.execute("SELECT COUNT(*) FROM directors").fetchone()[0] == 49
        assert conn.execute("SELECT COUNT(*) FROM actors").fetchone()[0] == 101
        assert conn.execute("SELECT COUNT(*) FROM movies").fetchone()[0] == 97
        assert conn.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 3
        assert conn.execute("SELECT Password FROM users WHERE Username = ?", ("existing_member",)).fetchone()[0] == "kept_hash"
    finally:
        conn.close()


def test_mysql_init_lock_ownership_and_failure_handling():
    # Lock names must be DB-specific and satisfy MySQL 64-char limit
    name_a = _init_lock_name("mysql:host1:3306/db_a")
    name_b = _init_lock_name("mysql:host1:3306/db_b")
    assert name_a != name_b
    assert len(name_a) <= 64 and len(name_b) <= 64

    # Timeout (0) and NULL (None) must abort without init, seed, or RELEASE_LOCK
    for result in ((0,), (None,), None):
        target = f"mysql:test_lock_{result}"
        _INITIALIZED_DBS.discard(target)
        conn, events = _make_fake_mysql_conn(target, get_lock_result=result)
        with (
            mock.patch.object(db_mod, "init_schema") as m_schema,
            mock.patch.object(db_mod, "_ensure_indexes") as m_idx,
            mock.patch.object(seed_mod, "seed_database") as m_seed,
        ):
            with pytest.raises(RuntimeError, match="initialization lock"):
                ensure_initialized(conn)
            assert m_schema.call_count == 0
            assert m_idx.call_count == 0
            assert m_seed.call_count == 0
        assert "RELEASE_LOCK" not in events
        assert target not in _INITIALIZED_DBS

    # Seed exception after lock acquisition must ROLLBACK, never COMMIT, and release lock
    target_fail = "mysql:test_lock_fail"
    _INITIALIZED_DBS.discard(target_fail)
    conn, events = _make_fake_mysql_conn(target_fail, get_lock_result=(1,), release_lock_result=(1,))
    with (
        mock.patch.object(db_mod, "init_schema"),
        mock.patch.object(db_mod, "_ensure_indexes") as m_idx,
        mock.patch.object(seed_mod, "seed_database", side_effect=RuntimeError("seed exploded")),
    ):
        with pytest.raises(RuntimeError, match="seed exploded"):
            ensure_initialized(conn)
        assert m_idx.call_count == 1
    assert "COMMIT" not in events
    assert "ROLLBACK" in events
    assert events[-1] == "RELEASE_LOCK"
    assert not conn._pool_discard
    assert target_fail not in _INITIALIZED_DBS

    # Unexpected RELEASE_LOCK result marks pooled connection for discard
    target_rel_bad = "mysql:test_lock_rel_bad"
    _INITIALIZED_DBS.discard(target_rel_bad)
    conn, _ = _make_fake_mysql_conn(target_rel_bad, get_lock_result=(1,), release_lock_result=(0,))
    with (
        mock.patch.object(db_mod, "init_schema"),
        mock.patch.object(db_mod, "_ensure_indexes"),
        mock.patch.object(seed_mod, "seed_database"),
    ):
        ensure_initialized(conn)
    assert conn._pool_discard is True
    _INITIALIZED_DBS.discard(target_rel_bad)

    # Exception during GET_LOCK marks connection for discard without RELEASE_LOCK
    target_exc = "mysql:test_lock_exc"
    _INITIALIZED_DBS.discard(target_exc)
    conn, events = _make_fake_mysql_conn(target_exc, get_lock_exc=RuntimeError("lost lock call"))
    with pytest.raises(RuntimeError, match="lost lock call"):
        ensure_initialized(conn)
    assert conn._pool_discard is True
    assert "RELEASE_LOCK" not in events

    # Fast-path already-initialized DB skips GET_LOCK completely
    target_warm = "mysql:test_already_init"
    _INITIALIZED_DBS.discard(target_warm)
    conn, events = _make_fake_mysql_conn(target_warm, initialized=True)
    ensure_initialized(conn)
    assert "GET_LOCK" not in events
    assert target_warm in _INITIALIZED_DBS
    _INITIALIZED_DBS.discard(target_warm)


def test_mysql_connection_pool_reuse_isolation_and_recovery(monkeypatch):
    monkeypatch.setattr(app_config, "MYSQL_URL", "mysql://u:p@pool.test.local:3306/fv_pool?sslmode=disable")
    monkeypatch.setenv("FRAMEVAULT_DB_POOL_SIZE", "2")
    monkeypatch.setenv("FRAMEVAULT_DB_POOL_TIMEOUT", "0.2")
    monkeypatch.setenv("FRAMEVAULT_DB_POOL_PING_INTERVAL", "0.05")
    close_all_pools()
    target_key = "mysql:pool.test.local:3306/fv_pool"
    _INITIALIZED_DBS.add(target_key)

    state = {"created": 0, "closed": 0, "rollbacks": 0, "pings": 0, "fail_next_ping": False}
    lock = threading.Lock()

    class PoolFakeCursor:
        description = [("val",)]
        lastrowid = 1
        rowcount = 1

        def __init__(self, raw):
            self._raw = raw

        def execute(self, sql, args=()):
            if "DISCONNECT_ME" in sql:
                raise pymysql.err.OperationalError(2006, "MySQL server has gone away")

        def fetchone(self):
            return (self._raw.conn_id,)

        def fetchall(self):
            return [(self._raw.conn_id,)]

        def close(self):
            pass

    class PoolFakeConn:
        def __init__(self):
            with lock:
                state["created"] += 1
                self.conn_id = state["created"]
            self.open = True

        def cursor(self):
            return PoolFakeCursor(self)

        def commit(self):
            pass

        def rollback(self):
            with lock:
                state["rollbacks"] += 1

        def ping(self, reconnect=False):
            with lock:
                state["pings"] += 1
                if state["fail_next_ping"]:
                    state["fail_next_ping"] = False
                    raise pymysql.err.OperationalError(2006, "Gone away")

        def close(self):
            if self.open:
                self.open = False
                with lock:
                    state["closed"] += 1

    with mock.patch.object(db_mod.pymysql, "connect", side_effect=lambda **kw: PoolFakeConn()):
        # 1. Sequential requests reuse a single pooled connection
        for _ in range(6):
            with get_db() as conn:
                assert conn.execute("SELECT 1").fetchone()[0] == 1
        assert state["created"] == 1

        # 2. Ping failure replaces stale connection after idle interval
        time.sleep(0.08)
        state["fail_next_ping"] = True
        with get_db() as conn:
            conn_id = conn.execute("SELECT 1").fetchone()[0]
        assert conn_id == 2
        assert state["pings"] >= 1
        assert state["closed"] >= 1

        # 3. Pool exhaustion raises TimeoutError when max_size (2) is exceeded
        with get_db() as c1:
            with get_db() as c2:
                assert c1.raw_conn is not c2.raw_conn
                with pytest.raises(TimeoutError):
                    with get_db():
                        pass

        # 4. Rollback runs on exception and broken disconnect errors discard the connection
        closed_before = state["closed"]
        with pytest.raises(pymysql.err.OperationalError):
            with get_db() as c_bad:
                c_bad.execute("SELECT DISCONNECT_ME")
        assert state["closed"] == closed_before + 1

        # 5. Direct unreturned transaction rolls back on close() before pool reuse
        rb_before = state["rollbacks"]
        raw_conn = db_mod._acquire_connection()
        raw_conn.execute("SELECT 1")
        raw_conn.close()
        raw_conn.close()  # idempotent double close must not double-release
        assert state["rollbacks"] == rb_before + 1

        # 6. Session-tainting SQL discards pooled connection instead of reusing it
        closed_before = state["closed"]
        with get_db() as c_taint:
            c_taint.execute("SET @user_var = 42")
        assert state["closed"] == closed_before + 1

        # 7. Closed raw connection (open=False) is discarded on next acquire
        pool = next(iter(db_mod._MYSQL_POOLS.values()))
        with get_db() as c_stale:
            c_stale.raw_conn.open = False
        assert pool is not None
        with get_db() as c_fresh:
            assert c_fresh.raw_conn.open is True

        close_all_pools()
    _INITIALIZED_DBS.discard(target_key)


def test_concurrent_sqlite_init_and_multiple_db_paths(tmp_path):
    db_a = tmp_path / "path_a.db"
    db_b = tmp_path / "path_b.db"
    set_db_path(db_a)
    errors: list[Exception] = []
    barrier = threading.Barrier(6)

    def init_worker():
        c = create_connection(db_a)
        try:
            barrier.wait(timeout=5)
            ensure_initialized(c)
        except Exception as exc:
            errors.append(exc)
        finally:
            c.close()

    threads = [threading.Thread(target=init_worker) for _ in range(6)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(timeout=15)

    assert not errors
    ca = create_connection(db_a)
    cb = create_connection(db_b)
    try:
        ensure_initialized(cb)
        assert ca.execute("PRAGMA foreign_keys").fetchone()[0] == 1
        assert ca.execute("PRAGMA busy_timeout").fetchone()[0] >= 15000
        assert ca.execute("SELECT COUNT(*) FROM movies").fetchone()[0] == 97
        assert ca.execute("SELECT COUNT(*) FROM movie_cast").fetchone()[0] == 275

        # Mutating DB A must not leak into DB B
        ca.execute("DELETE FROM movies WHERE MovieID = 1")
        ca.commit()
        assert ca.execute("SELECT COUNT(*) FROM movies").fetchone()[0] == 96
        assert cb.execute("SELECT COUNT(*) FROM movies").fetchone()[0] == 97
    finally:
        ca.close()
        cb.close()


def test_existing_db_index_migration_and_adapter_semantics(tmp_path):
    legacy_db = tmp_path / "legacy.db"
    set_db_path(legacy_db)
    conn = create_connection(legacy_db)
    try:
        ensure_initialized(conn)
        # Drop the newly added indexes to simulate an existing pre-upgrade database
        for idx_name in ("idx_directors_name", "idx_movie_cast_actor", "idx_movie_directors_director", "idx_movie_genres_genre"):
            conn.execute(f"DROP INDEX IF EXISTS {idx_name}").close()
        conn.commit()
        _INITIALIZED_DBS.discard(conn.target_key)

        ensure_initialized(conn)
        indexes = {
            r[0]
            for r in conn.execute("SELECT name FROM sqlite_master WHERE type='index' AND name NOT LIKE 'sqlite_%'").fetchall()
        }
        assert {
            "idx_directors_name",
            "idx_movie_cast_actor",
            "idx_movie_directors_director",
            "idx_movie_genres_genre",
        }.issubset(indexes)

        # Verify query plans leverage the new junction indexes
        plan_genre = " ".join(
            r[3]
            for r in conn.execute(
                "EXPLAIN QUERY PLAN SELECT m.MovieID FROM movies m INNER JOIN movie_genres mg ON m.MovieID = mg.MovieID WHERE mg.GenreID = ?",
                (1,),
            ).fetchall()
        )
        assert "idx_movie_genres_genre" in plan_genre

        plan_actor = " ".join(
            r[3]
            for r in conn.execute(
                "EXPLAIN QUERY PLAN SELECT m.MovieID FROM movies m INNER JOIN movie_cast mc ON m.MovieID = mc.MovieID WHERE mc.ActorID = ?",
                (1,),
            ).fetchall()
        )
        assert "idx_movie_cast_actor" in plan_actor

        # Empty batch calls are safe no-ops
        assert conn.executemany("INSERT INTO genres (GenreName) VALUES (?)", []) == 0
        assert conn.insert_ignore_many("watchlist", ("UserID", "MovieID"), []) == 0
    finally:
        conn.close()

    # MySQL DDL should not define a duplicate UNIQUE constraint alongside uq_users_username_nocase
    mysql_ddl = build_schema_ddl("mysql")
    assert "Username VARCHAR(64) NOT NULL," in mysql_ddl
    assert "UNIQUE KEY uq_users_username_nocase (Username)" in mysql_ddl
    assert "INDEX idx_movie_cast_actor (ActorID, MovieID)" in mysql_ddl
    assert "INDEX idx_movie_directors_director (DirectorID, MovieID)" in mysql_ddl
    assert "INDEX idx_movie_genres_genre (GenreID, MovieID)" in mysql_ddl
    assert "INDEX idx_directors_name (FullName)" in mysql_ddl
    assert "INDEX idx_reviews_movie (MovieID, ReviewDate, ReviewID)" in mysql_ddl

    # Placeholder translation handles escaped quotes, literal ?, and % safely
    assert (
        _translate_placeholders("SELECT * FROM movies WHERE Title = ? AND Description != 'it''s 100% ok?'", "mysql")
        == "SELECT * FROM movies WHERE Title = %s AND Description != 'it''s 100%% ok?'"
    )

    # CursorAdapter.fetchall() closes the underlying cursor and preserves row semantics
    closed_flag = {"closed": False}

    class ClosingCur:
        description = [("MovieID",), ("Title",)]
        lastrowid = 0
        rowcount = 2

        def fetchall(self):
            return [(1, "1917"), (2, "Alien")]

        def close(self):
            closed_flag["closed"] = True

    rows = CursorAdapter(ClosingCur(), "mysql").fetchall()
    assert closed_flag["closed"] is True
    assert rows[0][0] == 1 and rows[0]["movieid"] == 1 and rows[1]["TITLE"] == "Alien"
    standalone = CaseInsensitiveRow(["MovieID", "Title"], (99, "Dune"))
    assert standalone[0] == 99 and standalone["movieid"] == 99
