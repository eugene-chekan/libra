from fastapi import APIRouter, Depends, HTTPException, Response, UploadFile
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel
from sqlmodel import Session

from app import covers, events, instance_settings, library
from app.auth import current_user, require_admin
from app.config import Settings, get_settings
from app.covers_from_url import FetchFailedError, TooLargeError, UnsafeUrlError
from app.db import get_session
from app.epub import InvalidEpubError
from app.logging_config import get_logger
from app.mailer import SendFailedError, get_mailer
from app.models import (
    SORT_TITLE,
    Book,
    BookCreate,
    BookList,
    BookRead,
    BookSort,
    BookUpdate,
    KindleDeliveryRead,
    User,
    UserBookStateWrite,
)
from app.storage import UploadTooLargeError

router = APIRouter(prefix="/books", tags=["books"])

log = get_logger(__name__)

# The catalog is shared: any member of the household may read it and add to
# it, because uploading is additive and reversible. Editing shared metadata
# and deleting are admin-only — a delete removes the file for everyone.


@router.post("", response_model=BookRead, status_code=201)
def create_book(
    book: BookCreate,
    session: Session = Depends(get_session),
    user: User = Depends(current_user),
) -> BookRead:
    """Add a book from caller-supplied metadata, for CLI and import paths."""
    db_book = Book.model_validate(book)
    session.add(db_book)
    session.commit()
    session.refresh(db_book)
    events.record(session, "book_uploaded", user, db_book.title)
    return library.get_book(session, db_book.id, user)


@router.post("/upload", response_model=BookRead, status_code=201)
def upload_book(
    file: UploadFile,
    session: Session = Depends(get_session),
    settings: Settings = Depends(get_settings),
    user: User = Depends(current_user),
) -> BookRead | JSONResponse:
    """Create a book from an uploaded EPUB, deriving metadata from the file."""
    try:
        book = library.add_book_from_file(
            session, file.file, file.filename or "upload.epub", settings, user.id
        )
    except library.UnsupportedFormatError as exc:
        raise HTTPException(status_code=415, detail=str(exc)) from exc
    except UploadTooLargeError as exc:
        raise HTTPException(status_code=413, detail=str(exc)) from exc
    except InvalidEpubError as exc:
        raise HTTPException(status_code=422, detail=f"Invalid EPUB: {exc}") from exc
    except library.DuplicateBookError as exc:
        # `book_id` beside `detail`, so the client can link to the copy the library already has.
        return JSONResponse({"detail": str(exc), "book_id": exc.book_id}, status_code=409)
    log.info(
        "%s added the book %s",
        user.username,
        book.id,
        extra={"event": "book_uploaded", "book_id": book.id, "by_user_id": user.id},
    )
    events.record(session, "book_uploaded", user, book.title)
    return library.get_book(session, book.id, user)


@router.get("", response_model=BookList)
def list_books(
    q: str | None = None,
    tags: str | None = None,
    shelf_id: int | None = None,
    sort: BookSort = SORT_TITLE,
    session: Session = Depends(get_session),
    user: User = Depends(current_user),
) -> BookList:
    """The shared catalog, filtered, each book carrying the caller's own state."""
    try:
        tag_ids = _parse_ids(tags)
    except ValueError as exc:
        raise HTTPException(
            status_code=422, detail="tags must be a comma-separated id list"
        ) from exc

    try:
        items, total = library.search_books(
            session, user, query=q, tag_ids=tag_ids, shelf_id=shelf_id, sort=sort
        )
    except library.TagNotVisibleError as exc:
        raise HTTPException(status_code=404, detail="Tag not found") from exc
    except library.ShelfNotVisibleError as exc:
        raise HTTPException(status_code=404, detail="Shelf not found") from exc

    return BookList(items=items, total=total)


def _parse_ids(raw: str | None) -> list[int]:
    if not raw or not raw.strip():
        return []
    return [int(part) for part in raw.split(",") if part.strip()]


@router.get("/{book_id}", response_model=BookRead)
def get_book(
    book_id: int,
    session: Session = Depends(get_session),
    user: User = Depends(current_user),
) -> BookRead:
    view = library.get_book(session, book_id, user)
    if view is None:
        raise HTTPException(status_code=404, detail="Book not found")
    return view


