"""Build a diploma block DOCX from its Markdown source.

Run from the repository root, with the source file as the argument:

    uv run --no-project --with python-docx python docs/build_docx.py docs/ba/ba.md
    uv run --no-project --with python-docx python docs/build_docx.py docs/db/database.md
    uv run --no-project --with python-docx python docs/build_docx.py docs/note/note.md

The script reads `references.md` and `diagrams/` from the folder of the
source, and writes to `out/` in that folder. Word asks to update fields when
it opens the file; answer Yes, so the table of contents gets its page numbers.

A source with `style: note` in its header is the explanatory note: it gets the
form of section 7 of the department's guide, and Chicago footnotes (`chicago.py`).
The blocks keep their own form and IEEE numbers.
"""

import re
import sys
from pathlib import Path

import chicago
from docx import Document
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_COLOR_INDEX
from docx.image.image import Image as DocxImage
from docx.opc.constants import CONTENT_TYPE, RELATIONSHIP_TYPE
from docx.opc.packuri import PackURI
from docx.opc.part import XmlPart
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Cm, Pt, RGBColor
from docx.text.paragraph import Paragraph

FONT = "Times New Roman"
BODY_PT = 12
TABLE_PT = 10
CODE_PT = 9
TEXT_WIDTH_CM = 16.5
TEXT_FIGURE_WIDTH_CM, TEXT_FIGURE_HEIGHT_CM = 16, 7
PAIR_WIDTH_CM = 6.8
# Of the page's 25.7 cm of text, a full-size figure leaves room for an appendix's label and
# title above it and a two-line caption below.
FULL_WIDTH_CM, FULL_HEIGHT_CM = 16, 21
# The note only: the guide's section 7.
NOTE_HEADING_PT = 14
CAPTION_PT = 11
# Rough widths of Times New Roman letters, as a share of the font size, and what bold adds.
NARROW_LETTERS, WIDE_LETTERS = set("iljtfrI.,;:!'()[]-/|"), set("mwMW")
NARROW_EM, WIDE_EM, CAPITAL_EM, OTHER_EM, BOLD = 0.3, 0.85, 0.7, 0.5, 1.05
TABLE_EM_CM = TABLE_PT * 2.54 / 72
# Both margins of a table cell, and a little more so that a word just fits.
CELL_MARGIN_CM = 0.4
INDENT_CM = 1.25
# The guide's appendix 3, from the EHU rules, with "bachelor" and "project" chosen.
DECLARATION_TITLE = "Declaration of authenticity of the bachelor project"
DECLARATION_TEXT = (
    "I confirm that this bachelor project is the result of my own original work. The project"
    " does not contain any violations listed in the “Regulation on the Independence of Written"
    " and Creative Work at the European Humanities University.” I certify that I have read this"
    " Regulation, including the consequences that may result from the discovery of violations of"
    " academic ethics by me. Also, neither the entire project nor any part of it has been"
    " submitted to any other higher education institution as a thesis, academic paper, or final"
    " project."
)
# A table of this many rows or fewer is kept on one page; a longer one may break.
SHORT_TABLE_ROWS = 15
# Where the form's lines for the name, the title and the signature start.
FORM_INDENT_CM = 7
# The guide writes "П.1.2", after "Приложение"; the note is in English, so "A" for "Appendix".
APPENDIX_PREFIX = "A."

# `[@key]`, `[@key, 135–137]` or `[@a; @b, 12]`: one or more sources, each with an optional page.
CITE = re.compile(r"\[@[\w-]+(?:,[^;\]]*)?(?:\s*;\s*@[\w-]+(?:,[^;\]]*)?)*\]")
INLINE = re.compile(
    r"(?P<note>\^\[(?P<ntext>[^\]]+)\])"
    r"|(?P<cite>" + CITE.pattern + ")"
    r"|(?P<link>\[(?P<ltext>[^\]]+)\]\([^)]+\))"
    r"|(?P<bold>\*\*(?P<btext>.+?)\*\*)"
    r"|(?P<ital>\*(?P<itext>[^*]+?)\*)"
    r"|(?P<code>`(?P<ctext>[^`]+)`)"
)


def read_front_matter(text):
    """Split the YAML-like header from the body.

    Args:
        text: the whole source file.

    Returns:
        A dict of header fields and the body text.
    """
    meta = {}
    if text.startswith("---"):
        header, body = text[3:].split("\n---", 1)
        for line in header.strip().splitlines():
            key, _, value = line.partition(":")
            meta[key.strip()] = value.strip()
        return meta, body
    return meta, text


def read_references(path):
    """Read `@key: entry` lines from a references file; a missing file gives none."""
    refs = {}
    if not path.exists():
        return refs
    for line in path.read_text(encoding="utf-8").splitlines():
        m = re.match(r"@([\w-]+):\s*(.+)", line)
        if m:
            refs[m.group(1)] = m.group(2)
    return refs


