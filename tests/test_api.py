from pathlib import Path

from fastapi.testclient import TestClient

from app.main import create_app


def client_for(tmp_path: Path) -> TestClient:
    return TestClient(create_app(tmp_path / "test.db"))


def test_create_list_filter_and_search(tmp_path: Path) -> None:
    client = client_for(tmp_path)
    note = client.post(
        "/api/items",
        json={"type": "note", "title": "Weekend plan", "body": "Visit the museum", "tags": ["Personal"]},
    )
    bookmark = client.post(
        "/api/items",
        json={
            "type": "bookmark",
            "title": "FastAPI",
            "url": "https://fastapi.tiangolo.com",
            "description": "API docs",
            "tags": ["development"],
        },
    )
    assert note.status_code == 201
    assert bookmark.status_code == 201

    assert len(client.get("/api/items", params={"q": "museum"}).json()) == 1
    assert client.get("/api/items", params={"type": "bookmark"}).json()[0]["id"] == bookmark.json()["id"]
    assert client.get("/api/items", params={"tag": "PERSONAL"}).json()[0]["id"] == note.json()["id"]


def test_rejects_empty_title_and_invalid_bookmark_urls(tmp_path: Path) -> None:
    client = client_for(tmp_path)
    empty_title = client.post("/api/items", json={"type": "note", "title": "   "})
    bad_url = client.post(
        "/api/items",
        json={"type": "bookmark", "title": "Bad", "url": "javascript:alert(1)"},
    )
    assert empty_title.status_code == 422
    assert empty_title.json()["error"]["code"] == "validation_error"
    assert bad_url.status_code == 422


def test_update_preserves_type_and_updates_timestamp(tmp_path: Path) -> None:
    client = client_for(tmp_path)
    created = client.post(
        "/api/items",
        json={"type": "note", "title": "Draft", "body": "Old", "tags": ["todo"]},
    ).json()
    updated = client.patch(
        f"/api/items/{created['id']}", json={"title": "Final", "body": "New"}
    )
    assert updated.status_code == 200
    assert updated.json()["title"] == "Final"
    assert updated.json()["body"] == "New"
    assert updated.json()["type"] == "note"
    assert updated.json()["updated_at"] > created["updated_at"]
    assert client.patch(f"/api/items/{created['id']}", json={"url": "https://example.com"}).status_code == 422


def test_missing_ids_and_delete(tmp_path: Path) -> None:
    client = client_for(tmp_path)
    assert client.get("/api/items/999").status_code == 404
    assert client.patch("/api/items/999", json={"title": "Missing"}).status_code == 404
    assert client.delete("/api/items/999").status_code == 404

    created = client.post("/api/items", json={"type": "note", "title": "Remove"}).json()
    assert client.delete(f"/api/items/{created['id']}").status_code == 204
    assert client.get(f"/api/items/{created['id']}").status_code == 404
