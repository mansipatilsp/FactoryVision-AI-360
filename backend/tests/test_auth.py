"""Phase 7 tests for JWT authentication, scrypt password hashing, and RBAC."""

import uuid

from fastapi.testclient import TestClient
from sqlalchemy import delete

from app.core.security import create_access_token, hash_password
from app.database.session import SessionLocal
from app.main import app
from app.models.entities import User

client = TestClient(app)


def test_auth_register_login_me_and_rbac_flow() -> None:
    email = f"eng_{uuid.uuid4().hex[:8]}@factoryvision.test"
    admin_email = f"adm_{uuid.uuid4().hex[:8]}@factoryvision.test"

    try:
        # 1. Unauthenticated /me rejected
        assert client.get("/api/auth/me").status_code == 401

        # 2. Register normal user (must get default least-privilege role 'engineer')
        reg = client.post(
            "/api/auth/register",
            json={"email": email, "full_name": "Test Engineer", "password": "StrongPassword123"},
        )
        assert reg.status_code == 201
        token = reg.json()["access_token"]
        assert reg.json()["user"]["role"] == "engineer"

        # 3. Duplicate registration rejected with 409
        dup = client.post(
            "/api/auth/register",
            json={"email": email, "full_name": "Dup User", "password": "StrongPassword123"},
        )
        assert dup.status_code == 409

        # 4. Wrong password rejected with 401
        bad = client.post("/api/auth/login", json={"email": email, "password": "WrongPassword"})
        assert bad.status_code == 401

        # 5. Valid login succeeds
        login = client.post("/api/auth/login", json={"email": email, "password": "StrongPassword123"})
        assert login.status_code == 200
        assert login.json()["token_type"] == "bearer"

        # 6. /me works with bearer token
        me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
        assert me.status_code == 200
        assert me.json()["email"] == email

        # 7. Non-admin blocked from /api/auth/users (403 RBAC)
        forbidden = client.get("/api/auth/users", headers={"Authorization": f"Bearer {token}"})
        assert forbidden.status_code == 403

        # 8. Admin allowed on /api/auth/users (200 RBAC)
        db = SessionLocal()
        try:
            admin = User(
                email=admin_email,
                full_name="Test Admin",
                hashed_password=hash_password("AdminPassword123"),
                role="admin",
                is_active=True,
            )
            db.add(admin)
            db.commit()
            db.refresh(admin)
            admin_token, _ = create_access_token(admin)
        finally:
            db.close()

        ok_admin = client.get("/api/auth/users", headers={"Authorization": f"Bearer {admin_token}"})
        assert ok_admin.status_code == 200
        assert any(u["email"] == email for u in ok_admin.json())
    finally:
        db = SessionLocal()
        try:
            db.execute(delete(User).where(User.email.in_([email, admin_email])))
            db.commit()
        finally:
            db.close()