@router.get("/{book_id}/cover")
def get_cover(
    book_id: int,
    session: Session = Depends(get_session),
    settings: Settings = Depends(get_settings),
    _: User = Depends(current_user),
) -> Response:
    """The book's cover image: the custom one if the book has one, else the EPUB's."""
    book = session.get(Book, book_id)
    if book is None:
        raise HTTPException(status_code=404, detail="Book not found")

    try:
        data, media_type, etag = library.cover_for(session, book, settings)
    except library.NoCoverError as exc:
        raise HTTPException(status_code=404, detail="This book has no cover") from exc

    return Response(
        content=data,
        media_type=media_type,
        headers={
            "X-Content-Type-Options": "nosniff",
            # `no-cache` still lets the browser store the cover; it forbids
            # reusing it without first revalidating against the ETag. The client
            # puts `cover_version` in the address, but this route ignores it, so
            # one address can still come to name a replaced picture.
            "Cache-Control": "private, no-cache",
            "ETag": etag,
        },
    )


class CoverUrl(BaseModel):
    """Where to fetch a cover from."""

    url: str


@router.put("/{book_id}/cover")
def set_cover(
    book_id: int,
    file: UploadFile,
    session: Session = Depends(get_session),
    settings: Settings = Depends(get_settings),
    user: User = Depends(require_admin),
) -> BookRead:
    """Replace a book's cover with an uploaded picture."""
    try:
        book = library.set_cover(session, book_id, file.file, user, settings)
    except library.BookNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Book not found") from exc
    except covers.NotAnImageError as exc:
        raise HTTPException(status_code=415, detail=str(exc)) from exc
    except UploadTooLargeError as exc:
        raise HTTPException(status_code=413, detail=str(exc)) from exc
    events.record(session, "book_updated", user, book.title)
    return book


@router.post("/{book_id}/cover/from-url")
def set_cover_from_url(
    book_id: int,
    body: CoverUrl,
    session: Session = Depends(get_session),
    settings: Settings = Depends(get_settings),
    user: User = Depends(require_admin),
) -> BookRead:
    """Replace a book's cover with a picture fetched from a link."""
    try:
        book = library.set_cover_from_url(session, book_id, body.url, user, settings)
    except library.BookNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Book not found") from exc
    # The fetched bytes still go through covers.store, so the same two failures
    # the upload route maps are possible here. Mapped identically.
    except covers.NotAnImageError as exc:
        raise HTTPException(status_code=415, detail=str(exc)) from exc
    except UploadTooLargeError as exc:
        raise HTTPException(status_code=413, detail=str(exc)) from exc
    # Before FetchFailedError, which it inherits from: caught the other way
    # round this answers 422 where 413 is meant.
    except TooLargeError as exc:
        raise HTTPException(status_code=413, detail=str(exc)) from exc
    except (UnsafeUrlError, FetchFailedError) as exc:
        # The module's own sentence, which names what was wrong with the
        # address. A generic message here leaves the admin guessing.
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    events.record(session, "book_updated", user, book.title)
    return book


@router.delete("/{book_id}/cover")
def clear_cover(
    book_id: int,
    session: Session = Depends(get_session),
    settings: Settings = Depends(get_settings),
    user: User = Depends(require_admin),
) -> BookRead:
    """Drop the custom cover, so the book's own one comes back."""
    try:
        book = library.clear_cover(session, book_id, user, settings)
    except library.BookNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Book not found") from exc
    events.record(session, "book_updated", user, book.title)
    return book


@router.get("/{book_id}/file")
def download_book(
    book_id: int,
    session: Session = Depends(get_session),
    settings: Settings = Depends(get_settings),
    _: User = Depends(current_user),
) -> FileResponse:
    """The stored EPUB itself, as an attachment."""
    book = session.get(Book, book_id)
    if book is None:
        raise HTTPException(status_code=404, detail="Book not found")

    try:
        path, filename = library.file_for(session, book, settings)
    except library.BookFileMissingError as exc:
        log.warning("book %s has no file at %s", book_id, book.file_path)
        raise HTTPException(status_code=404, detail="This book's file is missing") from exc
    except ValueError as exc:
        log.warning("book %s has a file_path outside the library", book_id)
        raise HTTPException(status_code=404, detail="This book's file is missing") from exc

    return FileResponse(
        path,
        media_type="application/epub+zip",
        filename=filename,
        headers={
            "X-Content-Type-Options": "nosniff",
            "Cache-Control": "private, max-age=86400",
        },
    )