def number_citations(body, refs):
    """Number sources in the order the text first cites them.

    Args:
        body: the document body.
        refs: all known references by key.

    Returns:
        A dict from key to number.
    """
    order = {}
    for m in CITE.finditer(body):
        for key, _ in parse_cite(m.group()):
            if key not in refs:
                sys.exit(f"Unknown reference: @{key}")
            order.setdefault(key, len(order) + 1)
    for key in refs:
        if key not in order:
            print(f"warning: @{key} is never cited and is left out")
    return order


def parse_cite(text):
    """The sources of one citation, as (key, page) pairs; the page may be empty."""
    found = []
    for part in text[1:-1].split(";"):
        key, _, page = part.strip().partition(",")
        found.append((key.strip()[1:], page.strip()))
    return found


def _join_page(number, page):
    return f"{number}, {page}" if page else str(number)


def set_cell_shading(cell, fill):
    """Give a table cell a background colour."""
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    cell._tc.get_or_add_tcPr().append(shd)


def add_bottom_border(paragraph):
    """Draw a line under a paragraph, as a form's line to fill in."""
    border = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    for key, value in (("val", "single"), ("sz", "4"), ("space", "1"), ("color", "auto")):
        bottom.set(qn(f"w:{key}"), value)
    border.append(bottom)
    paragraph._p.get_or_add_pPr().append(border)


def column_widths(rows, cols):
    """Share the text width between columns by how long their text is.

    Args:
        rows: the table's cells as strings, header first.
        cols: the number of columns.

    Returns:
        One width per column, summing to TEXT_WIDTH_CM.
    """
    weights = []
    for c in range(cols):
        longest = max(len(row[c]) if c < len(row) else 0 for row in rows)
        longest_word = max((len(w) for row in rows if c < len(row) for w in row[c].split()), default=4)
        weights.append(min(max(longest, longest_word + 2, 6), 70))
    total = sum(weights)
    return [Cm(TEXT_WIDTH_CM * w / total) for w in weights]


def figure_width(path, max_width, max_height):
    """Pick a figure's width so that it fits inside a box.

    Args:
        path: the image file.
        max_width: the widest the figure may be, in cm.
        max_height: the tallest the figure may be, in cm.

    Returns:
        The width to insert the picture at.
    """
    image = DocxImage.from_file(str(path))
    return Cm(min(max_width, max_height * image.px_width / image.px_height))


def add_field(paragraph, instruction):
    """Insert a Word field, such as PAGE or TOC, into a paragraph."""
    run = paragraph.add_run()
    begin = OxmlElement("w:fldChar")
    begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = instruction
    separate = OxmlElement("w:fldChar")
    separate.set(qn("w:fldCharType"), "separate")
    placeholder = OxmlElement("w:t")
    placeholder.text = "Right-click and choose Update Field."
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    for element in (begin, instr, separate, placeholder, end):
        run._r.append(element)


