"""What the commands a person answers in sittings share: the prompt loop and the file guard."""

from collections.abc import Callable
from pathlib import Path

from rag.corpus import CorpusError


def ask_until(ask: Callable[[str], str], prompt: str, accept: Callable[[str], bool]) -> str:
    """Ask again until `accept` takes the answer; return it without surrounding spaces."""
    while True:
        answer = ask(prompt).strip()
        if accept(answer):
            return answer


def refuse_a_changed_file[T](out: Path, records: list[T], read: Callable[[Path], list[T]]) -> None:
    """Stop before writing when `out` no longer holds what this session expects.

    Args:
        out: The file this session appends to.
        records: What this session believes the file holds.
        read: Reads and checks the file.

    Raises:
        CorpusError: The file changed while the session was open.
    """
    try:
        on_disk = read(out)
    except CorpusError:
        on_disk = []
    if on_disk != records:
        raise CorpusError(
            f"{out.name} changed while this session was open: another session or an editor "
            "wrote it. Nothing more was written; the answer you just gave is not in the file. "
            "Run the command again."
        )
