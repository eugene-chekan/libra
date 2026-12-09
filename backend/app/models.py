import re
from datetime import UTC, datetime
from typing import Literal, get_args

from pydantic import NaiveDatetime, field_validator
from sqlalchemy import JSON as SA_JSON
from sqlalchemy import (
    CheckConstraint,
    Column,
    Index,
    LargeBinary,
    String,
    UniqueConstraint,
    event,
    text,
)
from sqlmodel import Field, SQLModel

from app.naming import fold_name

# One "@", text on both sides, and a dot after it: enough to catch a typo, which is all a check
# can do before the address is used. The client checks the same shape.
EMAIL_SHAPE = re.compile(r"[^\s@]+@[^\s@]+\.[^\s@]+")


def required_text(value: str | None) -> str:
    """Trim a text field that a book cannot be without, and refuse it empty or null."""
    if value is None or not value.strip():
        raise ValueError("must not be empty")
    return value.strip()


# Ancient works have years before 0: Plato's Republic is about -380. The client checks the same
# range.
MIN_YEAR = -3000


def latest_year() -> int:
    """The latest year a book may have: next year, for a book dated ahead of its release."""
    return datetime.now(UTC).year + 1


def plausible_year(value: int | None) -> int | None:
    """Refuse a year outside MIN_YEAR to `latest_year()`; None means no year."""
    if value is not None and not MIN_YEAR <= value <= latest_year():
        raise ValueError(f"must be between {MIN_YEAR} and {latest_year()}")
    return value


def kindle_address(value: str | None) -> str | None:
    """Trim a Kindle address, turn an empty one into none, and refuse one that is not an address."""
    if value is None or not value.strip():
        return None
    value = value.strip()
    if not EMAIL_SHAPE.fullmatch(value):
        raise ValueError("is not an e-mail address")
    return value


SHELF_PRIVATE = "private"
SHELF_PUBLIC = "public"
# A Literal on the *write* models, so an unknown value is a 422 from FastAPI
# rather than a string that reaches the database. Bounds and enums never bite
# on `table=True` classes — see the note in library-organization.md.
ShelfVisibility = Literal["private", "public"]

# What a cover may claim to be. Anything else is treated as "no cover":
# serving `text/html` out of a user-uploaded archive from the API's own
# origin is stored XSS, and there is a session cookie on that origin to steal.
COVER_MEDIA_TYPES = frozenset({"image/jpeg", "image/png", "image/gif", "image/webp"})

# 0 means "not rated".
MAX_RATING = 5

SORT_TITLE = "title"
SORT_ADDED = "added"
# Default is title: what a browsing reader expects. `added` suits a library
# being actively filled.
BookSort = Literal["title", "added"]


# A table field that holds this value is annotated `NaiveDatetime`. SQLModel 0.0.48 and newer read
# a plain `datetime` as timezone-aware, and refuse the naive values made here.
def utcnow() -> datetime:
    """Current UTC time as a naive datetime."""
    return datetime.now(UTC).replace(tzinfo=None)


class BookBase(SQLModel):
    """What every view of a book has in common."""

    title: str
    author: str
    format: str
    file_path: str
    year: int | None = Field(default=None)
    blurb: str | None = Field(default=None)
    pages: int | None = Field(default=None)
    book_metadata: dict = Field(default_factory=dict, sa_column=Column(SA_JSON))


class Book(BookBase, table=True):
    """A book in the catalog."""

    __table_args__ = (CheckConstraint("pages >= 1", name="ck_book_pages"),)

    id: int | None = Field(default=None, primary_key=True)
    uploaded_by: int | None = Field(default=None, foreign_key="user.id")


class BookCreate(BookBase):
    @field_validator("title", "author", "format")
    @classmethod
    def _required(cls, value: str) -> str:
        return required_text(value)

    @field_validator("year")
    @classmethod
    def _year(cls, value: int | None) -> int | None:
        return plausible_year(value)


class BookRead(BookBase):
    """A book as one particular reader sees it."""

    id: int
    uploaded_by: int | None = None
    has_cover: bool = False
    # Changes whenever the cover's picture does; the client puts it in the cover address.
    cover_version: str | None = None
    shelf_id: int | None = None
    tag_ids: list[int] = []
    rating: int = 0
    progress: float = 0.0
    position: str | None = None
    started_at: datetime | None = None
    finished_at: datetime | None = None
    last_sent_at: datetime | None = None


class BookList(SQLModel):
    """A page of results."""

    items: list[BookRead]
    total: int