class Builder:
    """Turns the Markdown subset of the diploma blocks into a Word document."""

    def __init__(self, meta, citations, refs, diagrams):
        self.meta = meta
        self.diagrams = diagrams
        self.citations = citations
        self.refs = refs
        self.doc = Document()
        self.figures = 0
        self.tables = 0
        self.pending_table_caption = None
        self.setup_styles()

    def setup_styles(self):
        """Set the page, fonts, spacing and the page numbers."""
        section = self.doc.sections[0]
        section.page_width, section.page_height = Cm(21), Cm(29.7)
        section.left_margin = Cm(3)
        section.right_margin = Cm(1.5)
        section.top_margin = section.bottom_margin = Cm(2)

        normal = self.doc.styles["Normal"]
        normal.font.name = FONT
        normal.font.size = Pt(BODY_PT)
        normal.element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
        normal.paragraph_format.line_spacing = 1.5
        normal.paragraph_format.space_after = Pt(6)

        for level, size in ((1, 16), (2, 14), (3, 12)):
            style = self.doc.styles[f"Heading {level}"]
            style.font.name = FONT
            style.font.size = Pt(size)
            style.font.bold = True
            style.font.color.rgb = RGBColor(0, 0, 0)
            style.element.rPr.rFonts.set(qn("w:asciiTheme"), "")
            style.paragraph_format.space_before = Pt(12)
            style.paragraph_format.space_after = Pt(6)

        self.page_numbers(section)
        section.different_first_page_header_footer = True

        settings = self.doc.settings.element
        update = OxmlElement("w:updateFields")
        update.set(qn("w:val"), "true")
        settings.append(update)

    def page_numbers(self, section):
        """Put the page number at the bottom, in the centre."""
        footer = section.footer.paragraphs[0]
        footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
        add_field(footer, "PAGE")

    def inline(self, paragraph, text, size=None, highlight=False, bold=False):
        """Add text with inline Markdown, citations and TODO markers."""
        i = 0
        while i < len(text):
            start = text.find("[TODO", i)
            if start == -1:
                self.plain(paragraph, text[i:], size, highlight, bold)
                return
            self.plain(paragraph, text[i:start], size, highlight, bold)
            depth, j = 0, start
            while j < len(text):
                depth += {"[": 1, "]": -1}.get(text[j], 0)
                if depth == 0:
                    break
                j += 1
            self.plain(paragraph, text[start : j + 1], size, True, bold)
            i = j + 1

    def plain(self, paragraph, text, size, highlight, bold):
        """Add text that holds no TODO marker."""
        pos = 0
        for m in INLINE.finditer(text):
            self.run(paragraph, text[pos : m.start()], size, highlight, bold)
            if m.group("note"):
                self.footnote(paragraph, m.group("ntext"))
            elif m.group("cite"):
                self.cite(paragraph, m.group("cite"), size, highlight, bold)
            elif m.group("link"):
                self.run(paragraph, m.group("ltext"), size, highlight, bold)
            elif m.group("bold"):
                self.plain(paragraph, m.group("btext"), size, highlight, True)
            elif m.group("ital"):
                self.run(paragraph, m.group("itext"), size, highlight, bold, italic=True)
            elif m.group("code"):
                self.run(paragraph, m.group("ctext"), size, highlight, bold, code=True)
            pos = m.end()
        self.run(paragraph, text[pos:], size, highlight, bold)

    def cite(self, paragraph, text, size, highlight, bold):
        """Write a citation as the sources' numbers in brackets: "[3]", "[3, 12], [5]"."""
        nums = ", ".join(
            f"[{_join_page(self.citations[key], page)}]" for key, page in parse_cite(text)
        )
        self.run(paragraph, nums, size, highlight, bold)

    def footnote(self, paragraph, text):
        """A block has no footnotes; only the note does."""
        sys.exit(f"A footnote needs `style: note` in the header: ^[{text}]")

    def run(self, paragraph, text, size, highlight, bold, italic=False, code=False):
        """Add one formatted run."""
        if not text:
            return
        run = paragraph.add_run(text)
        run.bold = bold or None
        run.italic = italic or None
        if size:
            run.font.size = Pt(size)
        if code:
            run.font.name = "Consolas"
        if highlight:
            run.font.highlight_color = WD_COLOR_INDEX.YELLOW

    def title_page(self):
        """Write the title page from the front matter."""
        m = self.meta
        for text, size, bold, space in (
            ("European Humanities University", 14, True, 0),
            (m.get("programme", ""), 12, False, 120),
            (m.get("title", ""), 18, True, 12),
            (m.get("subtitle", ""), 13, False, 100),
            (f"Author: {m.get('author', '')}", 12, False, 0),
            (f"Supervisor: {m.get('supervisor', '')}", 12, False, 0),
            (f"Project type: {m.get('type', '')}", 12, False, 160),
            (m.get("place", ""), 12, False, 0),
        ):
            p = self.doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_after = Pt(space)
            self.inline(p, text, size=size, bold=bold)

    def toc(self):
        """Write the automatic table of contents."""
        p = self.doc.add_paragraph()
        p.paragraph_format.page_break_before = True
        self.run(p, "Contents", 16, False, True)
        add_field(self.doc.add_paragraph(), r'TOC \o "1-2" \h \z \u')

    def heading(self, text, level):
        h = self.doc.add_heading(level=level)
        h.paragraph_format.page_break_before = level == 1
        self.inline(h, text)

    def paragraph(self, text):
        self.inline(self.doc.add_paragraph(), text)

    def bullet(self, text):
        p = self.doc.add_paragraph(style="List Bullet")
        self.inline(p, text)

    def numbered(self, number, text):
        p = self.doc.add_paragraph()
        p.paragraph_format.left_indent = Cm(1)
        p.paragraph_format.first_line_indent = Cm(-0.6)
        self.inline(p, f"{number}. {text}")

    def code(self, lines):
        """Write a fenced code block in a small fixed-width font."""
        for n, line in enumerate(lines):
            p = self.doc.add_paragraph()
            p.paragraph_format.line_spacing = 1.0
            p.paragraph_format.space_after = Pt(6 if n == len(lines) - 1 else 0)
            p.paragraph_format.left_indent = Cm(0.5)
            run = p.add_run(line.expandtabs(4))
            run.font.name = "Consolas"
            run.font.size = Pt(CODE_PT)

    def caption(self, text, alignment=WD_ALIGN_PARAGRAPH.LEFT):
        p = self.doc.add_paragraph()
        p.alignment = alignment
        p.paragraph_format.keep_with_next = alignment == WD_ALIGN_PARAGRAPH.LEFT
        self.inline(p, text, size=11, bold=True)

    def table_caption(self, text):
        """Write "Table 3. Title" above a table."""
        self.caption(f"Table {self.tables}. {text}")

    def figure_label(self, caption):
        """Count one more figure; give its label, such as "Figure 3.", and its caption."""
        self.figures += 1
        return f"Figure {self.figures}.", caption

    def column_widths(self, rows, cols):
        return column_widths(rows, cols)

    def table(self, rows):
        """Write a pipe table; the first row is the header."""
        if self.pending_table_caption:
            self.tables += 1
            self.table_caption(self.pending_table_caption)
            self.pending_table_caption = None
        cols = len(rows[0])
        table = self.doc.add_table(rows=len(rows), cols=cols)
        table.style = "Table Grid"
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        table.autofit = False
        widths = self.column_widths(rows, cols)
        for column, width in zip(table.columns, widths):
            column.width = width
        keep = len(rows) <= SHORT_TABLE_ROWS + 1
        for r, cells in enumerate(rows):
            for c in range(cols):
                cell = table.cell(r, c)
                cell.width = widths[c]
                p = cell.paragraphs[0]
                p.paragraph_format.line_spacing = 1.0
                p.paragraph_format.space_after = Pt(0)
                p.paragraph_format.keep_with_next = keep and r < len(rows) - 1
                self.inline(p, cells[c] if c < len(cells) else "", size=TABLE_PT, bold=r == 0)
                if r == 0:
                    set_cell_shading(cell, "D9E2F3")
        self.doc.add_paragraph()

    def figure(self, filename, caption, max_height=None):
        """Insert a diagram, or a highlighted placeholder until it exists."""
        label, caption = self.figure_label(caption)
        p = self.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.keep_with_next = True
        if caption.endswith("full size"):
            box = (FULL_WIDTH_CM, FULL_HEIGHT_CM)
        else:
            box = (TEXT_FIGURE_WIDTH_CM, max_height or TEXT_FIGURE_HEIGHT_CM)
        self.picture(p, filename, *box)
        self.caption(f"{label} {caption}", WD_ALIGN_PARAGRAPH.CENTER)

    def figure_pair(self, left, right):
        """Insert two figures side by side, each with its own caption."""
        table = self.doc.add_table(rows=2, cols=2)
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        for col, (filename, caption) in enumerate((left, right)):
            label, caption = self.figure_label(caption)
            picture = table.cell(0, col).paragraphs[0]
            picture.alignment = WD_ALIGN_PARAGRAPH.CENTER
            self.picture(picture, filename, PAIR_WIDTH_CM, FULL_HEIGHT_CM)
            text = table.cell(1, col).paragraphs[0]
            text.alignment = WD_ALIGN_PARAGRAPH.CENTER
            text.paragraph_format.line_spacing = 1.0
            self.inline(text, f"{label} {caption}", size=11, bold=True)
        self.doc.add_paragraph()

    def picture(self, paragraph, filename, max_width, max_height):
        """Add one image to a paragraph, or a highlighted placeholder until it exists."""
        path = self.diagrams / filename
        if path.exists():
            paragraph.add_run().add_picture(str(path), width=figure_width(path, max_width, max_height))
        else:
            self.run(paragraph, f"[TODO: diagram {path.as_posix()}]", None, True, False)

    def references(self):
        for key, number in sorted(self.citations.items(), key=lambda kv: kv[1]):
            p = self.doc.add_paragraph()
            p.paragraph_format.left_indent = Cm(1)
            p.paragraph_format.first_line_indent = Cm(-1)
            p.paragraph_format.line_spacing = 1.15
            self.inline(p, f"[{number}]\t{self.refs[key]}")

    def build(self, body):
        """Walk the body line by line and write each block."""
        self.title_page()
        lines = body.strip().splitlines()
        buffer, kind, number = [], None, 0

        def flush():
            nonlocal buffer, kind
            if buffer:
                text = " ".join(s.strip() for s in buffer)
                {"p": self.paragraph, "b": self.bullet}.get(kind, lambda t: self.numbered(number, t))(text)
            buffer, kind = [], None

        i = 0
        while i < len(lines):
            line = lines[i]
            stripped = line.strip()
            if not stripped:
                flush()
            elif stripped.startswith("```"):
                flush()
                end = next(j for j in range(i + 1, len(lines)) if lines[j].strip().startswith("```"))
                self.code(lines[i + 1 : end])
                i = end
            elif stripped == "[[TOC]]":
                flush()
                self.toc()
            elif stripped == "[[DECLARATION]]":
                flush()
                self.declaration()
            elif stripped == "[[REFERENCES]]":
                flush()
                self.references()
            elif m := re.match(r"\[\[TABLE:\s*(.+)\]\]$", stripped):
                flush()
                self.pending_table_caption = m.group(1)
            elif m := re.match(r"\[\[FIGURES:\s*(\S+)\s*\|\s*(.+?)\s*\|\|\s*(\S+)\s*\|\s*(.+)\]\]$", stripped):
                flush()
                self.figure_pair((m.group(1), m.group(2)), (m.group(3), m.group(4)))
            elif m := re.match(r"\[\[FIGURE:\s*(\S+)\s*\|\s*(.+?)(?:\s*\|\s*(\d+(?:\.\d+)?))?\]\]$", stripped):
                flush()
                self.figure(m.group(1), m.group(2), float(m.group(3)) if m.group(3) else None)
            elif m := re.match(r"(#{1,3}) (.+)", stripped):
                flush()
                self.heading(m.group(2), len(m.group(1)))
            elif stripped.startswith("|"):
                flush()
                rows = []
                while i < len(lines) and lines[i].strip().startswith("|"):
                    row = lines[i].strip().strip("|")
                    if not re.fullmatch(r"[\s|:-]+", row):
                        rows.append([c.strip() for c in row.split("|")])
                    i += 1
                self.table(rows)
                continue
            elif m := re.match(r"- (.+)", stripped):
                flush()
                buffer, kind = [m.group(1)], "b"
            elif m := re.match(r"(\d+)\. (.+)", stripped):
                flush()
                buffer, kind, number = [m.group(2)], "n", int(m.group(1))
            else:
                if kind is None:
                    kind = "p"
                buffer.append(stripped)
            i += 1
        flush()

