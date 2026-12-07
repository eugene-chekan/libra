"""The experiment page: the main run's results, and live search with all six methods."""

from collections import OrderedDict

import httpx2
import numpy as np
from sqlmodel import Session, col, select

from app import instance_settings
from app.config import Settings
from app.librarian import excerpt
from app.models import (
    Book,
    Chunk,
    ExperimentBook,
    ExperimentCurve,
    ExperimentMethodResult,
    ExperimentOverview,
    ExperimentPassage,
    ExperimentProtocol,
    ExperimentQuestion,
    ExperimentRecall,
    ExperimentSearchRequest,
    ExperimentSearchResult,
    ExperimentSearchState,
    ExperimentSummaryRow,
    ExperimentTest,
)
from rag import experiment_data
from rag.chunking import CHUNKER_VERSION
from rag.corpus import CorpusError
from rag.deepseek import ChatStatusError, HttpChat
from rag.descriptors import (
    CHUNK_DESCRIPTORS,
    CHUNK_PROMPT,
    PROMPT_VERSION,
    QUESTION_DESCRIPTORS,
    QUESTION_PROMPT,
    describe,
)
from rag.embeddings import embed_passages
from rag.experiment_data import ExperimentData
from rag.indexer import indexer
from rag.metrics import K_VALUES, MRR_K, rank_of
from rag.report import ALPHA, CONFIDENCE, RESAMPLES, SEED
from rag.search import (
    DESCRIPTOR_METHODS,
    METHODS,
    RRF_K,
    TEXT_METHODS,
    DescriptorIndex,
    VectorIndex,
    search,
)

# The curve of recall@k goes from k = 1 to this.
CURVE_K = 20
# Typed questions whose descriptors are kept, so asking again makes no new API call.
KEPT_DESCRIPTIONS = 256
# A page waits for the LLM this long; the experiment's own runs waited 120 s.
LIVE_TIMEOUT_SECONDS = 30
NO_DIR = "LIBRA_EXPERIMENT_DIR is not set, so the experiment's files cannot be found."

_described: OrderedDict[str, list[str]] = OrderedDict()


class QuestionNotFoundError(LookupError):
    """No question of the run has this id."""


def _data(settings: Settings) -> tuple[ExperimentData | None, str | None]:
    try:
        data = experiment_data.load_from(settings)
    except CorpusError as exc:
        return None, str(exc)
    return (data, None) if data is not None else (None, NO_DIR)


def _protocol(data: ExperimentData, settings: Settings) -> ExperimentProtocol:
    return ExperimentProtocol(
        protocol=data.run["protocol"],
        run=experiment_data.MAIN_RUN,
        run_date=data.run["created_at"][:10],
        git_commit=data.run["git_commit"],
        chunker_version=data.run["chunker_version"],
        embedding_model=data.run["embedding_model"],
        descriptor_model=settings.deepseek_model,
        prompt_version=data.run["prompt_version"],
        chunk_descriptors=CHUNK_DESCRIPTORS,
        question_descriptors=QUESTION_DESCRIPTORS,
        depth=data.run["depth"],
        rrf_k=RRF_K,
        k_values=list(K_VALUES),
        mrr_k=MRR_K,
        resamples=RESAMPLES,
        seed=SEED,
        confidence=CONFIDENCE,
        alpha=ALPHA,
        chunk_prompt=CHUNK_PROMPT,
        question_prompt=QUESTION_PROMPT,
    )


def _curves(data: ExperimentData) -> list[ExperimentCurve]:
    curves = []
    for method in METHODS:
        for question_set in ("all", "hand", "drafted"):
            ranks = [
                int(row["rank"]) if row["rank"] else None
                for row in data.ranks
                if row["method"] == method and question_set in ("all", row["set"])
            ]
            if not ranks:
                continue
            values = [
                round(sum(rank is not None and rank <= k for rank in ranks) / len(ranks), 4)
                for k in range(1, CURVE_K + 1)
            ]
            curves.append(ExperimentCurve(method=method, set=question_set, values=values))
    return curves


def _states(
    session: Session, settings: Settings, data: ExperimentData
) -> list[experiment_data.BookState]:
    return experiment_data.book_states(session, data, settings.embedding_model)


