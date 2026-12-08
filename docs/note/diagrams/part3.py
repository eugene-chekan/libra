"""Draw the three new diagrams of part 3 of the note as SVG files.

Run from the repository root, then convert each SVG to PNG with ImageMagick:

    python docs/note/diagrams/part3.py
    magick -density 150 docs/note/diagrams/architecture.svg docs/note/diagrams/architecture.png
    magick -density 150 docs/note/diagrams/sequence-question.svg docs/note/diagrams/sequence-question.png
    magick -density 150 docs/note/diagrams/deployment.svg docs/note/diagrams/deployment.png

`architecture.svg` is the parts of the server and the client, in one container.
`sequence-question.svg` is a question to the Librarian, as `app/librarian.py` on `dev` answers it.
`deployment.svg` is where the code goes after a push: CI, the images, Railway, a home computer.
"""

from pathlib import Path
from xml.sax.saxutils import escape

HERE = Path(__file__).parent
FONT = "Arial"
INK = "#1f2937"

BLUE = ("#eff6ff", "#1d4ed8")
GREEN = ("#f0fdf4", "#15803d")
AMBER = ("#fffbeb", "#b45309")
VIOLET = ("#faf5ff", "#7e22ce")
GREY = ("#f9fafb", "#4b5563")
WHITE = ("#ffffff", "#4b5563")


class Svg:
    """A drawing, written as SVG elements in order."""

    def __init__(self, width, height):
        """Start an empty drawing.

        Args:
            width: Width in SVG units.
            height: Height in SVG units.
        """
        self.width, self.height, self.parts = width, height, []

    def rect(self, x, y, w, h, colours, dashed=False, width=2):
        """A box with rounded corners."""
        fill, stroke = colours
        dash = ' stroke-dasharray="8 6"' if dashed else ""
        self.parts.append(
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="{fill}" '
            f'stroke="{stroke}" stroke-width="{width}"{dash}/>'
        )

    def text(self, x, y, s, size=18, anchor="middle", weight="normal", style="normal"):
        """One line of text, with `y` its baseline."""
        self.parts.append(
            f'<text x="{x}" y="{y}" font-family="{FONT}" font-size="{size}" '
            f'text-anchor="{anchor}" font-weight="{weight}" font-style="{style}" '
            f'fill="{INK}">{escape(s)}</text>'
        )

    def box(self, x, y, w, h, lines, colours=WHITE, size=18, dashed=False):
        """A box with its lines centred in it; the first line is bold."""
        self.rect(x, y, w, h, colours, dashed)
        gap = size * 1.3
        top = y + h / 2 - gap * (len(lines) - 1) / 2 + size * 0.35
        for i, line in enumerate(lines):
            self.text(x + w / 2, top + i * gap, line, size, weight="bold" if i == 0 else "normal")

    def group(self, x, y, w, h, title, colours, dashed=False):
        """A large box with its title at the top left."""
        self.rect(x, y, w, h, colours, dashed)
        self.text(x + 14, y + 28, title, 21, anchor="start", weight="bold")

    def arrow(self, points, dashed=False, both=False, label=None, at=None):
        """A line through the points, with an arrow head at the end, and at the start if both."""
        dash = ' stroke-dasharray="8 6"' if dashed else ""
        path = " ".join(f"{x},{y}" for x, y in points)
        self.parts.append(
            f'<polyline points="{path}" fill="none" stroke="{INK}" stroke-width="2"{dash}/>'
        )
        self.head(points[-1], points[-2])
        if both:
            self.head(points[0], points[1])
        if label:
            for i, line in enumerate(label):
                self.text(at[0], at[1] + i * 20, line, 16, style="italic")

    def head(self, tip, before):
        """A filled arrow head at `tip`, pointing away from `before`."""
        (x, y), (bx, by) = tip, before
        length = ((x - bx) ** 2 + (y - by) ** 2) ** 0.5
        ux, uy = (x - bx) / length, (y - by) / length
        back, side = 14, 6
        points = [
            (x, y),
            (x - ux * back - uy * side, y - uy * back + ux * side),
            (x - ux * back + uy * side, y - uy * back - ux * side),
        ]
        path = " ".join(f"{px:.1f},{py:.1f}" for px, py in points)
        self.parts.append(f'<polygon points="{path}" fill="{INK}"/>')

    def save(self, name):
        """Write the drawing to `name` next to this script."""
        body = "\n".join(self.parts)
        (HERE / name).write_text(
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.width}" '
            f'height="{self.height}" viewBox="0 0 {self.width} {self.height}">\n'
            f'<rect width="100%" height="100%" fill="#ffffff"/>\n{body}\n</svg>\n',
            encoding="utf-8",
        )


