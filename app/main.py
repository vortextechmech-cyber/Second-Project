from pathlib import Path
from typing import Annotated, Any

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import TypeAdapter, ValidationError

from .database import database_path, initialize_database
from .models import BookmarkCreate, ItemCreate, ItemUpdate, NoteCreate
from .repository import ItemRepository


def create_app(db_path: Path | None = None) -> FastAPI:
    path = db_path or database_path()
    initialize_database(path)
    repository = ItemRepository(path)
    app = FastAPI(title="Tiny CRUD App: Notes & Bookmarks", version="1.0.0")
    app.state.repository = repository

    @app.exception_handler(RequestValidationError)
    async def validation_error_handler(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        return JSONResponse(
            status_code=422,
            content={
                "error": {
                    "code": "validation_error",
                    "message": "Request validation failed.",
                    "details": jsonable_encoder(exc.errors()),
                }
            },
        )

    @app.exception_handler(HTTPException)
    async def http_error_handler(request: Request, exc: HTTPException) -> JSONResponse:
        code = "not_found" if exc.status_code == 404 else "request_error"
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "error": {
                    "code": code,
                    "message": str(exc.detail),
                    "details": [],
                }
            },
            headers=exc.headers,
        )

    @app.get("/api/items")
    def list_items(
        q: Annotated[str | None, Query(max_length=200)] = None,
        type: Annotated[str | None, Query(pattern="^(note|bookmark)$")] = None,
        tag: Annotated[str | None, Query(max_length=50)] = None,
    ) -> list[dict[str, Any]]:
        return repository.list(q, type, tag)

    @app.get("/api/items/{item_id}")
    def get_item(item_id: int) -> dict[str, Any]:
        item = repository.get(item_id)
        if item is None:
            raise HTTPException(status_code=404, detail="Item not found.")
        return item

    @app.post("/api/items", status_code=201)
    def create_item(item: ItemCreate) -> dict[str, Any]:
        return repository.create(item)

    @app.patch("/api/items/{item_id}")
    def update_item(item_id: int, patch: ItemUpdate) -> dict[str, Any]:
        current = repository.get(item_id)
        if current is None:
            raise HTTPException(status_code=404, detail="Item not found.")
        changes = patch.model_dump(exclude_unset=True, mode="json")
        if not changes:
            raise HTTPException(status_code=422, detail="At least one field is required.")

        input_fields = (
            {"type", "title", "body", "tags"}
            if current["type"] == "note"
            else {"type", "title", "url", "description", "tags"}
        )
        merged = {key: value for key, value in current.items() if key in input_fields}
        merged.update(changes)
        adapter = TypeAdapter(NoteCreate if current["type"] == "note" else BookmarkCreate)
        try:
            validated = adapter.validate_python(merged)
        except ValidationError as exc:
            raise RequestValidationError(exc.errors()) from exc

        if isinstance(validated, NoteCreate):
            changes = {
                "title": validated.title,
                "body": validated.body,
                "tags": validated.tags,
            }
        else:
            changes = {
                "title": validated.title,
                "url": str(validated.url),
                "description": validated.description,
                "tags": validated.tags,
            }
        updated = repository.update(item_id, changes)
        if updated is None:
            raise HTTPException(status_code=404, detail="Item not found.")
        return updated

    @app.delete("/api/items/{item_id}", status_code=204)
    def delete_item(item_id: int) -> None:
        if not repository.delete(item_id):
            raise HTTPException(status_code=404, detail="Item not found.")

    app.mount(
        "/",
        StaticFiles(directory=Path(__file__).resolve().parent.parent / "static", html=True),
        name="static",
    )
    return app


app = create_app()