# Pandoc's heading attributes: `{-}` or `{.unnumbered}` gives a heading no number, and
# `{.unlisted}` also keeps it out of CONTENTS.
ATTRIBUTES = re.compile(r"\s*\{([^}]*)\}$")
# `{#id}` at the end of a caption or an appendix heading, or among a heading's attributes,
# names it; `[[ref:id]]` in the text is then replaced by its number, such as "1.2".
LABEL = re.compile(r"\s*\{#([\w-]+)\}$")
REF = re.compile(r"\[\[ref:([\w-]+)\]\]")
FOOTNOTE = r"\^\[[^\]]+\]"
NO_SOURCE = (None, None)
# A note goes after the punctuation, with no space before it: "turnout.¹", not "turnout ¹.".
NOTE_PLACE = re.compile(r"\s*(" + CITE.pattern + "|" + FOOTNOTE + r")([.,;:!?]?)")
SPACING = '<w:pPr><w:spacing w:after="0" w:line="240" w:lineRule="auto"/></w:pPr>'
FOOTNOTES_XML = (
    f"<w:footnotes {nsdecls('w')}>"
    f'<w:footnote w:type="separator" w:id="-1"><w:p>{SPACING}<w:r><w:separator/></w:r></w:p></w:footnote>'
    f'<w:footnote w:type="continuationSeparator" w:id="0"><w:p>{SPACING}'
    "<w:r><w:continuationSeparator/></w:r></w:p></w:footnote>"
    "</w:footnotes>"
)


