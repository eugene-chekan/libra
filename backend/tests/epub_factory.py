"""Builds minimal but spec-valid EPUB files for tests.

Generating them here rather than committing binary fixtures keeps the
malformed variants (bad mimetype, missing container, no metadata) readable and
easy to extend — each one is a keyword argument away from the happy path.
"""

import zipfile
from dataclasses import dataclass
from pathlib import Path

CONTAINER_XML = """<?xml version="1.0" encoding="UTF-8"?>
<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">
  <rootfiles>
    <rootfile full-path="{opf_path}" media-type="application/oebps-package+xml"/>
  </rootfiles>
</container>
"""

# xmlns:opf is bound even though the default namespace already covers the
# elements: OPF 2 fixtures need the `opf:event` *attribute*, and without the
# binding those files are not well-formed. They would then be rejected by the
# XML guard rather than by the logic under test — a green test proving the
# wrong thing.
OPF_TEMPLATE = """<?xml version="1.0" encoding="UTF-8"?>
<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="bookid">
  <metadata xmlns:dc="http://purl.org/dc/elements/1.1/"
            xmlns:opf="http://www.idpf.org/2007/opf">
{metadata}
  </metadata>
  <manifest>
    <item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>
{manifest_extra}
  </manifest>
  <spine>
{spine}
  </spine>
</package>
"""

CHAPTER_TEMPLATE = """<?xml version="1.0" encoding="utf-8"?>
<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops">
<head><title>{name}</title></head>
<body{body_type}>
{body}
</body>
</html>
"""

NAV_TEMPLATE = """<?xml version="1.0" encoding="utf-8"?>
<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops">
<head><title>Table of Contents</title></head>
<body epub:type="frontmatter">
<nav epub:type="toc"><h2>Table of Contents</h2><ol>
{entries}
</ol></nav>
</body>
</html>
"""

# The nav every book had before chapters existed. Kept as the default so the
# metadata tests keep building exactly the files they always did.
EMPTY_NAV = "<html><body><nav/></body></html>"


@dataclass
class Chapter:
    """One spine item, written to `text/<name>` beside the OPF."""

    name: str
    # The inner XHTML of <body>.
    body: str = ""
    # The <body>'s epub:type. None writes no attribute, as in books not from Standard Ebooks.
    epub_type: str | None = "bodymatter"
    # The table-of-contents text. None leaves the file out of the nav.
    title: str | None = None
    # The manifest href, when a test needs an escaped or hostile one.
    href: str | None = None
    # The whole file instead of the template, for malformed variants.
    raw: str | None = None


def _metadata_block(
    titles: list[str],
    creators: list[str],
    language: str | None,
    publisher: str | None,
    published: str | None,
    modified: str | None,
    description: str | None,
    identifiers: list[str],
    subjects: list[str],
    pages: str | None,
    extra_meta: list[str],
) -> str:
    lines: list[str] = []
    lines += [f"    <dc:title>{value}</dc:title>" for value in titles]
    lines += [f"    <dc:creator>{value}</dc:creator>" for value in creators]
    if language:
        lines.append(f"    <dc:language>{language}</dc:language>")
    if publisher:
        lines.append(f"    <dc:publisher>{publisher}</dc:publisher>")
    if published:
        lines.append(f"    <dc:date>{published}</dc:date>")
    if modified:
        lines.append(f'    <meta property="dcterms:modified">{modified}</meta>')
    if description:
        lines.append(f"    <dc:description>{description}</dc:description>")
    if pages is not None:
        lines.append(f'    <meta property="schema:numberOfPages">{pages}</meta>')
    lines += [f'    <dc:identifier id="bookid">{v}</dc:identifier>' for v in identifiers]
    lines += [f"    <dc:subject>{value}</dc:subject>" for value in subjects]
    lines += [f"    {raw}" for raw in extra_meta]
    return "\n".join(lines)


