"""Every time in an API answer says it is UTC.

The database keeps naive UTC times. Sent without a zone, a browser reads
`2026-12-20T21:20:19` as its own local time, so "Last sent" was an hour off
in Central Europe.
"""

import inspect
import os
import typing
from datetime import UTC, datetime, timedelta, timezone
from pathlib import Path

from fastapi.testclient import TestClient
from sqlmodel import SQLModel

from app import models
from app.models import KindleDeliveryRead, UtcDatetime


def test_a_naive_utc_time_goes_out_with_its_zone() -> None:
    read = KindleDeliveryRead(
        book_id=1, sent_to="a@kindle.com", attempted_at=datetime(2026, 12, 20, 21, 20, 19)
    )

    assert read.model_dump(mode="json")["attempted_at"] == "2026-12-20T21:20:19+00:00"


def test_a_time_with_another_zone_goes_out_in_utc() -> None:
    paris = datetime(2026, 12, 20, 22, 20, 19, tzinfo=timezone(timedelta(hours=1)))

    read = KindleDeliveryRead(book_id=1, sent_to="a@kindle.com", attempted_at=paris)

    assert read.model_dump(mode="json")["attempted_at"] == "2026-12-20T21:20:19+00:00"


def _api_models() -> list[type[SQLModel]]:
    return [
        cls
        for _, cls in inspect.getmembers(models, inspect.isclass)
        if issubclass(cls, SQLModel) and cls.__module__ == models.__name__
    ]


def _is_plain_datetime(annotation: object) -> bool:
    if annotation is datetime:
        return True
    return any(_is_plain_datetime(arg) for arg in typing.get_args(annotation))


def test_every_time_in_an_api_model_says_its_zone() -> None:
    """A table keeps naive UTC; any other model is an answer, and must use `UtcDatetime`."""
    plain = [
        f"{cls.__name__}.{name}"
        for cls in _api_models()
        if not cls.model_config.get("table")
        for name, field in cls.model_fields.items()
        if _is_plain_datetime(field.annotation) and UtcDatetime not in _annotations(cls, name)
    ]

    assert plain == []


def _annotations(cls: type, name: str) -> list[object]:
    """The annotation of `name` as written on the class or a base, with its metadata."""
    for klass in cls.__mro__:
        if name in getattr(klass, "__annotations__", {}):
            hint = klass.__annotations__[name]
            return [hint, *typing.get_args(hint)]
    return []


def test_an_orphan_file_time_is_utc(admin_client: TestClient, library_dir: Path) -> None:
    library_dir.mkdir(parents=True, exist_ok=True)
    stray = library_dir / "stray.epub"
    stray.write_bytes(b"x")
    when = datetime(2026, 12, 20, 21, 20, 19, tzinfo=UTC)
    os.utime(stray, (when.timestamp(), when.timestamp()))

    body = admin_client.get("/maintenance").json()

    (orphan,) = body["orphan_files"]
    assert datetime.fromisoformat(orphan["modified_at"]) == when
