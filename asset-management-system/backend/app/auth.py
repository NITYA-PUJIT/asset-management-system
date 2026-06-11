from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

from fastapi import Header, HTTPException, status

from .config import settings
from .db import transaction
from .rbac import get_role_policy
from .security import digest_token, generate_session_token, verify_password


def build_user_payload(row: dict[str, Any]) -> dict[str, Any]:
    policy = get_role_policy(row["role_code"])
    return {
        "id": row["id"],
        "username": row["username"],
        "full_name": row["full_name"],
        "email": row["email"],
        "role_code": row["role_code"],
        "role_name": policy["label"],
        "office_id": row["office_id"],
        "office_name": row["office_name"],
        "screens": policy["screens"],
        "actions": policy["actions"],
    }


def login_user(username: str, password: str, role_code: str) -> dict[str, Any]:
    with transaction() as (_, cursor):
        cursor.execute(
            """
            SELECT
                u.id,
                u.username,
                u.password_hash,
                u.full_name,
                u.email,
                u.office_id,
                u.status,
                r.role_code,
                o.office_name
            FROM ams_users u
            JOIN ams_roles r ON r.id = u.role_id
            LEFT JOIN offices o ON o.id = u.office_id
            WHERE u.username = %s
            LIMIT 1
            """,
            (username,),
        )
        user_row = cursor.fetchone()

        if not user_row or user_row["status"] != "ACTIVE":
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials.")

        if user_row["role_code"] != role_code:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Selected role does not match this user.")

        if not verify_password(password, user_row["password_hash"]):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials.")

        token = generate_session_token()
        expires_at = datetime.utcnow() + timedelta(hours=settings.session_ttl_hours)

        cursor.execute(
            "DELETE FROM ams_sessions WHERE user_id = %s",
            (user_row["id"],),
        )
        cursor.execute(
            """
            INSERT INTO ams_sessions (user_id, token_hash, expires_at)
            VALUES (%s, %s, %s)
            """,
            (user_row["id"], digest_token(token), expires_at),
        )

        return {"token": token, "user": build_user_payload(user_row)}


def get_current_user(authorization: str | None = Header(default=None)) -> dict[str, Any]:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing authorization token.")

    token = authorization.split(" ", 1)[1].strip()
    if not token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing authorization token.")

    with transaction() as (_, cursor):
        cursor.execute(
            """
            SELECT
                u.id,
                u.username,
                u.full_name,
                u.email,
                u.office_id,
                u.status,
                r.role_code,
                o.office_name,
                s.expires_at
            FROM ams_sessions s
            JOIN ams_users u ON u.id = s.user_id
            JOIN ams_roles r ON r.id = u.role_id
            LEFT JOIN offices o ON o.id = u.office_id
            WHERE s.token_hash = %s
            LIMIT 1
            """,
            (digest_token(token),),
        )
        row = cursor.fetchone()

        if not row or row["status"] != "ACTIVE":
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Session expired.")

        if row["expires_at"] <= datetime.utcnow():
            cursor.execute("DELETE FROM ams_sessions WHERE token_hash = %s", (digest_token(token),))
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Session expired.")

        return build_user_payload(row)


def require_roles(user: dict[str, Any], allowed_roles: set[str]) -> dict[str, Any]:
    if user["role_code"] not in allowed_roles:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You do not have permission for this action.")
    return user


def logout_user(authorization: str | None = Header(default=None)) -> dict[str, bool]:
    if authorization and authorization.startswith("Bearer "):
        token = authorization.split(" ", 1)[1].strip()
        with transaction() as (_, cursor):
            cursor.execute("DELETE FROM ams_sessions WHERE token_hash = %s", (digest_token(token),))
    return {"ok": True}
