from typing import Annotated, Literal
from urllib.parse import urlsplit, urlunsplit

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, field_validator


class ItemFields(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str = Field(min_length=1, max_length=200)
    tags: list[str] = Field(default_factory=list)

    @field_validator("title")
    @classmethod
    def clean_title(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Title cannot be empty.")
        return value

    @field_validator("tags")
    @classmethod
    def clean_tags(cls, values: list[str]) -> list[str]:
        cleaned: list[str] = []
        seen: set[str] = set()
        for value in values:
            tag = value.strip()
            if not tag:
                continue
            key = tag.casefold()
            if key not in seen:
                cleaned.append(tag)
                seen.add(key)
        return cleaned


class NoteCreate(ItemFields):
    type: Literal["note"]
    body: str = ""


class BookmarkCreate(ItemFields):
    type: Literal["bookmark"]
    url: HttpUrl
    description: str = ""

    @field_validator("url", mode="before")
    @classmethod
    def validate_http_url(cls, value: object) -> object:
        if isinstance(value, str):
            candidate = value.strip()
            try:
                parsed = urlsplit(candidate)
                if (
                    parsed.scheme.lower() not in {"http", "https"}
                    or not parsed.hostname
                    or any(character.isspace() for character in candidate)
                ):
                    raise ValueError
                parsed.port
            except ValueError as exc:
                raise ValueError("URL must be a valid http or https address.") from exc
            return urlunsplit(
                (parsed.scheme.lower(), parsed.netloc, parsed.path, parsed.query, parsed.fragment)
            )
        return value


ItemCreate = Annotated[NoteCreate | BookmarkCreate, Field(discriminator="type")]


class ItemUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str | None = Field(default=None, min_length=1, max_length=200)
    body: str | None = None
    url: HttpUrl | None = None
    description: str | None = None
    tags: list[str] | None = None

    @field_validator("title")
    @classmethod
    def clean_title(cls, value: str | None) -> str | None:
        if value is None:
            raise ValueError("Title cannot be null.")
        value = value.strip()
        if not value:
            raise ValueError("Title cannot be empty.")
        return value

    @field_validator("url", mode="before")
    @classmethod
    def validate_http_url(cls, value: object) -> object:
        if value is None:
            raise ValueError("URL cannot be null.")
        return BookmarkCreate.validate_http_url(value)

    @field_validator("tags")
    @classmethod
    def clean_tags(cls, values: list[str] | None) -> list[str] | None:
        if values is None:
            raise ValueError("Tags cannot be null.")
        return ItemFields.clean_tags(values)