class BookUpdate(SQLModel):
    """Partial update for a book's metadata."""

    title: str | None = None
    author: str | None = None
    format: str | None = None
    year: int | None = None
    blurb: str | None = None
    pages: int | None = Field(default=None, ge=1)
    book_metadata: dict | None = None

    # Runs only on a field the caller sent, so a field left out keeps its value; one sent as
    # null or blank is refused, since the column cannot be empty.
    @field_validator("title", "author", "format")
    @classmethod
    def _required(cls, value: str | None) -> str:
        return required_text(value)

    @field_validator("year")
    @classmethod
    def _year(cls, value: int | None) -> int | None:
        return plausible_year(value)


class User(SQLModel, table=True):
    """A person with an account on this instance."""

    id: int | None = Field(default=None, primary_key=True)
    username: str = Field(unique=True, index=True)
    password_hash: str
    is_admin: bool = Field(default=False)
    kindle_email: str | None = Field(default=None)
    created_at: NaiveDatetime = Field(default_factory=utcnow)


class UserSession(SQLModel, table=True):
    """A logged-in session, keyed by the hash of its cookie token."""

    __tablename__ = "user_session"

    token_hash: str = Field(primary_key=True)
    user_id: int = Field(foreign_key="user.id", index=True)
    kind: str = Field(default="browser")
    expires_at: NaiveDatetime
    created_at: NaiveDatetime = Field(default_factory=utcnow)


class Shelf(SQLModel, table=True):
    """A named, ordered grouping of books belonging to one reader."""

    __tablename__ = "shelf"
    __table_args__ = (
        Index("ix_shelf_owner_name", "owner_id", "name_folded", unique=True),
        CheckConstraint(
            f"visibility IN ('{SHELF_PRIVATE}', '{SHELF_PUBLIC}')", name="ck_shelf_visibility"
        ),
    )

    id: int | None = Field(default=None, primary_key=True)
    owner_id: int = Field(foreign_key="user.id", index=True)
    name: str
    name_folded: str = Field(default="")
    position: int = Field(default=0)
    visibility: str = Field(default=SHELF_PRIVATE)
    created_at: NaiveDatetime = Field(default_factory=utcnow)


class ShelfCreate(SQLModel):
    name: str
    visibility: ShelfVisibility = SHELF_PRIVATE


class ShelfUpdate(SQLModel):
    """Omitted means unchanged; `name` and `visibility` are the only fields a caller may set."""

    name: str | None = None
    visibility: ShelfVisibility | None = None


class ShelfRead(SQLModel):
    """A shelf as one caller sees it."""

    id: int
    owner_id: int
    owner_username: str = ""
    name: str
    position: int
    visibility: str
    book_count: int = 0
    editable: bool = False


class ShelfOrder(SQLModel):
    """The caller's complete shelf list, in the order they want it."""

    shelf_ids: list[int]


class Tag(SQLModel, table=True):
    """A label on a book."""

    __tablename__ = "tag"
    __table_args__ = (
        Index("ix_tag_owner_name", "owner_id", "name_folded", unique=True),
        Index(
            "ix_tag_global_name",
            "name_folded",
            unique=True,
            sqlite_where=text("owner_id IS NULL"),
        ),
    )

    id: int | None = Field(default=None, primary_key=True)
    owner_id: int | None = Field(default=None, foreign_key="user.id", index=True)
    name: str
    name_folded: str = Field(default="")
    created_at: NaiveDatetime = Field(default_factory=utcnow)


@event.listens_for(Shelf, "before_insert")
@event.listens_for(Shelf, "before_update")
@event.listens_for(Tag, "before_insert")
@event.listens_for(Tag, "before_update")
def _keep_folded_name_in_step(_mapper: object, _connection: object, target: Shelf | Tag) -> None:
    """Derive `name_folded` on every write, so no call site can forget it.

    The unique indexes rest on that column, so a stale value does not fail
    loudly — it quietly lets a duplicate through. Set here rather than in each
    of the four places that write a name, because the one that is forgotten is
    the one nobody notices.
    """
    target.name_folded = fold_name(target.name)


class BookTag(SQLModel, table=True):
    """Which books carry which tags."""

    __tablename__ = "book_tag"

    book_id: int = Field(foreign_key="book.id", primary_key=True)
    tag_id: int = Field(foreign_key="tag.id", primary_key=True)


class TagCreate(SQLModel):
    name: str


class TagUpdate(SQLModel):
    name: str | None = None


class TagRead(SQLModel):
    """A tag as one caller sees it."""

    id: int
    name: str
    owner_id: int | None = None
    is_global: bool = False
    book_count: int = 0
    editable: bool = False