def architecture():
    """The client in the browser, and the server's layers in one container."""
    s = Svg(1700, 760)
    s.group(20, 120, 300, 480, "Browser", BLUE)
    s.box(40, 170, 260, 110, ["Services", "LibraApi, LibrarianService,", "BookReader"], size=19)
    s.box(40, 300, 260, 80, ["Data hooks", "TanStack Query cache"], size=19)
    s.box(40, 400, 260, 80, ["Pages and components", "React, TypeScript"], size=19)
    s.box(40, 500, 260, 80, ["Librarian panel", "over any page"], size=19)
    s.arrow([(170, 400), (170, 380)])
    s.arrow([(170, 300), (170, 280)])

    s.group(440, 40, 880, 660, "Docker container · user libra, not root", GREY, dashed=True)
    s.text(454, 92, "uvicorn and FastAPI, port 8000", 17, anchor="start", style="italic")
    s.group(460, 110, 830, 130, "Presentation", BLUE)
    s.box(480, 150, 560, 70, ["app/routers/", "auth, users, books, shelves, tags, notes, librarian, …"], size=19)
    s.box(1060, 150, 210, 70, ["The built client", "HTML, JS, CSS"], size=19)
    s.group(460, 265, 830, 230, "Business logic", GREEN)
    s.box(480, 300, 170, 80, ["app/library.py", "the library's rules"], size=17)
    s.box(690, 300, 180, 80, ["app/librarian.py", "the reply"], size=17)
    s.box(910, 300, 165, 80, ["rag/", "chunks, index,", "search, RRF"], size=17)
    s.box(1105, 300, 165, 80, ["epub.py, covers.py,", "mailer.py"], size=17)
    s.box(690, 405, 385, 75, ["Indexer thread, rag/indexer.py", "embedding model, loaded only while used"], size=17)
    s.group(460, 520, 830, 130, "Data access", AMBER)
    s.box(480, 560, 390, 70, ["app/models.py, app/db.py", "SQLModel tables and sessions"], size=19)
    s.box(890, 560, 380, 70, ["app/storage.py", "the book files"], size=19)

    s.group(1390, 180, 290, 380, "Volume /app/data", AMBER)
    s.box(1410, 225, 250, 80, ["models/", "bge-base-en-v1.5"], size=19)
    s.box(1410, 330, 250, 80, ["library/", "the EPUB files"], size=19)
    s.box(1410, 435, 250, 100, ["libra.db (SQLite)", "tables, FTS5 index,", "chunk vectors"], size=19)
    s.box(1430, 620, 250, 80, ["Hugging Face", "the model, first use only"], VIOLET, size=19, dashed=True)

    s.arrow([(320, 185), (480, 185)], both=True, label=["HTTP,", "port 8000"], at=(380, 140))
    s.arrow([(638, 220), (638, 300)])
    s.arrow([(780, 220), (780, 300)])
    s.arrow([(1020, 220), (1020, 255), (1185, 255), (1185, 300)])
    s.arrow([(870, 340), (910, 340)])
    s.arrow([(990, 405), (990, 380)])
    s.arrow([(638, 380), (638, 560)])
    s.arrow([(780, 480), (780, 560)])
    s.arrow([(1185, 380), (1185, 560)])
    s.arrow([(675, 630), (675, 672), (1395, 672), (1395, 500), (1410, 500)])
    s.arrow([(1270, 595), (1345, 595), (1345, 370), (1410, 370)])
    s.arrow([(1075, 442), (1300, 442), (1300, 265), (1410, 265)])
    s.arrow([(1555, 620), (1555, 560)], dashed=True)
    s.save("architecture.svg")


SEQUENCE = ["Reader", "Librarian panel", "API, routers", "librarian.py", "Indexer", "rag.search", "SQLite"]


