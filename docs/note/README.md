# Explanatory note

The explanatory note of the diploma, as one DOCX. `outline.md` is the plan:
what goes in each part, and the rules of the department's guide (`guide.txt`).

## Files

| File | What it is |
|---|---|
| `note.md` | The text. Edit this, not the DOCX. `style: note` at the top gives it the form of guide section 7 |
| `references.md` | The sources, one block of fields each. Its top explains the fields |
| `diagrams/` | The pictures. The build puts each one where `note.md` names it. `part3.py` draws three of them as SVG; its top says how to make the PNG files. The others are copied from the BA, DB and testing blocks and from the experiment on `dev` |
| `../build_docx.py` | Shared with the BA and DB blocks. Turns `note.md` into `out/Note_Chekan_Yauheni.docx` |
| `../chicago.py` | Writes each source as a full note, a short note, and a list entry, in Chicago style |

## Build

From the repository root:

```bash
uv run --no-project --with python-docx python docs/build_docx.py docs/note/note.md
```

Open the result in Word and answer **Yes** when it asks to update fields. That
fills in CONTENTS and its page numbers.

The tests of the builder and of the Chicago forms:

```bash
uv run --no-project --with pytest --with python-docx python -m pytest docs/
```

## What `note.md` understands

Everything `docs/ba/README.md` lists, and these:

- `[@key]` cites a source as a footnote. `[@key, 135–137]` cites pages.
  `[@a; @b, 12]` puts two sources in one footnote.
- The first footnote for a source is the full note. A later one is the short
  note. A footnote for the same source as the footnote just before it is
  "Ibid.", or "Ibid., 194." for another page.
- Write the citation before the period: `turnout [@norris].` The build moves
  the footnote number after the period and takes away the space.
- Write curly quotation marks, “like this”, with a period or a comma inside
  them: “moral choice under pressure.” The build does not change straight
  ones.
- `^[text]` is a footnote in your own words. Use it for an answer from an AI
  tool: the guide (appendix 5) puts those in a footnote, not in the list.
- `[[REFERENCES]]` writes the list: only the sources the text cites, sorted by
  author or title, Cyrillic first, with a 1.25 cm hanging indent.
- `# Title` is a part. It gets a number ("1. TITLE") and capitals, and starts
  a new page. `## Title` is "1.1. Title", `### Title` is "1.1.1. Title".
- `# Title {-}` is a part with no number: INTRODUCTION, CONCLUSION and the
  others of guide 7.5.
- `# Title {.unlisted}` has no number and is not in CONTENTS: the declaration,
  the abstract, the résumé.
- `# Appendix: Title` starts an appendix: "APPENDIX 1" at the top right of a
  new page, then the title.
- A figure is "Image 1.2." under it. A table has "Table 1.2" at the right and
  its title above it. The numbers count inside each part, and "A.1.2" inside
  appendix 1.
- `{#id}` names a figure, a table, a heading or an appendix, so the text can
  refer to it. Put it at the end of the caption or the appendix title, or
  with the heading's other marks: `## Functional requirements {#functional}`.
- `[[ref:id]]` writes that number and nothing else: "1.2", "A.3.1", "3". So
  write the word yourself: `Table [[ref:kpi]]`, `Appendix [[ref:backlog]]`.
  A reference may come before its label; the build runs twice to find it. An
  unknown name stops the build.
- The build warns when the appendices are not in the order the text first
  refers to them (guide 7.9). Move the appendices, not the text.
- A table's columns get widths from their printed text. Each column is at
  least as wide as its longest word, so no word breaks in the middle. If all
  of them cannot fit, the header words are kept whole first. A word may
  break only after a hyphen that a letter follows: "full-size" may break,
  "US-4.1" does not.

## The form, against guide section 7

| Rule | Guide | How the build does it |
|---|---|---|
| A4, Times New Roman 12 pt, line spacing 1.5, justified | 7.2 | Yes. Each paragraph also has a 1.25 cm first-line indent |
| Margins at least: left 25 mm, right 10 mm, top and bottom 20 mm | 7.2 | 30, 15, 20 and 20 mm |
| Tables and captions 1–2 pt smaller; footnotes 10 pt, single spacing | 7.2 | Tables and footnotes 10 pt, captions 11 pt |
| Page numbers top right, counted from the title page, not shown on it | 7.3 | Yes |
| Part headings in capitals, bold, centred, each on a new page | 7.4 | Yes |
| Subsection headings like a sentence, with the paragraph indent | 7.4 | Yes. Write them with no final period |
| Numbering "2.", "2.3.", "1.4.2." | 7.5 | Yes, counted by the build |
| "Image 1.2." under a figure; "Table 1.2" top right, title above | 7.6 | Yes |
| Appendices: "APPENDIX 1" top right, a title, numbers "П.1.2" | 7.9 | Yes, but in English: "A.1.2", for "Appendix" |
| Citations as Chicago footnotes, 16th edition, "Ibid." for a repeat | 7.7 | Yes |
| List in Chicago style, alphabetical, Cyrillic first, hanging indent 1.25 cm | 7.8 | Yes |
| Title page of appendix 1, no number on it | appendix 1 | Yes, from the header of `note.md` |

**Not done by the build.** The guide says that a figure or a table that is the
only one is not numbered (7.6). The build numbers it anyway. Check this by
hand at the end.

**Word itself was not tested.** No copy of Word was available. LibreOffice
opens the file, and shows the footnotes, the header and the list as above.
Open the first real build in Word, and check the footnotes before you send it.