@router.put("/{book_id}/state", response_model=BookRead)
def set_reading_state(
    book_id: int,
    state: UserBookStateWrite,
    session: Session = Depends(get_session),
    user: User = Depends(current_user),
) -> BookRead:
    """Set the caller's own rating and progress for a book."""
    book = session.get(Book, book_id)
    if book is None:
        raise HTTPException(status_code=404, detail="Book not found")

    fields = state.model_dump(exclude_unset=True)
    try:
        if "tag_ids" in fields:
            library.set_book_tags(session, book, user, state.tag_ids or [])

        return library.set_reading_state(
            session,
            book,
            user,
            rating=state.rating if "rating" in fields else None,
            progress=state.progress if "progress" in fields else None,
            position=state.position if "position" in fields else None,
            shelf_id=state.shelf_id,
            set_shelf="shelf_id" in fields,
        )
    except library.ShelfNotVisibleError as exc:
        raise HTTPException(status_code=404, detail="Shelf not found") from exc
    except library.ShelfNotOwnedError as exc:
        raise HTTPException(
            status_code=403, detail="You can only place books on your own shelves"
        ) from exc
    except library.TagNotVisibleError as exc:
        raise HTTPException(status_code=404, detail="Tag not found") from exc
    except library.TagNotEditableError as exc:
        raise HTTPException(
            status_code=403, detail="Only an admin can put a global tag on a book"
        ) from exc


@router.post("/{book_id}/send-to-kindle", status_code=202, response_model=KindleDeliveryRead)
def send_to_kindle(
    book_id: int,
    session: Session = Depends(get_session),
    settings: Settings = Depends(get_settings),
    user: User = Depends(current_user),
    send=Depends(get_mailer),
) -> KindleDeliveryRead:
    """Mail a book to the caller's own Kindle address."""
    account = instance_settings.load(session).mail_account(settings)
    if account is None:
        raise HTTPException(
            status_code=503, detail="Kindle delivery is not configured on this server"
        )

    book = session.get(Book, book_id)
    if book is None:
        raise HTTPException(status_code=404, detail="Book not found")

    try:
        attempted_at = library.send_to_kindle(session, book, user, settings, account, send)
    except library.NoKindleAddressError as exc:
        raise HTTPException(
            status_code=422, detail="Set your Kindle address before sending"
        ) from exc
    except library.AttachmentTooLargeError as exc:
        raise HTTPException(
            status_code=413,
            detail=f"This book is too large to email; the limit is {exc.limit_bytes} bytes",
        ) from exc
    except FileNotFoundError as exc:
        log.error("Book %s references a missing file: %s", book_id, book.file_path)
        raise HTTPException(status_code=500, detail="The stored file is missing") from exc
    except SendFailedError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    # The Kindle address is personal data, so the log names the reader by id only.
    log.info(
        "Book %s sent to the Kindle of user %s",
        book_id,
        user.id,
        extra={"event": "book_sent_to_kindle", "book_id": book_id, "user_id": user.id},
    )
    events.record(session, "book_sent_to_kindle", user)
    return KindleDeliveryRead(book_id=book_id, sent_to=user.kindle_email, attempted_at=attempted_at)


@router.patch("/{book_id}", response_model=BookRead)
def update_book(
    book_id: int,
    update: BookUpdate,
    session: Session = Depends(get_session),
    user: User = Depends(require_admin),
) -> BookRead:
    """Correct a book's metadata, e.g."""
    book = session.get(Book, book_id)
    if book is None:
        raise HTTPException(status_code=404, detail="Book not found")

    fields = update.model_dump(exclude_unset=True)
    for key, value in fields.items():
        setattr(book, key, value)

    session.add(book)
    session.commit()
    session.refresh(book)
    log.info(
        "%s edited the book %s",
        user.username,
        book_id,
        extra={
            "event": "book_updated",
            "book_id": book_id,
            "by_user_id": user.id,
            "fields": sorted(fields),
        },
    )
    events.record(session, "book_updated", user, book.title)
    return library.get_book(session, book_id, user)


@router.delete("/{book_id}", status_code=204)
def delete_book(
    book_id: int,
    session: Session = Depends(get_session),
    settings: Settings = Depends(get_settings),
    admin: User = Depends(require_admin),
) -> None:
    """Remove a book, its file, and everything readers had on it."""
    book = session.get(Book, book_id)
    title = book.title if book else None
    try:
        library.delete_book(session, book_id, settings)
    except library.BookNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Book not found") from exc
    log.info(
        "%s deleted the book %s",
        admin.username,
        book_id,
        extra={"event": "book_deleted", "book_id": book_id, "by_user_id": admin.id},
    )
    events.record(session, "book_deleted", admin, title)
