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
    assert any(t.startswith("Image A.1.1. In the appendix") for t in text)


def test_a_figure_stays_on_the_page_of_its_caption(built: Path) -> None:
    body = Document(str(built)).paragraphs
    caption = next(i for i, p in enumerate(body) if p.text.startswith("Image 1.1. A figure"))

    assert body[caption - 1].paragraph_format.keep_with_next is True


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


def build_text(tmp_path: Path, body: str) -> tuple[list[str], str]:
    (tmp_path / "note.md").write_text(
        f"---\nstyle: note\nfile: n.docx\n---\n\n{body}", encoding="utf-8"
    )
    out, _ = build_docx.build(tmp_path / "note.md")
    return paragraphs(out), out


def test_a_reference_names_the_number_of_a_later_table_section_and_appendix(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    text, _ = build_text(
        tmp_path,
        "# Part\n\n## Sources {#sources}\n\n"
        "See Table [[ref:methods]], section [[ref:sources]] and Appendix [[ref:backlog]].\n\n"
        "[[TABLE: Methods {#methods}]]\n| A |\n|---|\n| 1 |\n\n"
        "# Appendix: Backlog {#backlog}\n",
    )

    assert "See Table 1.1, section 1.1 and Appendix 1." in text
    assert "Methods" in text
    assert "Backlog" in text
    assert "warning" not in capsys.readouterr().out


def test_appendices_out_of_the_order_of_first_reference_are_reported(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    build_text(
        tmp_path,
        "# Part\n\nSee Appendix [[ref:b]], then Appendix [[ref:a]].\n\n"
        "# Appendix: A {#a}\n\n# Appendix: B {#b}\n",
    )

    assert "not in the order the text first refers to them" in capsys.readouterr().out


def test_an_unknown_reference_stops_the_build(tmp_path: Path) -> None:
    with pytest.raises(SystemExit, match="Unknown label"):
        build_text(tmp_path, "# Part\n\nSee [[ref:nothing]].\n")


def test_a_column_fits_its_longest_printed_word_and_the_table_fits_the_page() -> None:
    rows = [
        ["Criterion", "NotebookLM (B)", "Other"],
        [
            "Accepts files",
            "Yes [@a-very-long-citation-key-that-never-prints]",
            "x " * 200,
        ],
    ]

    widths = [w.cm for w in build_docx.NoteBuilder.column_widths(None, rows, 3)]

    assert sum(widths) == pytest.approx(build_docx.TEXT_WIDTH_CM)
    assert widths[1] >= build_docx.word_cm("NotebookLM", bold=True)
    assert widths[1] < 4


def test_a_header_word_stays_whole_when_the_body_words_cannot_all_fit() -> None:
    rows = [
        ["MoSCoW", "Story", "Criteria"],
        ["Must", "experiment-protocol-v1-" * 3, "x-" * 60],
    ]

    widths = [w.cm for w in build_docx.NoteBuilder.column_widths(None, rows, 3)]

    assert sum(widths) == pytest.approx(build_docx.TEXT_WIDTH_CM)
    assert widths[0] >= build_docx.word_cm("MoSCoW", bold=True)


def test_a_wide_letter_counts_more_than_a_narrow_one_and_a_hyphen_may_break() -> None:
    assert build_docx.word_cm("MMMM") > 2 * build_docx.word_cm("iiii")
    assert build_docx.word_cm("Ab", bold=True) > build_docx.word_cm("Ab")
    assert build_docx.words("Calibre-Web (A)") == ["Calibre-", "Web", "(A)"]
    assert build_docx.words("US-1.1 and NFR-01") == ["US-1.1", "and", "NFR-01"]


def test_the_declaration_fills_the_form_with_the_name_and_title_of_the_front_matter(
    tmp_path: Path,
) -> None:
    (tmp_path / "note.md").write_text(
        "---\nstyle: note\nauthor: Ann Lee\ntitle: A Title\nfile: n.docx\n---\n\n[[DECLARATION]]\n",
        encoding="utf-8",
    )
    out, _ = build_docx.build(tmp_path / "note.md")
    body = [p for p in Document(str(out)).paragraphs if p.text.strip()]
    text = [p.text for p in body]
    start = text.index(build_docx.DECLARATION_TITLE)

    assert text[start + 1 : start + 5] == [
        "Ann Lee",
        "(name of the author)",
        "A Title",
        "(title of the final project in English)",
    ]
    assert text[start + 5].startswith("I confirm that this bachelor project is the result")
    assert text[start + 6 : start + 8] == ["Ann Lee", "(author’s signature)"]
    assert body[start].paragraph_format.page_break_before
    assert not body[start].style.name.startswith("Heading")
    assert body[start + 1]._p.find(f"{W}pPr/{W}pBdr/{W}bottom") is not None


def test_a_short_table_stays_on_one_page_and_a_long_one_may_break(tmp_path: Path) -> None:
    def rows(n: int) -> str:
        return "| A |\n|---|\n" + "".join(f"| {i} |\n" for i in range(n))

    long = build_docx.SHORT_TABLE_ROWS + 1
    _, out = build_text(tmp_path, f"# Part\n\n{rows(3)}\nText.\n\n{rows(long)}")
    short_table, long_table = Document(str(out)).tables

    def kept(table) -> list[bool]:
        return [bool(row.cells[0].paragraphs[0].paragraph_format.keep_with_next) for row in table.rows]

    assert kept(short_table) == [True, True, True, False]
    assert not any(kept(long_table))


def test_an_appendix_label_stays_on_the_page_of_its_title(built: Path) -> None:
    body = Document(str(built)).paragraphs
    label = next(p for p in body if p.text == "APPENDIX 1")

    assert label.paragraph_format.page_break_before
    assert label.paragraph_format.keep_with_next is True
