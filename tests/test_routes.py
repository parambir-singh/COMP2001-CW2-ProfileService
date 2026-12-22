"""Route-level tests. The SQL Server layer and the Authenticator are replaced with fakes,
so these run without the VPN or the database."""
import contextlib
import pytest
from app import auth, create_app, db

MEMBER = {"MemberID": 1, "Username": "Grace Hopper", "Email": "grace@plymouth.ac.uk", "AccountRole": "Member"}
ADMIN_ID = 3

def _profile(mid):
    return [{"MemberID": mid, "Username": "Grace Hopper", "Email": "grace@plymouth.ac.uk", "City": "Plymouth",
             "Country": "UK", "AccountRole": "Member", "ActivityTypeID": None, "ActivityName": None}]

def fake_run_proc(cur, name, **p):
    if name == "usp_Member_GetByEmail":
        return [MEMBER] if p["Email"] == MEMBER["Email"] else []
    if name == "usp_MemberProfile_Read":
        return _profile(p.get("MemberID", 1))
    if name == "usp_Member_Update":
        return [{"RowsAffected": 1}]
    if name == "usp_Member_Create":
        return [{"NewMemberID": 4}]
    if name == "usp_Location_GetOrCreate":
        return [{"LocationID": 1}]
    if name == "usp_ActivityType_Read":
        return [{"ActivityTypeID": 1, "ActivityName": "Hiking"}]
    return []

@pytest.fixture
def env(monkeypatch):
    monkeypatch.setattr(db, "run_proc", fake_run_proc)

    @contextlib.contextmanager
    def fake_tx():
        yield None

    monkeypatch.setattr(db, "transaction", fake_tx)
    monkeypatch.setattr(auth, "verify_credentials", lambda email, password: password != "wrong")
    app = create_app({"TESTING": True, "SECRET_KEY": "x" * 40, "RATELIMIT_ENABLED": False})
    with app.app_context():
        admin = {"Authorization": "Bearer " + auth.issue_token(ADMIN_ID, "Admin")[0]}
        member = {"Authorization": "Bearer " + auth.issue_token(1, "Member")[0]}
    return app.test_client(), member, admin

def test_health_and_docs(env):
    client, _, _ = env
    assert client.get("/health").status_code == 200
    assert client.get("/api/v1/swagger.json").status_code == 200

def test_protected_routes_need_a_token(env):
    client, _, _ = env
    assert client.get("/api/v1/members").status_code == 401

def test_member_cannot_list_all_profiles(env):
    client, member, _ = env
    assert client.get("/api/v1/members", headers=member).status_code == 403

def test_member_reads_own_profile_only(env):
    client, member, _ = env
    assert client.get("/api/v1/members/1", headers=member).status_code == 200
    assert client.get("/api/v1/members/2", headers=member).status_code == 403

def test_admin_lists_all_profiles(env):
    client, _, admin = env
    assert client.get("/api/v1/members", headers=admin).status_code == 200

def test_member_cannot_change_email_or_role(env):
    client, member, _ = env
    body = {"username": "Grace Hopper", "email": "other@plymouth.ac.uk"}
    assert client.put("/api/v1/members/1", headers=member, json=body).status_code == 403
    assert client.put("/api/v1/members/1", headers=member, json={"accountRole": "Admin"}).status_code == 403

def test_member_partial_update_by_username_only(env):
    client, member, _ = env
    assert client.put("/api/v1/members/1", headers=member, json={"username": "Grace B Hopper"}).status_code == 200

def test_bad_json_is_rejected(env):
    client, _, _ = env
    resp = client.post("/api/v1/auth/login", data="not json", content_type="text/plain")
    assert resp.status_code == 400

def test_login_wrong_password_is_401(env):
    client, _, _ = env
    resp = client.post("/api/v1/auth/login", json={"email": "grace@plymouth.ac.uk", "password": "wrong"})
    assert resp.status_code == 401

def test_registration_username_only_creates_member(env):
    client, _, _ = env
    resp = client.post("/api/v1/auth/register", json={
        "email": "new.student@plymouth.ac.uk", "password": "pw", "username": "New Student"})
    assert resp.status_code == 201
    assert resp.get_json()["accountRole"] == "Member"

def test_registration_wrong_password_is_401(env):
    client, _, _ = env
    resp = client.post("/api/v1/auth/register", json={
        "email": "new.student@plymouth.ac.uk", "password": "wrong", "username": "New Student"})
    assert resp.status_code == 401

def test_registration_existing_profile_is_409(env):
    client, _, _ = env
    resp = client.post("/api/v1/auth/register", json={
        "email": "grace@plymouth.ac.uk", "password": "pw", "username": "Another Name"})
    assert resp.status_code == 409

def test_city_country_conflict_is_409(env, monkeypatch):
    client, _, admin = env
    def conflict(cur, name, **p):
        if name == "usp_Location_GetOrCreate":
            raise db.ConflictError()
        return fake_run_proc(cur, name, **p)
    monkeypatch.setattr(db, "run_proc", conflict)
    resp = client.post("/api/v1/members", headers=admin, json={
        "username": "New Person", "email": "new@plymouth.ac.uk", "city": "Plymouth", "country": "US"})
    assert resp.status_code == 409
