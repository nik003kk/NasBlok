from io import BytesIO

import pytest
from fastapi.testclient import TestClient
from PIL import Image
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app
from app.models import Building, BuildingMember, Contractor, Issue, IssueHistory, IssuePhoto, Unit, User
from app.security import create_access_token


@pytest.fixture
def client_db():
    engine = create_engine("sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)
    with Session(engine) as db:
        db.add_all(User(id=i, email=f"user{i}@nasblok.si", password_hash="unused", full_name=f"Test {i}") for i in range(1, 8))
        db.add_all(Building(id=i, name=f"Stavba {i}", address="Test") for i in (1, 2))
        db.add_all(Unit(id=i, building_id=1, label=f"A{i}") for i in (1, 2))
        db.add_all([
            BuildingMember(user_id=1, building_id=1, unit_id=1, role="OWNER"),
            BuildingMember(user_id=2, building_id=1, unit_id=2, role="TENANT"),
            BuildingMember(user_id=3, building_id=1, role="MANAGER"),
            BuildingMember(user_id=4, building_id=2, role="MANAGER"),
            BuildingMember(user_id=5, building_id=1, role="CONTRACTOR"),
            BuildingMember(user_id=6, building_id=1, role="CONTRACTOR"),
            BuildingMember(user_id=7, building_id=2, role="CONTRACTOR"),
        ])
        db.add_all(Contractor(id=i, user_id=i, company_name=f"Servis {i}") for i in (5, 6, 7))
        db.commit()

    def test_db():
        with Session(engine) as db:
            yield db

    app.dependency_overrides[get_db] = test_db
    try:
        with TestClient(app) as client:
            yield client, engine
    finally:
        app.dependency_overrides.pop(get_db)
        engine.dispose()


ENDPOINT = "/api/buildings/1/issues"
DATA = {"title": "Okvara dvigala", "category": "ELEVATOR", "urgency": "URGENT", "location": "common"}


def auth(user_id):
    return {"Authorization": f"Bearer {create_access_token(user_id)}"}


def image_bytes(format):
    stream = BytesIO()
    Image.new("RGB", (4, 4), "red").save(stream, format=format)
    return stream.getvalue()


def test_common_issue_list_visibility(client_db):
    client, _ = client_db
    response = client.post(ENDPOINT, headers=auth(2), data=DATA)
    assert response.status_code == 201, response.text
    issue = response.json()
    assert issue["status"] == "REPORTED"
    assert issue["created_at"]
    assert issue["unit_id"] is None
    assert issue["has_photo"] is False
    for user in (2, 3):
        assert client.get(ENDPOINT, headers=auth(user)).json() == [issue]
    assert client.get(ENDPOINT, headers=auth(1)).json() == []
    assert client.get(ENDPOINT, headers=auth(4)).status_code == 403
    assert client.get("/api/buildings/2/issues", headers=auth(4)).json() == []
    assert client.get(ENDPOINT, headers=auth(5)).json() == []
    assert client.get(ENDPOINT).status_code == 401


@pytest.mark.parametrize(("format", "content_type"), [("PNG", "image/png"), ("JPEG", "image/jpeg")])
def test_apartment_attachment_is_private(client_db, format, content_type):
    client, _ = client_db
    image = image_bytes(format)
    response = client.post(
        ENDPOINT, headers=auth(1), data={**DATA, "location": "unit", "unit_id": "1"},
        files={"photo": ("image", image, "application/octet-stream")},
    )
    assert response.status_code == 201, response.text
    issue = response.json()
    assert issue["unit_label"] == "A1"
    assert issue["has_photo"] is True
    assert client.get(ENDPOINT, headers=auth(3)).json() == [issue]
    path = f"{ENDPOINT}/{issue['id']}/photo"
    for user in (1, 3):
        photo = client.get(path, headers=auth(user))
        assert photo.content == image
        assert photo.headers["content-type"] == content_type
    assert client.get(path, headers=auth(2)).status_code == 404
    assert client.get(path, headers=auth(4)).status_code == 403
    assert client.get(path.replace("/buildings/1/", "/buildings/2/"), headers=auth(4)).status_code == 404


@pytest.mark.parametrize(
    ("user", "fields", "photo", "status"),
    [
        (1, {"location": "unit", "unit_id": "2"}, None, 403),
        (1, {"location": "unit"}, None, 403),
        (1, {"title": "   "}, None, 422),
        (1, {"category": "INVALID"}, None, 422),
        (1, {"urgency": ""}, None, 422),
        (3, {}, None, 403),
        (4, {}, None, 403),
        (5, {}, None, 403),
        (1, {}, b"not an image", 422),
        (1, {}, b"x" * 5_000_000, 413),
    ],
)
def test_invalid_reports_leave_no_writes(client_db, user, fields, photo, status):
    client, engine = client_db
    response = client.post(
        ENDPOINT, headers=auth(user), data={**DATA, **fields},
        files={"photo": ("image.png", photo, "image/png")} if photo is not None else None,
    )
    assert response.status_code == status, response.text
    with Session(engine) as db:
        assert db.scalar(select(func.count()).select_from(Issue)) == 0
        assert db.scalar(select(func.count()).select_from(IssuePhoto)) == 0
        assert db.scalar(select(func.count()).select_from(IssueHistory)) == 0


def test_workflow_round_trip_and_history(client_db):
    client, _ = client_db
    created = client.post(
        ENDPOINT, headers=auth(1), data=DATA, files={"photo": ("image.png", image_bytes("PNG"))},
    ).json()
    path = f"{ENDPOINT}/{created['id']}"

    def transition(user, action, status=204, **fields):
        response = client.post(f"{path}/transitions", headers=auth(user), json={"action": action, **fields})
        assert response.status_code == status, response.text

    assert client.get(f"{ENDPOINT}/contractors", headers=auth(1)).status_code == 403
    choices = client.get(f"{ENDPOINT}/contractors", headers=auth(3)).json()
    assert [contractor["id"] for contractor in choices] == [5, 6]
    assert client.get(path, headers=auth(5)).status_code == 404
    transition(1, "assign", 403, contractor_id=5)
    transition(3, "assign", 422, contractor_id=7)
    transition(3, "assign", contractor_id=5)
    transition(3, "assign", 409, contractor_id=6)
    assert client.get(ENDPOINT, headers=auth(5)).json()[0]["id"] == created["id"]
    assert client.get(ENDPOINT, headers=auth(6)).json() == []
    assert client.get(path, headers=auth(6)).status_code == 404
    assert client.get(f"{path}/photo", headers=auth(6)).status_code == 404
    assert client.get(f"{path}/photo", headers=auth(5)).status_code == 200
    assert client.get(path, headers=auth(5)).json()["actions"] == ["start"]

    transition(3, "start", 403)
    transition(6, "start", 404)
    transition(5, "resolve", 409, note="Prezgodaj")
    transition(5, "start")
    transition(5, "resolve", 422, note=" ")
    transition(5, "resolve", note="Zamenjal tesnilo.")
    transition(3, "confirm", 403)
    transition(2, "return", 404, note="Še pušča.")
    transition(1, "return", 422, note=" ")
    transition(1, "return", note="Še pušča.")
    transition(5, "start")
    transition(5, "resolve", note="Zamenjal ventil.")
    transition(1, "confirm")
    transition(1, "return", 409, note="Prepozno.")
    detail = client.get(path, headers=auth(1)).json()
    assert detail["status"] == "CONFIRMED"
    assert detail["actions"] == []
    assert [entry["to_status"] for entry in detail["history"]] == [
        "REPORTED", "ASSIGNED", "IN_PROGRESS", "RESOLVED",
        "REJECTED", "IN_PROGRESS", "RESOLVED", "CONFIRMED",
    ]
    assert [entry["actor_name"] for entry in detail["history"]] == [
        "Test 1", "Test 3", "Test 5", "Test 5", "Test 1", "Test 5", "Test 5", "Test 1",
    ]
    assert [entry["note"] for entry in detail["history"] if entry["note"]] == [
        "Zamenjal tesnilo.", "Še pušča.", "Zamenjal ventil.",
    ]
    assert all(entry["created_at"] for entry in detail["history"])
    assert client.patch(f"{path}/history").status_code == 404


def test_legacy_issue_gets_initial_history_event(client_db):
    client, engine = client_db
    with Session(engine) as db:
        db.add(Issue(
            id=42, building_id=1, reported_by=1, title="Stara prijava",
            category="OTHER", urgency="NORMAL", status="REPORTED",
        ))
        db.commit()
    path = f"{ENDPOINT}/42"
    response = client.get(path, headers=auth(1))
    assert response.status_code == 200, response.text
    assert response.json()["history"] == [{
        "from_status": None, "to_status": "REPORTED", "actor_name": "Test 1",
        "created_at": response.json()["created_at"], "note": None,
    }]
    assert client.post(f"{path}/transitions", headers=auth(3), json={
        "action": "assign", "contractor_id": 5,
    }).status_code == 204
    assert [item["to_status"] for item in client.get(path, headers=auth(3)).json()["history"]] == [
        "REPORTED", "ASSIGNED",
    ]
