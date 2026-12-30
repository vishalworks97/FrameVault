"""Start a localhost-only FrameVault demo with admin/admin credentials."""
import os
import secrets
from pathlib import Path


def main():
    if os.getenv("VERCEL") or os.getenv("VERCEL_ENV"):
        raise SystemExit("This launcher is for local development only.")

    # Isolate the demo from production databases and existing local data.
    for key in (
        "MYSQL_URL", "MYSQL_PUBLIC_URL", "DATABASE_URL",
        "MYSQL_HOST", "MYSQL_USER", "MYSQL_PASSWORD", "MYSQL_DATABASE",
        "MYSQLDATABASE", "MYSQL_SSL_MODE", "MYSQL_SSL",
    ):
        os.environ.pop(key, None)

    os.environ["FRAMEVAULT_DB_PATH"] = str(
        Path(__file__).resolve().parent / "framevault-admin-demo.db"
    )
    os.environ["FRAMEVAULT_SECRET"] = secrets.token_hex(32)

    # Import after setting environment variables: config is loaded at import.
    import uvicorn
    from app.core.security import hash_password, verify_password
    from app.db.database import get_db
    from app.repositories.user_repo import UserRepository

    with get_db() as conn:
        if conn.dialect != "sqlite":
            raise SystemExit("Refusing to create demo credentials outside SQLite.")
        users = UserRepository(conn)
        user = users.find_by_username("admin")
        if user is None:
            user = users.create_user("admin", hash_password("admin"))
        elif not verify_password("admin", user["password"]):
            raise SystemExit(
                "An admin account already exists with a different password. "
                "No password was changed. Rename the demo database to start fresh."
            )
        admin_id = user["userId"]

    os.environ["FRAMEVAULT_ADMIN_IDS"] = str(admin_id)
    print("FrameVault local demo")
    print("Username: admin")
    print("Password: admin")
    print("API: http://localhost:8000/docs")
    print("Demo database: framevault-admin-demo.db")
    uvicorn.run("app.main:app", host="127.0.0.1", port=8000)


if __name__ == "__main__":
    main()
