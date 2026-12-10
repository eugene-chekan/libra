"""Chicago style, 16th edition, notes and bibliography: the three forms of each source.

A source is a dict of fields read from a `references.md` in the note's form (see
`read_sources`). Each function returns Markdown: `*...*` is italic. The forms follow the
examples in appendix 5 of the department's guide.
"""

import re
from datetime import date

TYPES = ("book", "article", "paper", "web", "preprint", "report")
CYRILLIC = re.compile(r"[А-Яа-яЁёІіЎў]")
# Three em dashes stand for the names of the entry above (Chicago 16, 14.63).
REPEATED_AUTHOR = "———"
# A note names up to three authors; four or more become the first one and "et al."
NOTE_AUTHORS = 3
# The bibliography names up to ten authors; more become the first seven and "et al."
BIB_AUTHORS, BIB_AUTHORS_SHOWN = 10, 7


def read_sources(text):
    """Read the sources of a references file in the note's form.

    Each source starts with an `@key` line, followed by `field: value` lines; a blank
    line ends it. Lines before the first `@key` are free text and are skipped.

    Args:
        text: the whole references file.

    Returns:
        A dict from key to a dict of fields.

    Raises:
        ValueError: a source has no `type` or `title`, or an unknown type.
    """
    sources, current = {}, None
    for line in text.splitlines():
        if m := re.fullmatch(r"@([\w-]+)\s*", line):
            current = sources[m.group(1)] = {}
        elif current is not None and (m := re.fullmatch(r"(\w+):\s*(.+)", line)):
            current[m.group(1)] = m.group(2).strip()
        elif not line.strip():
            current = None
    for key, source in sources.items():
        if source.get("type") not in TYPES or "title" not in source:
            raise ValueError(f"@{key} needs a title and a type from {', '.join(TYPES)}")
    return sources


def authors(source):
    """The source's authors: each is (last, first), or (name, None) for an organisation."""
    found = []
    for name in filter(None, (n.strip() for n in source.get("author", "").split(";"))):
        last, comma, first = name.partition(",")
        found.append((last.strip(), first.strip()) if comma else (name, None))
    return found


def _natural(person):
    last, first = person
    return f"{first} {last}" if first else last


def _series(names):
    if len(names) <= 2:
        return " and ".join(names)
    return ", ".join(names[:-1]) + ", and " + names[-1]


def note_names(people):
    """Authors as a note gives them: "Pippa Norris", or "Vladimir Karpukhin et al."."""
    if len(people) > NOTE_AUTHORS:
        return f"{_natural(people[0])} et al."
    return _series([_natural(p) for p in people])


def short_names(people):
    """Authors as a short note gives them: last names only."""
    if len(people) > NOTE_AUTHORS:
        return f"{people[0][0]} et al."
    return _series([last for last, _ in people])


def bib_names(people):
    """Authors as the bibliography gives them: the first one inverted."""
    first = f"{people[0][0]}, {people[0][1]}" if people[0][1] else people[0][0]
    if len(people) > BIB_AUTHORS:
        return (
            ", ".join([first] + [_natural(p) for p in people[1:BIB_AUTHORS_SHOWN]])
            + ", et al."
        )
    rest = [_natural(p) for p in people[1:]]
    if not rest:
        return first
    if len(rest) == 1:
        return f"{first} and {rest[0]}"
    return f"{first}, " + ", ".join(rest[:-1]) + ", and " + rest[-1]


def long_date(value):
    """ "2026-11-15" as "November 15, 2026"; a year alone stays as it is."""
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        day = date.fromisoformat(value)
        return f"{day:%B} {day.day}, {day.year}"
    return value


def quoted(title, after):
    """A title in quotation marks, with the comma or period inside them.

    A title that ends in "?" or "!" takes no comma or period after it.
    """
    return f"“{title}”" if title[-1] in "?!" else f"“{title}{after}”"


def _join(*parts, sep=", "):
    return sep.join(p for p in parts if p)


def _published(source):
    """ "Toronto: IIBA, 2015", or as much of it as the source gives."""
    where = _join(source.get("place"), source.get("publisher"), sep=": ")
    return _join(where, long_date(source.get("date") or source.get("year", "")))


def _link(source):
    if source.get("doi"):
        return f"doi: {source['doi']}"
    return source.get("url", "")


def _issue(source):
    """ "43, no. 4 (2023)" for a journal; the part after the journal title."""
    volume = _join(
        source.get("volume"), source.get("issue") and f"no. {source['issue']}"
    )
    year = source.get("year") or source.get("date", "")[:4]
    return _join(volume, f"({year})", sep=" ") if year else volume