class UserBookState(SQLModel, table=True):
    """One reader's relationship with one book."""

    __tablename__ = "user_book_state"
    __table_args__ = (
        CheckConstraint(f"rating BETWEEN 0 AND {MAX_RATING}", name="ck_user_book_state_rating"),
        CheckConstraint("progress BETWEEN 0 AND 1", name="ck_user_book_state_progress"),
    )

    user_id: int = Field(foreign_key="user.id", primary_key=True)
    book_id: int = Field(foreign_key="book.id", primary_key=True)
    shelf_id: int | None = Field(default=None, foreign_key="shelf.id")
    rating: int = Field(default=0)  # 0 = unrated
    progress: float = Field(default=0.0)
    # Exactly where the reader stopped, in the reading client's own terms. For EPUB that is an
    # epub.js CFI. `progress` says how far through the book that is, for the bar and the shelf;
    # this says where, and it is what the reader is put back to. The two are kept apart because
    # a percentage cannot be turned back into a place: doing so goes through a measurement of
    # the book taken from a different parse of it than the one on screen, and on some real books
    # the answer lands nowhere. Opaque to the server, which never reads it.
    position: str | None = Field(default=None)
    started_at: NaiveDatetime | None = Field(default=None)
    finished_at: NaiveDatetime | None = Field(default=None)
    last_sent_at: NaiveDatetime | None = Field(default=None)
    updated_at: NaiveDatetime = Field(default_factory=utcnow)


class UserBookStateWrite(SQLModel):
    """The writable half of a reader's state."""

    rating: int = Field(default=0, ge=0, le=MAX_RATING)
    progress: float = Field(default=0.0, ge=0, le=1)
    position: str | None = Field(default=None, max_length=1000)
    shelf_id: int | None = None
    tag_ids: list[int] | None = None


class Note(SQLModel, table=True):
    """A reader's note or highlight."""

    __table_args__ = (CheckConstraint("page >= 1", name="ck_note_page"),)

    id: int | None = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id", index=True)
    book_id: int = Field(foreign_key="book.id", index=True)
    text: str
    page: int | None = Field(default=None)
    created_at: NaiveDatetime = Field(default_factory=utcnow)


class NoteCreate(SQLModel):
    """The writable half of a note."""

    text: str
    page: int | None = Field(default=None, ge=1)


class NoteUpdate(SQLModel):
    """Every field optional, so a caller may send only what changed."""

    text: str | None = None
    page: int | None = Field(default=None, ge=1)


class NoteRead(SQLModel):
    """No `user_id`: every note a caller can read is their own, so publishing the field would
    only ever restate the session.
    """

    id: int
    book_id: int
    text: str
    page: int | None
    created_at: datetime


MessageRole = Literal["user", "librarian"]
ROLE_READER: MessageRole = "user"
ROLE_LIBRARIAN: MessageRole = "librarian"


class Conversation(SQLModel, table=True):
    """One reader's exchange with the librarian; "New chat" starts the next one."""

    id: int | None = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id", index=True)
    title: str | None = Field(default=None)
    created_at: NaiveDatetime = Field(default_factory=utcnow)


class Message(SQLModel, table=True):
    """One turn in a conversation, from the reader or the librarian."""

    __table_args__ = (
        CheckConstraint(
            "role IN ({})".format(", ".join(f"'{role}'" for role in get_args(MessageRole))),
            name="ck_message_role",
        ),
    )

    id: int | None = Field(default=None, primary_key=True)
    conversation_id: int = Field(foreign_key="conversation.id", index=True)
    # `sa_type` explicit: SQLModel cannot derive a column type from a bare
    # `Literal` annotation on a table model (it isn't a subclass of `Enum`),
    # and raises a `TypeError` at class-creation time without this.
    # Does not restore validation — table=True classes never enforce a Literal.
    role: MessageRole = Field(sa_type=String)
    content: str
    created_at: NaiveDatetime = Field(default_factory=utcnow)
    # Tool-call status and citation, so Phase 3 can add to this shape
    # without a migration — the same reasoning as `book_metadata`.
    meta: dict = Field(default_factory=dict, sa_column=Column(SA_JSON))


class MessageCreate(SQLModel):
    """What a reader sends: the question, and the search method if they picked one."""

    content: str
    method: str | None = None


class MessageRead(SQLModel):
    id: int
    role: MessageRole
    content: str
    created_at: datetime
    meta: dict


class ConversationRead(SQLModel):
    id: int
    messages: list[MessageRead]


class Setting(SQLModel, table=True):
    """One value an admin sets while the server runs; see `app.instance_settings`."""

    key: str = Field(primary_key=True)
    value: str