def overview(session: Session, settings: Settings) -> ExperimentOverview:
    """The page's description, settings and results, and what live search can use now."""
    stored = instance_settings.load(session)
    data, problem = _data(settings)
    states = _states(session, settings, data) if data else []
    search_state = ExperimentSearchState(
        librarian_on=stored.librarian_enabled,
        llm_connected=stored.llm_connected,
        model_loaded=indexer.model_loaded(),
        books_found=sum(state.book_id is not None for state in states),
        books_indexed=sum(state.indexed(data) for state in states),
        books_described=sum(state.descriptors for state in states),
    )
    base = {"methods": list(METHODS), "text_methods": list(TEXT_METHODS), "search": search_state}
    if data is None:
        return ExperimentOverview(available=False, problem=problem, **base)
    return ExperimentOverview(
        available=True,
        protocol=_protocol(data, settings),
        books=[
            ExperimentBook(
                file=state.book.file,
                title=state.book.title,
                author=state.book.author,
                genre=state.book.genre,
                book_id=state.book_id,
                indexed=state.indexed(data),
                descriptors=state.descriptors,
            )
            for state in states
        ],
        summary=[
            ExperimentSummaryRow(
                method=row["method"],
                set=row["set"],
                genre=row["genre"],
                questions=int(row["questions"]),
                recall_5=float(row["recall@5"]),
                recall_10=float(row["recall@10"]),
                mrr_10=float(row["mrr@10"]),
            )
            for row in data.summary
        ],
        tests=[
            ExperimentTest(
                name=row["name"],
                family=row["family"],
                comparison=row["comparison"],
                questions=int(row["questions"]),
                difference=float(row["difference"]),
                low=float(row["low"]),
                high=float(row["high"]),
                p=float(row["p"]),
                p_holm=float(row["p_holm"]) if row["p_holm"] else None,
            )
            for row in data.tests
        ],
        recall=[
            ExperimentRecall(
                method=row["method"],
                genre=row["genre"],
                questions=int(row["questions"]),
                recall=float(row["recall@10"]),
                low=float(row["low"]),
                high=float(row["high"]),
            )
            for row in data.recall
        ],
        curves=_curves(data),
        **base,
    )


def questions(settings: Settings) -> list[ExperimentQuestion]:
    """Every question the run used, hand questions first."""
    data, _ = _data(settings)
    if data is None:
        return []
    titles = {book.file: book.title for book in data.books}
    return [
        ExperimentQuestion(
            id=question.id,
            set=question.set,
            genre=question.genre,
            kind=question.kind,
            text=question.text,
            title=titles[question.file],
        )
        for question in data.questions.values()
    ]


def llm_client(key: str, base_url: str) -> HttpChat:
    """The chat client for a typed question: no retry and a short wait, as a page needs."""
    return HttpChat(key, base_url, LIVE_TIMEOUT_SECONDS)


def _live_descriptors(
    session: Session, settings: Settings, question: str
) -> tuple[list[str] | None, str | None]:
    """A typed question's descriptors from the LLM, with the experiment's prompt and model.

    Returns:
        The descriptors, or None and why there are none.
    """
    if question in _described:
        _described.move_to_end(question)
        return _described[question], None
    key = instance_settings.load(session).llm_api_key
    if key is None:
        return None, "No LLM key is set, so a new question gets no descriptors."
    # Here, not at the top: the server does not load the SDK until a question needs it.
    from rag.deepseek import DeepSeek, InvalidOutputError, StopRunError

    deepseek = DeepSeek(
        settings.model_copy(update={"deepseek_api_key": key}),
        client=llm_client(key.get_secret_value(), settings.deepseek_base_url),
    )
    try:
        found, _ = describe(deepseek, QUESTION_PROMPT, question, QUESTION_DESCRIPTORS)
    except InvalidOutputError:
        return None, "The LLM gave no valid descriptors for this question."
    except StopRunError:
        return None, "The LLM refused the key, or the account has no balance."
    except (ChatStatusError, httpx2.HTTPError, ValueError, KeyError) as exc:
        # Only the error's type: its message can repeat the request.
        return None, f"The LLM could not be reached ({type(exc).__name__})."
    _described[question] = found
    if len(_described) > KEPT_DESCRIPTIONS:
        _described.popitem(last=False)
    return found, None


def _passages(
    session: Session, chunk_ids: list[int], source_id: int | None
) -> tuple[dict[int, ExperimentPassage], ExperimentPassage | None]:
    """The shown chunks by id, with no rank yet, as short excerpts."""
    rows = session.exec(
        select(Chunk, Book).join(Book, Book.id == Chunk.book_id).where(col(Chunk.id).in_(chunk_ids))
    ).all()
    passages = {
        chunk.id: ExperimentPassage(
            rank=None,
            chunk_id=chunk.id,
            book_id=book.id,
            title=book.title,
            author=book.author,
            chapter_title=chunk.chapter_title,
            excerpt=excerpt(chunk.text),
            source=chunk.id == source_id,
        )
        for chunk, book in rows
    }
    # The source is shown once in full, above the methods; each method shows the excerpt.
    texts = {chunk.id: chunk.text for chunk, _ in rows}
    source = None
    if source_id in passages:
        whole = " ".join(texts[source_id].split())
        source = passages[source_id].model_copy(update={"excerpt": whole})
    return passages, source


