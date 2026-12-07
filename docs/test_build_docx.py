"""The note's form, built from a small source: footnotes, numbering, captions, the list.

Run from the repository root:

    uv run --no-project --with pytest --with python-docx python -m pytest docs/
"""

import zipfile
from pathlib import Path

import pytest

# The pre-push hook runs every test with the backend's libraries, which have no python-docx.
pytest.importorskip("docx")

import build_docx
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from lxml import etree

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
SOURCES = """
@norris
type: book
author: Norris, Pippa
title: Democratic Phoenix: Reinventing Political Activism
place: Cambridge
publisher: Cambridge University Press
year: 2002

@bayer
type: web
author: Bayer, Mike
title: Alembic Documentation
accessed: 2026-11-15
url: https://alembic.sqlalchemy.org/

@unused
type: web
title: Never Cited
"""
NOTE = """---
style: note
title: A Title
file: note.docx
---

# Introduction {-}

Trust is not turnout [@norris, 135–137]. Again [@norris, 194]. The same page [@norris, 194].
Another [@bayer]. Back [@norris, 12]. Both [@bayer; @norris].^[My own words.]

# Analytical part

## Analogs

### Detail

## Methods

[[TABLE: The methods]]
| A | B |
|---|---|
| 1 | 2 |

[[FIGURE: missing.png | A figure]]

# Abstract {.unlisted}

# References {-}

[[REFERENCES]]

# Appendix: Backlog

[[FIGURE: missing.png | In the appendix]]
"""


@pytest.fixture(name="built", scope="module")
def built_fixture(tmp_path_factory: pytest.TempPathFactory) -> Path:
    folder = tmp_path_factory.mktemp("note")
    (folder / "references.md").write_text(SOURCES, encoding="utf-8")
    (folder / "note.md").write_text(NOTE, encoding="utf-8")
    out, _ = build_docx.build(folder / "note.md")
    return out


def footnotes(path: Path) -> list[str]:
    root = etree.fromstring(zipfile.ZipFile(path).read("word/footnotes.xml"))
    notes = root.findall(f"{W}footnote")
    return ["".join(n.itertext()).strip() for n in notes if n.get(f"{W}type") is None]


def paragraphs(path: Path) -> list[str]:
    return [p.text for p in Document(str(path)).paragraphs if p.text.strip()]


def test_the_first_note_is_full_a_repeat_is_ibid_and_a_later_one_is_short(
    built: Path,
) -> None:
    assert footnotes(built) == [
        (
            "Pippa Norris, Democratic Phoenix: Reinventing Political Activism "
            "(Cambridge: Cambridge University Press, 2002), 135–137."
        ),
        "Ibid., 194.",
        "Ibid.",
        "Mike Bayer, “Alembic Documentation,” accessed November 15, 2026, https://alembic.sqlalchemy.org/.",
        "Norris, Democratic Phoenix, 12.",
        "Bayer, “Alembic Documentation”; Norris, Democratic Phoenix.",
        "My own words.",
    ]


def test_a_note_follows_the_punctuation_with_no_space_before_it(built: Path) -> None:
    body = zipfile.ZipFile(built).read("word/document.xml").decode()

    assert "Trust is not turnout.<" in body
    assert "turnout ." not in body


def test_parts_are_numbered_in_capitals_and_unnumbered_ones_are_not(
    built: Path,
) -> None:
    text = paragraphs(built)

    assert "INTRODUCTION" in text
    assert "1. ANALYTICAL PART" in text
    assert ["1.1. Analogs", "1.1.1. Detail", "1.2. Methods"] == [
        t for t in text if t.startswith("1.") and not t.startswith("1. ")
    ]
    assert "ABSTRACT" in text


def test_an_unlisted_heading_is_left_out_of_contents(built: Path) -> None:
    styles = {p.text: p.style.name for p in Document(str(built)).paragraphs}

    assert styles["ABSTRACT"] == "Normal"
    assert styles["REFERENCES"] == "Heading 1"


def test_captions_are_numbered_within_the_part_and_the_appendix(built: Path) -> None:
    text = paragraphs(built)

    assert "Table 1.1" in text
    assert "The methods" in text
    assert any(t.startswith("Image 1.1. A figure") for t in text)
    assert "APPENDIX 1" in text
    assert any(t.startswith("Image П.1.1. In the appendix") for t in text)


def test_the_list_holds_the_cited_sources_in_alphabetical_order(built: Path) -> None:
    text = paragraphs(built)
    start = text.index("REFERENCES") + 1

    assert text[start].startswith("Bayer, Mike. “Alembic Documentation.”")
    assert text[start + 1].startswith("Norris, Pippa. Democratic Phoenix")
    assert not any("Never Cited" in t for t in text)


def test_the_page_number_is_in_the_header_at_the_right(built: Path) -> None:
    section = Document(str(built)).sections[0]

    assert section.header.paragraphs[0].alignment == WD_ALIGN_PARAGRAPH.RIGHT
    assert section.different_first_page_header_footer
