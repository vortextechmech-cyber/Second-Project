# Fieldnotes — Notes & Bookmarks

A compact, local-first CRUD app for saving notes and useful links. Built with FastAPI, SQLite, and plain HTML/CSS/JavaScript.

## Run locally

```powershell
cd tiny_crud_app
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m app.seed
uvicorn app.main:app --reload
```

Open [http://127.0.0.1:8000](http://127.0.0.1:8000). The API's interactive docs are at `/docs`. To use another database file, set `NOTES_DATABASE_PATH` before starting the app.

Run the API and database tests with `python -m pytest -q`.

## Demo notes

The seed command inserts four example items into an empty database and leaves existing data untouched. The interface demonstrates search, type/tag filters, keyboard quick-add (`Ctrl`/`⌘` + `Enter`), editing, and deletion confirmation. A screenshot can be captured from the running app at 1280px or desktop width; no external image asset is required.

## Architecture

- `app/models.py` validates input, trims titles/tags, and accepts only valid HTTP(S) bookmark URLs.
- `app/database.py` creates the SQLite schema and connection.
- `app/repository.py` owns parameterized CRUD/search queries; tags are stored as JSON and matched case-insensitively.
- `app/main.py` exposes the JSON API and serves the static frontend.
- `static/` is a dependency-free browser UI; `app/seed.py` makes a new install demoable.

SQLite keeps persistence simple and portable for a single-user local app. Compared with `localStorage`, it supports structured queries and data that survives browser storage clearing; unlike a hosted database, it requires no network service. The UI is served by the same app, and records stay in the local `notes.db` file.

## CV-ready highlights

- Built a full-stack notes and bookmarks manager with a typed FastAPI API and persistent SQLite storage.
- Implemented searchable, filterable CRUD workflows with parameterized SQL, tag matching, URL validation, and structured API errors.
- Added responsive, keyboard-accessible vanilla JavaScript UI, demo seeding, and automated API tests for validation and resource lifecycle edge cases.