def word_cm(word, bold=False):
    """About how wide a word is in a table cell, in cm."""
    ems = sum(
        NARROW_EM
        if ch in NARROW_LETTERS
        else WIDE_EM
        if ch in WIDE_LETTERS
        else CAPITAL_EM
        if ch.isupper()
        else OTHER_EM
        for ch in word
    )
    return ems * (BOLD if bold else 1) * TABLE_EM_CM


def words(text):
    """The parts of a text that a line cannot break: a hyphen before a letter ends one.

    "Calibre-Web" may break after its hyphen; "US-1.1" and "NFR-01" stay whole.
    """
    return [part for word in text.split() for part in re.split(r"(?<=-)(?=[A-Za-z])", word)]


def printed(text):
    """A cell's text as it prints: no citations, no Markdown marks."""
    return re.sub(r"[`*]", "", NOTE_PLACE.sub("", text))


def split_attributes(text):
    """Split a heading's `{...}` attributes off its text.

    Returns:
        The text, whether the heading is numbered, whether CONTENTS lists it, and its
        `#id` without the "#", or None.
    """
    m = ATTRIBUTES.search(text)
    if not m:
        return text, True, True, None
    names = m.group(1).split()
    unlisted = ".unlisted" in names
    numbered = not (unlisted or "-" in names or ".unnumbered" in names)
    label = next((n[1:] for n in names if n.startswith("#")), None)
    return text[: m.start()], numbered, not unlisted, label


