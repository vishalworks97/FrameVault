import re
from typing import Any

from app.core.exceptions import ConflictError, UnauthorizedError, ValidationError
from app.core.security import create_access_token, hash_password, verify_password
from app.repositories.user_repo import UserRepository

USERNAME_PATTERN = re.compile(r"^[a-zA-Z0-9_.-]{3,32}$")


class AuthService:
    def __init__(self, conn: Any):
        self.user_repo = UserRepository(conn)

    def signup(self, username: str, password: str) -> dict:
        clean_name = (username or "").strip()
        if not clean_name:
            raise ValidationError("Username cannot be empty")
        if not USERNAME_PATTERN.match(clean_name):
            raise ValidationError(
                "Username must be 3-32 characters and contain only letters, digits, '_', '.', or '-'"
            )
        if not password or not password.strip() or len(password) < 6:
            raise ValidationError("Password must be at least 6 non-whitespace characters")

        if self.user_repo.find_by_username(clean_name):
            raise ConflictError("Username already exists")

        created = self.user_repo.create_user(clean_name, hash_password(password))
        token = create_access_token(created["userId"], created["username"])
        return {**created, "token": token}

    def login(self, username: str, password: str) -> dict:
        clean_name = (username or "").strip()
        if not clean_name:
            raise ValidationError("Username cannot be empty")
        if not password:
            raise ValidationError("Password cannot be empty")

        user = self.user_repo.find_by_username(clean_name)
        if not user or not verify_password(password, user["password"]):
            raise UnauthorizedError("Invalid username or password")

        token = create_access_token(user["userId"], user["username"])
        return {
            "userId": user["userId"],
            "username": user["username"],
            "joinDate": user["joinDate"],
            "token": token,
        }