class SettingsRead(SQLModel):
    """The settings as an admin sees them; a secret shows only whether it is set."""

    librarian_enabled: bool
    llm_model: str
    llm_api_key_set: bool
    librarian_passages: int
    librarian_method: str


class SettingsUpdate(SQLModel):
    """The settings to change; a field left out stays as it is.

    `llm_api_key` set to null or "" removes the key.
    """

    librarian_enabled: bool | None = None
    llm_model: str | None = None
    llm_api_key: str | None = None
    librarian_passages: int | None = None
    librarian_method: str | None = None


class LibrarianStatus(SQLModel):
    """What a reader sees: the librarian's state, and how much of the library it can search."""

    state: str
    books: int
    indexed: int
    failed: int
    pending: int
    # The search methods a reader may pick now, and the admin's choice.
    methods: list[str]
    default_method: str


class IndexFailureRead(SQLModel):
    book_id: int
    title: str
    reason: str
    failed_at: datetime


class LibrarianProgress(LibrarianStatus):
    """What an admin sees: the status, the book being indexed, and every failure."""

    current_book: str | None
    model_error: str | None
    failures: list[IndexFailureRead]


class UserCreate(SQLModel):
    username: str
    password: str
    is_admin: bool = False
    kindle_email: str | None = None

    @field_validator("kindle_email")
    @classmethod
    def _kindle_address(cls, value: str | None) -> str | None:
        return kindle_address(value)


class UserRead(SQLModel):
    """Defined standalone, never derived from `User`, so that adding a field to the table
    cannot silently start publishing it — `password_hash` in particular.
    """

    id: int
    username: str
    is_admin: bool
    kindle_email: str | None
    created_at: datetime


class CurrentUserRead(UserRead):
    """`UserRead` plus the server configuration the caller needs to act on."""

    kindle_sender: str | None = None


class UserUpdate(SQLModel):
    password: str | None = None
    kindle_email: str | None = None
    is_admin: bool | None = None

    @field_validator("kindle_email")
    @classmethod
    def _kindle_address(cls, value: str | None) -> str | None:
        return kindle_address(value)


class LoginRequest(SQLModel):
    username: str
    password: str


class KindleDeliveryRead(SQLModel):
    """What a send attempt reports back."""

    book_id: int
    sent_to: str
    attempted_at: datetime


class OrphanFile(SQLModel):
    """A file in the library directory that no book row points at."""

    name: str
    size_bytes: int
    modified_at: datetime


class MissingFile(SQLModel):
    """A book whose file is not where its row says it is."""

    id: int
    title: str
    file_path: str


class MaintenanceReport(SQLModel):
    """What this installation holds, and what has come loose from it."""

    books: int
    users: int
    shelves: int
    tags: int
    notes: int
    library_bytes: int
    expired_sessions: int
    orphan_files: list[OrphanFile]
    missing_files: list[MissingFile]


class Chunk(SQLModel, table=True):
    """One passage of a book's body text, as the retrieval experiment searches it."""

    __table_args__ = (
        UniqueConstraint(
            "book_id", "chunker_version", "position", name="uq_chunk_book_version_position"
        ),
    )

    id: int | None = Field(default=None, primary_key=True)
    book_id: int = Field(foreign_key="book.id", index=True)
    position: int
    spine_index: int
    chapter_title: str | None = None
    text: str
    word_count: int
    token_count: int
    chunker_version: int


class IndexFailure(SQLModel, table=True):
    """Why a library book could not be indexed; a book indexed later loses its row."""

    book_id: int = Field(foreign_key="book.id", primary_key=True)
    reason: str
    failed_at: NaiveDatetime = Field(default_factory=utcnow)


class ChunkVector(SQLModel, table=True):
    """A chunk's text embedding by one model: float32, little-endian, unit length."""

    __tablename__ = "chunk_vector"

    chunk_id: int = Field(foreign_key="chunk.id", primary_key=True)
    model: str = Field(primary_key=True)
    vector: bytes = Field(sa_type=LargeBinary)


class Descriptor(SQLModel, table=True):
    """One LLM-written descriptor of a chunk, with its embedding by one model."""

    __table_args__ = (
        UniqueConstraint(
            "chunk_id",
            "prompt_version",
            "model",
            "position",
            name="uq_descriptor_chunk_prompt_model_position",
        ),
    )

    id: int | None = Field(default=None, primary_key=True)
    chunk_id: int = Field(foreign_key="chunk.id", index=True)
    prompt_version: str
    # The embedding model of `vector`, as in `ChunkVector.model`.
    model: str
    # The descriptor's place in the answer, from 0.
    position: int
    text: str
    vector: bytes = Field(sa_type=LargeBinary)