def run_search(
    session: Session, settings: Settings, request: ExperimentSearchRequest
) -> ExperimentSearchResult:
    """Search the experiment's books with each chosen method, as the run did.

    Args:
        session: Open database session.
        settings: Names the model and the experiment folder.
        request: A typed question or a run question's id, the methods, and how many
            passages to show for each.

    Raises:
        QuestionNotFoundError: `question_id` names no question of the run.
        ValueError: No question is given, or a method is unknown.
    """
    data, problem = _data(settings)
    if data is None:
        raise ValueError(problem)
    methods = request.methods or list(METHODS)
    if unknown := [method for method in methods if method not in METHODS]:
        raise ValueError(f"unknown method {unknown[0]!r}")

    states = _states(session, settings, data)
    question_id = request.question_id
    descriptors: list[str] | None = None
    note: str | None = None
    source_id: int | None = None
    if question_id is not None:
        if question_id not in data.questions:
            raise QuestionNotFoundError(question_id)
        asked = data.questions[question_id]
        text = asked.text
        descriptors = data.query_descriptors.get(question_id, [])
        if not descriptors:
            note = "This question's descriptors failed in the run, so it gets none, as there."
        book_id = next((s.book_id for s in states if s.book.file == asked.file), None)
        source_id = session.exec(
            select(Chunk.id).where(
                Chunk.book_id == book_id,
                Chunk.position == asked.position,
                Chunk.chunker_version == CHUNKER_VERSION,
            )
        ).first()
    else:
        text = (request.question or "").strip()
        if not text:
            raise ValueError("type a question, or pick one of the run's")

    indexed = [state for state in states if state.indexed(data)]
    books = [state.book_id for state in indexed]
    all_described = bool(indexed) and all(state.descriptors for state in indexed)
    wants_descriptors = any(method in DESCRIPTOR_METHODS for method in methods)
    if wants_descriptors and descriptors is None and all_described:
        descriptors, note = _live_descriptors(session, settings, text)

    found: dict[str, list[int]] = {}
    errors: dict[str, str] = {}
    with indexer.using_model(settings) as model:
        vectors = descriptor_index = None
        if model is not None and books:
            key = (settings.embedding_model, *books)
            vectors = indexer.cached(
                "experiment-vectors",
                key,
                lambda: VectorIndex.load(session, settings.embedding_model, books),
            )
            if all_described:
                descriptor_index = indexer.cached(
                    "experiment-descriptors",
                    key,
                    lambda: DescriptorIndex.load(
                        session, PROMPT_VERSION, settings.embedding_model, books
                    ),
                )
        query = (
            embed_passages(model, descriptors)
            if model is not None and descriptors
            else np.empty((0, 0), dtype=np.float32)
        )
        for method in methods:
            error = _why_not(method, books, model is not None, all_described, descriptors, note)
            if error:
                errors[method] = error
                continue
            found[method] = search(
                session,
                vectors,
                model,
                text,
                method,
                descriptors=descriptor_index,
                query_descriptors=query,
                books=books,
            )

    shown = {chunk_id for ranking in found.values() for chunk_id in ranking[: request.count]}
    if source_id is not None:
        shown.add(source_id)
    passages, source = _passages(session, list(shown), source_id)
    results = []
    for method in methods:
        ranking = found.get(method, [])
        results.append(
            ExperimentMethodResult(
                method=method,
                passages=[
                    passages[chunk_id].model_copy(update={"rank": rank})
                    for rank, chunk_id in enumerate(ranking[: request.count], start=1)
                    if chunk_id in passages
                ],
                source_rank=rank_of(ranking, source_id) if source_id and method in found else None,
                run_rank=data.run_rank(question_id, method) if question_id else None,
                error=errors.get(method),
            )
        )
    return ExperimentSearchResult(
        question=text,
        question_id=question_id,
        source=source,
        descriptors=descriptors,
        descriptors_note=note,
        results=results,
    )


def _why_not(
    method: str,
    books: list[int],
    model_loaded: bool,
    all_described: bool,
    descriptors: list[str] | None,
    note: str | None,
) -> str | None:
    """Why a method cannot run now; None when it can."""
    if not books:
        return "No experiment book is indexed in this library yet."
    if method == "bm25":
        return None
    if not model_loaded:
        return "The embedding model is not loaded. An admin can turn the librarian on."
    if method in TEXT_METHODS:
        return None
    if not all_described:
        return "The experiment's descriptors are not loaded for every indexed book yet."
    if descriptors is None:
        return note or "This question has no descriptors."
    return None