def sequence():
    """A question to the Librarian, from the panel to the database and back."""
    x = {name: 110 + i * 200 for i, name in enumerate(SEQUENCE)}
    size, step = 22, 52
    steps = [
        ("msg", "Reader", "Librarian panel", "type a question, send"),
        ("msg", "Librarian panel", "API, routers", "POST /api/conversations/{id}/messages"),
        ("msg", "API, routers", "SQLite", "save and commit the question"),
        ("msg", "API, routers", "librarian.py", "generate_reply(question)"),
        ("back", "API, routers", "Librarian panel", "event: searching"),
        ("msg", "librarian.py", "Indexer", "ready? the embedding model, loaded while used"),
        ("self", "librarian.py", "best cosine of the question with every chunk vector"),
        ("frame", "librarian.py", "SQLite", "[model loaded, best score ≥ 0.529]"),
        ("msg", "librarian.py", "rag.search", "search(question, bm25+dense)"),
        ("msg", "rag.search", "SQLite", "BM25 query on chunk_fts"),
        ("self", "rag.search", "cosine with every vector, then RRF", "left"),
        ("back", "rag.search", "librarian.py", "the best 3 chunks"),
        ("else", "[model loaded, best score < 0.529]"),
        ("self", "librarian.py", "no passages: “I couldn't find anything…”"),
        ("else", "[model not loaded]"),
        ("msg", "librarian.py", "rag.search", "search(question, bm25)"),
        ("end",),
        ("back", "librarian.py", "API, routers", "done “Searched 12 of 40 books · bm25+dense”, citations"),
        ("back", "API, routers", "Librarian panel", "events: status, text, one citation per passage"),
        ("msg", "API, routers", "SQLite", "save the reply, with its steps"),
        ("back", "Librarian panel", "Reader", "passages: book, chapter, excerpt"),
    ]
    height = 130 + step * len(steps)
    s = Svg(1440, height)
    for name in SEQUENCE:
        s.box(x[name] - 95, 20, 190, 60, [name], BLUE, size=21)
        s.parts.append(
            f'<line x1="{x[name]}" y1="80" x2="{x[name]}" y2="{height - 20}" stroke="#9ca3af" '
            f'stroke-width="2" stroke-dasharray="6 6"/>'
        )
    y, frame = 130, None
    for item in steps:
        kind = item[0]
        if kind in ("msg", "back"):
            a, b = x[item[1]], x[item[2]]
            s.arrow([(a, y), (b, y)], dashed=kind == "back")
            s.text((a + b) / 2, y - 9, item[3], size)
        elif kind == "self":
            a = x[item[1]]
            s.arrow([(a, y - 14), (a + 40, y - 14), (a + 40, y + 6), (a + 4, y + 6)])
            if len(item) > 3:
                s.text(a - 12, y, item[2], size, anchor="end")
            else:
                s.text(a + 52, y, item[2], size, anchor="start")
        elif kind == "frame":
            frame = (x[item[1]] - 150, x[item[2]] + 100, y - 34)
            s.text(frame[0] + 56, y - 10, item[3], size, anchor="start", style="italic")
            y -= 4
        elif kind == "else":
            s.parts.append(
                f'<line x1="{frame[0]}" y1="{y - 34}" x2="{frame[1]}" y2="{y - 34}" stroke="{INK}" '
                f'stroke-width="1.5" stroke-dasharray="8 6"/>'
            )
            s.text(frame[0] + 10, y - 10, item[1], size, anchor="start", style="italic")
            y -= 4
        elif kind == "end":
            left, right, top = frame
            s.parts.append(
                f'<rect x="{left}" y="{top}" width="{right - left}" height="{y - 34 - top}" '
                f'fill="none" stroke="{INK}" stroke-width="1.5"/>'
            )
            s.parts.append(f'<rect x="{left}" y="{top}" width="46" height="28" fill="{INK}"/>')
            s.parts.append(
                f'<text x="{left + 23}" y="{top + 20}" font-family="{FONT}" font-size="18" '
                f'text-anchor="middle" font-weight="bold" fill="#ffffff">alt</text>'
            )
            y -= 22
        y += step
    s.save("sequence-question.svg")


def deployment():
    """Where the code goes after a push: CI, the images, Railway, and a home computer."""
    s = Svg(1700, 700)
    s.group(20, 200, 300, 300, "GitHub repository", GREY)
    s.box(45, 255, 250, 85, ["main", "the product"], BLUE, size=21)
    s.box(45, 380, 250, 85, ["dev", "the diploma's work"], VIOLET, size=21)

    s.group(420, 120, 430, 440, "GitHub Actions", GREY)
    s.box(445, 170, 380, 120, ["ci.yml, on every pull request", "server, client and browser tests,", "the image build"], size=21)
    s.box(445, 310, 380, 100, ["release.yml, on main", "a new version: tag, release, image"], size=21)
    s.box(445, 430, 380, 100, ["experimental.yml, on dev", "an image after every merge"], size=21)

    s.group(950, 40, 340, 230, "GitHub Container Registry", GREY)
    s.box(975, 85, 290, 75, ["…/libra", "releases, amd64 and arm64"], BLUE, size=21)
    s.box(975, 175, 290, 75, ["…/libra-experimental", "builds of dev"], VIOLET, size=21)

    s.group(950, 320, 340, 340, "Railway", GREY)
    s.box(975, 370, 290, 90, ["production environment", "builds main"], BLUE, size=21)
    s.box(975, 480, 290, 90, ["dev environment", "builds dev, for the demo"], VIOLET, size=21)
    s.text(1120, 610, "each: a volume at /app/data", 16, style="italic")
    s.text(1120, 634, "deploys only after CI passes", 16, style="italic")

    s.group(1380, 40, 300, 230, "A home computer", AMBER)
    s.box(1400, 85, 260, 160, ["docker compose up -d", "one container,", "volume libra_data,", "port 8000"], WHITE, size=21)

    s.arrow([(320, 350), (420, 350)], label=["push,", "pull request"], at=(370, 305))
    s.arrow([(825, 360), (900, 360), (900, 122), (975, 122)])
    s.arrow([(825, 480), (920, 480), (920, 212), (975, 212)])
    s.arrow([(1290, 160), (1400, 160)], label=["pull"], at=(1345, 145))
    s.arrow([(170, 500), (170, 600), (950, 600)], label=["Railway builds backend/Dockerfile from the branch"], at=(560, 588))
    s.save("deployment.svg")


if __name__ == "__main__":
    architecture()
    sequence()
    deployment()
