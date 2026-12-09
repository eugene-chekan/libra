import json
from collections.abc import Iterator

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlmodel import Session

from app import instance_settings, librarian, library
from app.auth import current_user
from app.config import Settings, get_settings
from app.db import get_session
from app.logging_config import get_logger
from app.models import ConversationRead, LibrarianStatus, MessageCreate, User

router = APIRouter(prefix="/conversations", tags=["librarian"])
status_router = APIRouter(prefix="/librarian", tags=["librarian"])

log = get_logger(__name__)


@router.get("/mine", response_model=ConversationRead)
def get_my_conversation(
    session: Session = Depends(get_session),
    user: User = Depends(current_user),
) -> ConversationRead:
    """The reader's newest conversation, created on first access."""
    conversation = library.my_conversation(session, user)
    messages = library.conversation_messages(session, conversation.id)
    return ConversationRead(id=conversation.id, messages=messages)


@router.post("", response_model=ConversationRead, status_code=201)
def start_conversation(
    session: Session = Depends(get_session),
    user: User = Depends(current_user),
) -> ConversationRead:
    """Start a new, empty conversation; the next `GET /mine` returns it."""
    conversation = library.new_conversation(session, user)
    return ConversationRead(id=conversation.id, messages=[])


@router.post("/{conversation_id}/messages")
def send_message(
    conversation_id: int,
    message: MessageCreate,
    session: Session = Depends(get_session),
    settings: Settings = Depends(get_settings),
    user: User = Depends(current_user),
) -> StreamingResponse:
    """Persist the reader's message, then stream the librarian's reply."""
    if not message.content.strip():
        raise HTTPException(status_code=422, detail="Message must not be empty")
    offered = instance_settings.load(session).available_methods
    if message.method is not None and message.method not in offered:
        raise HTTPException(status_code=422, detail=f"The method {message.method!r} is not offered")

    try:
        library.add_question(session, conversation_id, user, message.content)
    except library.ConversationNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Conversation not found") from exc
    # The question itself is private, so only its length is logged.
    log.info(
        "User %s asked the librarian a question",
        user.id,
        extra={
            "event": "librarian_question",
            "conversation_id": conversation_id,
            "user_id": user.id,
            "length": len(message.content),
        },
    )

    def stream() -> Iterator[str]:
        # A fresh session, opened and closed entirely inside this generator:
        # `session` above belongs to the request and is gone by the time
        # this code runs, since a StreamingResponse's body is read after
        # the route handler has already returned.
        with Session(session.get_bind()) as stream_session:
            reply_text = ""
            meta: dict = {}
            for chunk in librarian.generate_reply(
                stream_session, settings, message.content, message.method
            ):
                if chunk["type"] == "token":
                    reply_text += chunk["text"]
                elif chunk["type"] == "citation":
                    citation = {key: value for key, value in chunk.items() if key != "type"}
                    meta.setdefault("citations", []).append(citation)
                elif chunk["type"] == "tool_status" and chunk["status"] == "done":
                    meta["tool_call"] = {"summary": chunk["summary"]}
                yield f"data: {json.dumps(chunk, ensure_ascii=False)}\n\n"

            reply = library.add_reply(stream_session, conversation_id, reply_text.strip(), meta)
            done = {"type": "done", "message_id": reply.id}
            yield f"data: {json.dumps(done, ensure_ascii=False)}\n\n"

    return StreamingResponse(stream(), media_type="text/event-stream")


@status_router.get("/status", response_model=LibrarianStatus)
def get_status(
    session: Session = Depends(get_session),
    settings: Settings = Depends(get_settings),
    _: User = Depends(current_user),
) -> LibrarianStatus:
    """Whether the librarian can search, and how much of the library it can search."""
    return librarian.status(session, settings)
