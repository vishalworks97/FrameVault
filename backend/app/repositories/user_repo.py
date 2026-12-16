from datetime import date
from typing import Optional

from app.core.exceptions import ConflictError
from app.db.database import INTEGRITY_ERRORS


class UserRepository:
    def __init__(self, conn):
        self.conn = conn

    def find_by_id(self, user_id: int) -> Optional[dict]:
        row = self.conn.execute(
            "SELECT UserID, Username, Password, JoinDate FROM users WHERE UserID = ?",
            (user_id,),
        ).fetchone()
        if not row:
            return None
        return {
            "userId": row["UserID"],
            "username": row["Username"],
            "password": row["Password"],
            "joinDate": row["JoinDate"],
        }

    def find_by_username(self, username: str) -> Optional[dict]:
        row = self.conn.execute(
            "SELECT UserID, Username, Password, JoinDate FROM users WHERE LOWER(Username) = LOWER(?)",
            (username.strip(),),
        ).fetchone()
        if not row:
            return None
        return {
            "userId": row["UserID"],
            "username": row["Username"],
            "password": row["Password"],
            "joinDate": row["JoinDate"],
        }

    def create_user(self, username: str, password_hash: str) -> dict:
        today_str = date.today().isoformat()
        try:
            user_id = self.conn.insert_returning_id(
                "INSERT INTO users (Username, Password, JoinDate) VALUES (?, ?, ?)",
                (username.strip(), password_hash, today_str),
                "UserID",
            )
        except INTEGRITY_ERRORS as exc:
            raise ConflictError("Username already exists") from exc
        return {
            "userId": user_id,
            "username": username.strip(),
            "joinDate": today_str,
        }