def build_epub(
    path: Path,
    *,
    titles: list[str] | None = None,
    creators: list[str] | None = None,
    language: str | None = "en",
    publisher: str | None = "Ace Books",
    published: str | None = "1965-08-01",
    # The moment the file itself was last written. EPUB 3 requires it, but it
    # defaults to None so that only the tests about it have to think about it.
    modified: str | None = None,
    description: str | None = "Desert planet politics.",
    identifiers: list[str] | None = None,
    subjects: list[str] | None = None,
    # Raw text, not an int, so "four hundred" or "²" are each one keyword away
    # from the happy path. Defaults to None because real EPUBs overwhelmingly
    # do not declare a page count — which means every other test exercises the
    # "not declared" path for free.
    pages: str | None = None,
    # Arbitrary verbatim <meta>/<dc:*> lines, for the cases a named keyword
    # would not cover: opf:event, refines, EPUB 2 <meta name=.../>.
    extra_meta: list[str] | None = None,
    # None writes no cover at all — the state of plenty of real books.
    # "epub3" declares it with properties="cover-image"; "epub2" with a
    # <meta name="cover"> pointing at a manifest id. Both are common.
    cover: str | None = None,
    cover_bytes: bytes = b"\x89PNG\r\n\x1a\n fake image data",
    cover_media_type: str = "image/png",
    cover_href: str = "images/cover.png",
    opf_path: str = "OEBPS/content.opf",
    mimetype: str | None = "application/epub+zip",
    include_container: bool = True,
    include_opf: bool = True,
    opf_body: str | bytes | None = None,
    chapters: list[Chapter] | None = None,
    nav_in_spine: bool = False,
    # Raw <li> lines appended to the nav after the chapters' own entries.
    nav_extra: list[str] | None = None,
) -> Path:
    """Write an EPUB to `path`. Defaults produce a valid, fully tagged book."""
    titles = ["Dune"] if titles is None else titles
    creators = ["Frank Herbert"] if creators is None else creators
    identifiers = ["urn:isbn:9780441013593"] if identifiers is None else identifiers
    subjects = ["Science Fiction"] if subjects is None else subjects
    extra_meta = list(extra_meta or [])
    manifest_extra = ""

    if cover is not None:
        properties = ' properties="cover-image"' if cover == "epub3" else ""
        manifest_extra = (
            f'    <item id="cover-img" href="{cover_href}" '
            f'media-type="{cover_media_type}"{properties}/>'
        )
        if cover == "epub2":
            extra_meta.append('<meta name="cover" content="cover-img"/>')

    spine_refs = ['    <itemref idref="nav"/>'] if nav_in_spine else []
    nav_entries: list[str] = []
    for index, chapter in enumerate(chapters or []):
        href = chapter.href or f"text/{chapter.name}"
        manifest_extra += (
            f'\n    <item id="ch{index}" href="{href}" media-type="application/xhtml+xml"/>'
        )
        spine_refs.append(f'    <itemref idref="ch{index}"/>')
        if chapter.title is not None:
            nav_entries.append(f'<li><a href="{href}">{chapter.title}</a></li>')
    nav_entries += nav_extra or []
    nav = (
        NAV_TEMPLATE.format(entries="\n".join(nav_entries)) if chapters or nav_extra else EMPTY_NAV
    )

    path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(path, "w") as archive:
        if mimetype is not None:
            # Real EPUBs store this first and uncompressed; mirror that so the
            # fixtures stay faithful to what readers actually emit.
            archive.writestr(
                zipfile.ZipInfo("mimetype"), mimetype, compress_type=zipfile.ZIP_STORED
            )
        if include_container:
            archive.writestr("META-INF/container.xml", CONTAINER_XML.format(opf_path=opf_path))
        if include_opf:
            body = (
                opf_body
                if opf_body is not None
                else OPF_TEMPLATE.format(
                    metadata=_metadata_block(
                        titles,
                        creators,
                        language,
                        publisher,
                        published,
                        modified,
                        description,
                        identifiers,
                        subjects,
                        pages,
                        extra_meta,
                    ),
                    manifest_extra=manifest_extra,
                    spine="\n".join(spine_refs),
                )
            )
            archive.writestr(opf_path, body)
        opf_dir = opf_path.rsplit("/", 1)[0] if "/" in opf_path else ""
        prefix = f"{opf_dir}/" if opf_dir else ""
        archive.writestr(f"{prefix}nav.xhtml", nav)
        for chapter in chapters or []:
            body_type = f' epub:type="{chapter.epub_type}"' if chapter.epub_type else ""
            content = (
                chapter.raw
                if chapter.raw is not None
                else CHAPTER_TEMPLATE.format(
                    name=chapter.name, body_type=body_type, body=chapter.body
                )
            )
            archive.writestr(f"{prefix}text/{chapter.name}", content)
        if cover is not None:
            # Written where the OPF's directory says, since the manifest href
            # is relative to the OPF rather than the zip root.
            archive.writestr(f"{prefix}{cover_href}", cover_bytes)
    return path


def epub_bytes(tmp_path: Path, name: str = "book.epub", **kwargs) -> bytes:
    """Convenience wrapper returning the raw bytes, for upload requests."""
    return build_epub(tmp_path / name, **kwargs).read_bytes()
