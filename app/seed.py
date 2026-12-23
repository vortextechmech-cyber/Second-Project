from .database import database_path, initialize_database
from .models import BookmarkCreate, NoteCreate
from .repository import ItemRepository


def seed() -> int:
    path = database_path()
    initialize_database(path)
    repository = ItemRepository(path)
    if repository.list():
        return 0

    examples = [
        NoteCreate(
            type="note",
            title="Make room for good ideas",
            body="A small collection beats a perfect system. Capture the thought, keep moving.",
            tags=["reflection", "personal"],
        ),
        NoteCreate(
            type="note",
            title="Weekend reading list",
            body="The Design of Everyday Things\nWorking in Public",
            tags=["reading", "weekend"],
        ),
        BookmarkCreate(
            type="bookmark",
            title="SQLite documentation",
            url="https://sqlite.org/docs.html",
            description="A lightweight, reliable database that keeps this app delightfully simple.",
            tags=["development", "reference"],
        ),
        BookmarkCreate(
            type="bookmark",
            title="A guide to good typography",
            url="https://typographica.org/",
            description="Notes on the craft of readable, thoughtful type.",
            tags=["design", "reading"],
        ),
    ]
    for example in examples:
        repository.create(example)
    return len(examples)


if __name__ == "__main__":
    count = seed()
    print(f"Seeded {count} demo items." if count else "Database already contains items; no changes made.")