def _web_date(source):
    if source.get("date"):
        return long_date(source["date"])
    if source.get("accessed"):
        return f"accessed {long_date(source['accessed'])}"
    return ""


def finish(text):
    """End a note or a part of an entry with a period, inside a closing quotation mark."""
    if text.endswith("”"):
        return text if text[-2] in ".?!" else text[:-1] + ".”"
    return text if text.endswith((".", "?", "!")) else text + "."


def note(source, locator=""):
    """The full note, for the first time the text cites the source.

    Args:
        source: the source's fields.
        locator: the page or part cited, such as "135–137"; may be empty.

    Returns:
        The note without its final period, so that notes can be joined with "; ";
        `finish` adds it.
    """
    people = note_names(authors(source)) if source.get("author") else ""
    title, kind = source["title"], source["type"]
    if kind == "book":
        body = _join(f"*{title}*", source.get("edition"))
        return _join(people, f"{body} ({_published(source)})", locator)
    if kind == "report":
        body = _join(f"*{title}*", source.get("number"))
        return _join(
            people, f"{body} ({_published(source)})", locator, source.get("url")
        )
    if kind == "article":
        where = _join(f"*{source['container']}*", _issue(source), sep=" ")
        if locator:
            where += f": {locator}"
        return _join(people, quoted(title, ",")) + " " + _join(where, _link(source))
    if kind == "paper":
        where = f"in *{source['container']}* ({_published(source)})"
        return (
            _join(people, quoted(title, ","))
            + " "
            + _join(where, locator, _link(source))
        )
    if kind == "preprint":
        return _join(
            people,
            f"{quoted(title, '')} ({_published(source)})",
            locator,
            _link(source),
        )
    return (
        _join(people, quoted(title, ","))
        + " "
        + _join(source.get("container"), _web_date(source), source.get("url"))
    )


def short_note(source, locator=""):
    """The short note, for a later citation of a source the text cited before."""
    title = source.get("short") or source["title"].split(":")[0]
    people = short_names(authors(source)) if source.get("author") else ""
    if source["type"] in ("book", "report"):
        return _join(people, f"*{title}*", locator)
    if not locator:
        return _join(people, quoted(title, ""))
    return _join(people, quoted(title, ",")) + f" {locator}"


def ibid(locator=""):
    """The note for the same source as the note just before it."""
    return _join("Ibid.", locator)


def bibliography(source, repeated=False):
    """The entry in the list of sources, with its final period.

    Args:
        source: the source's fields.
        repeated: The entry above has the same authors, so a dash stands for them.
    """
    people = bib_names(authors(source)) if source.get("author") else ""
    if people and repeated:
        people = REPEATED_AUTHOR
    title, kind = source["title"], source["type"]
    if kind in ("book", "report"):
        parts = [
            f"*{title}*",
            source.get("edition"),
            source.get("number"),
            _published(source),
        ]
        parts.append(source.get("url"))
    elif kind == "article":
        where = _join(f"*{source['container']}*", _issue(source), sep=" ")
        if source.get("pages"):
            where += f": {source['pages']}"
        parts = [quoted(title, "."), where, _link(source)]
    elif kind == "paper":
        where = _join(f"In *{source['container']}*", source.get("pages"))
        parts = [quoted(title, "."), where, _published(source), _link(source)]
    elif kind == "preprint":
        parts = [quoted(title, "."), _published(source), _link(source)]
    else:
        when = long_date(source["date"]) if source.get("date") else ""
        accessed = (
            f"Accessed {long_date(source['accessed'])}"
            if source.get("accessed")
            else ""
        )
        parts = [
            quoted(title, "."),
            source.get("container"),
            when or accessed,
            source.get("url"),
        ]
    return " ".join(finish(p) for p in [people, *parts] if p)


def bibliography_list(sources):
    """The list of sources in order, each author's name written once (Chicago 16, 14.63)."""
    entries, above = [], None
    for source in sorted(sources, key=sort_key):
        names = authors(source) if source.get("author") else None
        entries.append(bibliography(source, repeated=names == above))
        above = names
    return entries


def _words(text):
    return " ".join(re.sub(r"[^\w\s]", " ", text).casefold().split())


def sort_key(source):
    """Where the source goes in the list: Cyrillic first, then by author or title.

    One author's sources go by title, and a title that starts a longer one comes first.
    """
    title = _words(source["title"])
    first = _words(bib_names(authors(source))) if source.get("author") else title
    return (0 if CYRILLIC.match(first) else 1, first, title, _words(bibliography(source)))