class NoteBuilder(Builder):
    """Builds the explanatory note: the form of the guide's section 7, with Chicago footnotes."""

    def __init__(self, meta, citations, sources, diagrams, known=None):
        # The numbers of the labels, from a first build; None while that build runs.
        self.known = known
        self.labels = {}
        self.appendix_labels = set()
        self.refs_in_order = []
        self.notes = 0
        self.cited_before = set()
        # The source and page of the note before, when it cited one source: for "Ibid.".
        self.last_single = NO_SOURCE
        self.parts = 0
        self.subsections = [0, 0]
        self.numbered_part = False
        self.appendices = 0
        self.label = ""
        self.part_figures = self.part_tables = 0
        super().__init__(meta, citations, sources, diagrams)
        self.footnotes = parse_xml(FOOTNOTES_XML)
        part = XmlPart(
            PackURI("/word/footnotes.xml"),
            CONTENT_TYPE.WML_FOOTNOTES,
            self.footnotes,
            self.doc.part.package,
        )
        self.doc.part.relate_to(part, RELATIONSHIP_TYPE.FOOTNOTES)

    def setup_styles(self):
        """The blocks' page, then the note's headings and footnote styles."""
        super().setup_styles()
        styles = self.doc.styles
        styles["Normal"].paragraph_format.space_after = Pt(0)
        for level in (1, 2, 3):
            style = styles[f"Heading {level}"]
            fmt = style.paragraph_format
            if level == 1:
                style.font.size = Pt(NOTE_HEADING_PT)
                fmt.alignment = WD_ALIGN_PARAGRAPH.CENTER
                fmt.space_before, fmt.space_after = Pt(0), Pt(12)
            else:
                style.font.size = Pt(BODY_PT)
                fmt.first_line_indent = Cm(INDENT_CM)
        text = styles.add_style("Footnote Text", WD_STYLE_TYPE.PARAGRAPH)
        text.base_style = styles["Normal"]
        text.font.size = Pt(TABLE_PT)
        text.paragraph_format.line_spacing = 1.0
        text.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        reference = styles.add_style("Footnote Reference", WD_STYLE_TYPE.CHARACTER)
        reference.font.superscript = True

    def page_numbers(self, section):
        """Put the page number at the top right."""
        header = section.header.paragraphs[0]
        header.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        add_field(header, "PAGE")

    def title_page(self):
        """Write the title page of the guide's appendix 1."""
        m = self.meta
        for text, bold, space in (
            ("EUROPEAN HUMANITIES UNIVERSITY", True, 0),
            (m.get("department", ""), False, 0),
            (m.get("programme", ""), False, 100),
            (m.get("author", "").upper(), False, 0),
            (m.get("year", ""), False, 100),
            (m.get("title", "").upper(), True, 50),
            ("BACHELOR PROJECT", True, 100),
            (f"Supervisor: {m.get('supervisor', '')}", False, 120),
            (m.get("place", ""), False, 0),
        ):
            p = self.doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_after = Pt(space)
            self.inline(p, text, bold=bold)

    def declaration(self):
        """Write the declaration of the guide's appendix 3, with the author's name on the signature line."""
        p = self.doc.add_paragraph()
        p.paragraph_format.page_break_before = True
        p.paragraph_format.space_after = Pt(24)
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        self.run(p, DECLARATION_TITLE, NOTE_HEADING_PT, False, True)
        for value, label in (
            (self.meta.get("author", ""), "(name of the author)"),
            (self.meta.get("title", ""), "(title of the final project in English)"),
        ):
            self.form_line(value, label)
        p = self.doc.add_paragraph()
        p.paragraph_format.space_before = Pt(18)
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        self.inline(p, DECLARATION_TEXT)
        self.form_line(self.meta.get("author", ""), "(author’s signature)", space_before=48)

    def form_line(self, value, label, space_before=0):
        """A filled-in line of a form, at the right, with its small label under it."""
        line = self.doc.add_paragraph()
        line.paragraph_format.left_indent = Cm(FORM_INDENT_CM)
        line.paragraph_format.space_before = Pt(space_before)
        line.paragraph_format.first_line_indent = Cm(0)
        line.alignment = WD_ALIGN_PARAGRAPH.CENTER
        self.inline(line, value)
        add_bottom_border(line)
        under = self.doc.add_paragraph()
        under.paragraph_format.left_indent = Cm(FORM_INDENT_CM)
        under.paragraph_format.first_line_indent = Cm(0)
        under.paragraph_format.space_after = Pt(12)
        under.alignment = WD_ALIGN_PARAGRAPH.CENTER
        self.run(under, label, TABLE_PT, False, False, italic=True)

    def toc(self):
        """Write CONTENTS, centred, with the automatic table of contents."""
        p = self.doc.add_paragraph()
        p.paragraph_format.page_break_before = True
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        self.run(p, "CONTENTS", NOTE_HEADING_PT, False, True)
        add_field(self.doc.add_paragraph(), r'TOC \o "1-2" \h \z \u')

    def heading(self, text, level):
        """Number a heading "2.", "2.3." or "2.3.1."; a part's heading is in capitals."""
        if level == 1 and (m := re.fullmatch(r"Appendix:\s*(.+)", text)):
            self.appendix(m.group(1))
            return
        text, numbered, listed, label = split_attributes(text)
        if level == 1:
            self.part_figures = self.part_tables = 0
            self.subsections = [0, 0]
            self.numbered_part = numbered
            self.parts += numbered
            self.label = str(self.parts) if numbered else ""
            text = f"{self.parts}. {text.upper()}" if numbered else text.upper()
            if label and numbered:
                self.labels[label] = str(self.parts)
        elif numbered and self.numbered_part:
            self.subsections[level - 2] += 1
            self.subsections[level - 1 :] = [0] * (2 - (level - 1))
            number = ".".join(map(str, [self.parts, *self.subsections[: level - 1]]))
            text = f"{number}. {text}"
            if label:
                self.labels[label] = number
        if listed:
            super().heading(text, level)
            return
        p = self.doc.add_paragraph()
        p.paragraph_format.page_break_before = level == 1
        p.paragraph_format.keep_with_next = True
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER if level == 1 else WD_ALIGN_PARAGRAPH.LEFT
        self.inline(p, text, size=NOTE_HEADING_PT if level == 1 else None, bold=True)

    def appendix(self, title):
        """Start an appendix: "APPENDIX 1" at the top right of a new page, then its title."""
        self.appendices += 1
        title, label = self.labelled(title, str(self.appendices))
        if label:
            self.appendix_labels.add(label)
        self.label = f"{APPENDIX_PREFIX}{self.appendices}"
        self.part_figures = self.part_tables = 0
        self.numbered_part = False
        p = self.doc.add_paragraph()
        p.paragraph_format.page_break_before = True
        p.paragraph_format.keep_with_next = True
        p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        self.run(p, f"APPENDIX {self.appendices}", None, False, True)
        heading = self.doc.add_heading(level=1)
        self.inline(heading, title)

    def paragraph(self, text):
        p = self.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.first_line_indent = Cm(INDENT_CM)
        self.inline(p, text)

    def bullet(self, text):
        p = self.doc.add_paragraph(style="List Bullet")
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        self.inline(p, text)

    def numbered(self, number, text):
        super().numbered(number, text)
        self.doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.JUSTIFY

    def column_widths(self, rows, cols):
        """The blocks' widths, measured on the printed text, with no word cut in two.

        A header word is never cut. A word of the body is not cut either, unless the
        longest words of all the columns together are wider than the page.
        """
        rows = [[printed(cell) for cell in row] for row in rows]
        widths = [w.cm for w in column_widths(rows, cols)]

        def widest(cells, bold):
            return max((word_cm(w, bold) for cell in cells for w in words(cell)), default=0)

        header = [widest(rows[0][c : c + 1], True) + CELL_MARGIN_CM for c in range(cols)]
        body = [widest((row[c] for row in rows[1:] if c < len(row)), False) for c in range(cols)]
        least = [max(h, b + CELL_MARGIN_CM) for h, b in zip(header, body)]
        if sum(least) >= TEXT_WIDTH_CM:
            least = header
        if sum(least) >= TEXT_WIDTH_CM:
            return [Cm(TEXT_WIDTH_CM * w / sum(least)) for w in least]
        narrow = {c for c in range(cols) if widths[c] < least[c]}
        while True:
            room = TEXT_WIDTH_CM - sum(least[c] for c in narrow)
            wide = sum(widths[c] for c in range(cols) if c not in narrow)
            fitted = [least[c] if c in narrow else widths[c] * room / wide for c in range(cols)]
            more = {c for c in range(cols) if fitted[c] < least[c]} - narrow
            if not more:
                return [Cm(w) for w in fitted]
            narrow |= more

    def number_in_part(self, n):
        """"1.2" in part 1, "A.1.2" in appendix 1, "2" outside a numbered part."""
        return f"{self.label}.{n}" if self.label else str(n)

    def labelled(self, text, number):
        """Take a `{#id}` off the end of a text, and keep its number for `[[ref:id]]`.

        Returns:
            The text without the label, and the id, or None.
        """
        m = LABEL.search(text)
        if not m:
            return text, None
        self.labels[m.group(1)] = number
        return text[: m.start()], m.group(1)

    def figure_label(self, caption):
        """Count one more figure; give its label, such as "Image 1.2.", and its caption."""
        self.figures += 1
        self.part_figures += 1
        number = self.number_in_part(self.part_figures)
        return f"Image {number}.", self.labelled(caption, number)[0]

    def table_caption(self, text):
        """Write "Table 1.2" at the right, then the table's title, both above it."""
        self.part_tables += 1
        text = self.labelled(text, self.number_in_part(self.part_tables))[0]
        for line, alignment, bold in (
            (f"Table {self.number_in_part(self.part_tables)}", WD_ALIGN_PARAGRAPH.RIGHT, False),
            (text, WD_ALIGN_PARAGRAPH.CENTER, True),
        ):
            p = self.doc.add_paragraph()
            p.alignment = alignment
            p.paragraph_format.keep_with_next = True
            self.inline(p, line, size=CAPTION_PT, bold=bold)

    def inline(self, paragraph, text, size=None, highlight=False, bold=False):
        text = REF.sub(self.resolve, NOTE_PLACE.sub(r"\2\1", text))
        super().inline(paragraph, text, size, highlight, bold)

    def resolve(self, m):
        """The number of a `[[ref:id]]`; "0" in the first build, which finds the numbers."""
        if self.known is None:
            return "0"
        key = m.group(1)
        if key not in self.known:
            sys.exit(f"Unknown label: [[ref:{key}]]")
        if key not in self.refs_in_order:
            self.refs_in_order.append(key)
        return self.known[key]

    def cite(self, paragraph, text, size, highlight, bold):
        """Write a citation as a footnote: the full note first, then short ones, or "Ibid."."""
        found = parse_cite(text)
        if len(found) == 1 and found[0][0] == self.last_single[0]:
            notes = [chicago.ibid("" if found[0][1] == self.last_single[1] else found[0][1])]
        else:
            notes = [
                (chicago.short_note if key in self.cited_before else chicago.note)(self.refs[key], page)
                for key, page in found
            ]
        self.cited_before.update(key for key, _ in found)
        self.last_single = found[0] if len(found) == 1 else NO_SOURCE
        self.add_note(paragraph, chicago.finish("; ".join(notes)))

    def footnote(self, paragraph, text):
        """Write a note in the author's own words, such as the citation of an AI's answer."""
        self.last_single = NO_SOURCE
        self.add_note(paragraph, text)

    def add_note(self, paragraph, text):
        """Put the next footnote's number in the paragraph and its text at the page foot."""
        self.notes += 1
        mark = paragraph.add_run()
        mark.style = "Footnote Reference"
        reference = OxmlElement("w:footnoteReference")
        reference.set(qn("w:id"), str(self.notes))
        mark._r.append(reference)

        note = OxmlElement("w:footnote")
        note.set(qn("w:id"), str(self.notes))
        self.footnotes.append(note)
        p = Paragraph(OxmlElement("w:p"), self.doc._body)
        note.append(p._p)
        p.style = "Footnote Text"
        number = p.add_run()
        number.style = "Footnote Reference"
        number._r.append(OxmlElement("w:footnoteRef"))
        p.add_run(" ")
        self.inline(p, text)

    def references(self):
        """Write the Chicago list: Cyrillic first, alphabetical, with a hanging indent."""
        for entry in chicago.bibliography_list(self.refs[key] for key in self.citations):
            p = self.doc.add_paragraph()
            p.paragraph_format.left_indent = Cm(INDENT_CM)
            p.paragraph_format.first_line_indent = Cm(-INDENT_CM)
            self.inline(p, entry)