# SQLite's FTS5 external-content pattern: the index holds no copy of the text, and the
# triggers keep it in step with `chunk`. The migration repeats these as literals.
CHUNK_FTS_DDL = (
    "CREATE VIRTUAL TABLE chunk_fts USING fts5(text, content='chunk', content_rowid='id',"
    " tokenize='porter unicode61')",
    "CREATE TRIGGER chunk_ai AFTER INSERT ON chunk BEGIN"
    " INSERT INTO chunk_fts(rowid, text) VALUES (new.id, new.text); END",
    "CREATE TRIGGER chunk_ad AFTER DELETE ON chunk BEGIN"
    " INSERT INTO chunk_fts(chunk_fts, rowid, text) VALUES ('delete', old.id, old.text); END",
    "CREATE TRIGGER chunk_au AFTER UPDATE ON chunk BEGIN"
    " INSERT INTO chunk_fts(chunk_fts, rowid, text) VALUES ('delete', old.id, old.text);"
    " INSERT INTO chunk_fts(rowid, text) VALUES (new.id, new.text); END",
)


@event.listens_for(Chunk.__table__, "after_create")
def _create_chunk_fts(target, connection, **kw) -> None:
    """Build the full-text index wherever `create_all` builds `chunk`, as the tests do."""
    for statement in CHUNK_FTS_DDL:
        connection.execute(text(statement))


class ExperimentBook(SQLModel):
    """One test book of the experiment, and how far it is in this library."""

    file: str
    title: str
    author: str
    genre: str
    book_id: int | None
    indexed: bool
    descriptors: bool


class ExperimentProtocol(SQLModel):
    """The fixed settings of the experiment and of the run the page shows."""

    protocol: str
    run: str
    run_date: str
    git_commit: str
    chunker_version: int
    embedding_model: str
    descriptor_model: str
    prompt_version: str
    chunk_descriptors: int
    question_descriptors: int
    depth: int
    rrf_k: int
    k_values: list[int]
    mrr_k: int
    resamples: int
    seed: int
    confidence: float
    alpha: float
    chunk_prompt: str
    question_prompt: str


class ExperimentSummaryRow(SQLModel):
    method: str
    set: str
    genre: str
    questions: int
    recall_5: float
    recall_10: float
    mrr_10: float


class ExperimentTest(SQLModel):
    """One hypothesis test of the run's report."""

    name: str
    family: str
    comparison: str
    questions: int
    difference: float
    low: float
    high: float
    p: float
    p_holm: float | None


class ExperimentRecall(SQLModel):
    """recall@10 of one method in one genre, with its 95% interval."""

    method: str
    genre: str
    questions: int
    recall: float
    low: float
    high: float


class ExperimentCurve(SQLModel):
    """recall@k of one method over one question set, for k = 1, 2, …"""

    method: str
    set: str
    values: list[float]


class ExperimentSearchState(SQLModel):
    """What live search can use now."""

    librarian_on: bool
    llm_connected: bool
    model_loaded: bool
    books_found: int
    books_indexed: int
    books_described: int


class ExperimentOverview(SQLModel):
    """Everything the experiment page shows, except the questions and live search."""

    available: bool
    problem: str | None = None
    methods: list[str]
    text_methods: list[str]
    protocol: ExperimentProtocol | None = None
    books: list[ExperimentBook] = []
    summary: list[ExperimentSummaryRow] = []
    tests: list[ExperimentTest] = []
    recall: list[ExperimentRecall] = []
    curves: list[ExperimentCurve] = []
    search: ExperimentSearchState


class ExperimentQuestion(SQLModel):
    """One question the run used."""

    id: str
    set: str
    genre: str
    kind: str
    text: str
    title: str


class ExperimentSearchRequest(SQLModel):
    """A question to search: a typed one, or one of the run's by its id."""

    question: str | None = Field(default=None, max_length=1000)
    question_id: str | None = None
    methods: list[str] | None = None
    count: int = Field(default=5, ge=1, le=20)


class ExperimentPassage(SQLModel):
    rank: int | None
    chunk_id: int
    book_id: int
    title: str
    author: str | None
    chapter_title: str | None
    excerpt: str
    source: bool


class ExperimentMethodResult(SQLModel):
    """What one method found, and where it put the source chunk."""

    method: str
    passages: list[ExperimentPassage]
    # The source chunk's rank now, and in the run; None past the depth or with no source.
    source_rank: int | None
    run_rank: int | None
    error: str | None


class ExperimentSearchResult(SQLModel):
    question: str
    question_id: str | None
    source: ExperimentPassage | None
    descriptors: list[str] | None
    descriptors_note: str | None
    results: list[ExperimentMethodResult]