def build(source):
    """Build the DOCX of one source file.

    Args:
        source: the Markdown file.

    Returns:
        The path written, and the builder, which holds the counts.
    """
    meta, body = read_front_matter(source.read_text(encoding="utf-8"))
    references = source.parent / "references.md"
    if meta.get("style") == "note":
        kind = NoteBuilder
        refs = chicago.read_sources(references.read_text(encoding="utf-8")) if references.exists() else {}
    else:
        kind, refs = Builder, read_references(references)
    citations = number_citations(body, refs)
    builder = kind(meta, citations, refs, source.parent / "diagrams")
    builder.build(body)
    if kind is NoteBuilder:
        # The first build found the number of every label; the second writes them.
        first = builder
        builder = NoteBuilder(meta, citations, refs, source.parent / "diagrams", known=first.labels)
        builder.build(body)
        order = [int(first.labels[k]) for k in builder.refs_in_order if k in first.appendix_labels]
        if order != sorted(order):
            print("warning: the appendices are not in the order the text first refers to them")
    out = source.parent / "out" / meta.get("file", f"{source.stem}.docx")
    out.parent.mkdir(exist_ok=True)
    builder.doc.save(out)
    return out, builder


def main():
    if len(sys.argv) != 2:
        sys.exit("usage: python docs/build_docx.py <source.md>")
    out, builder = build(Path(sys.argv[1]))
    notes = f", {builder.notes} footnotes" if isinstance(builder, NoteBuilder) else ""
    print(
        f"wrote {out}: {builder.figures} figures, {builder.tables} captioned tables, "
        f"{len(builder.citations)} sources{notes}"
    )


if __name__ == "__main__":
    main()
