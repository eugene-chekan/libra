"""The Chicago forms against the examples in appendix 5 of the department's guide.

Run from the repository root:

    uv run --no-project --with pytest python -m pytest docs/test_chicago.py
"""

import chicago
import pytest

NORRIS = {
    "type": "book",
    "author": "Norris, Pippa",
    "title": "Democratic Phoenix: Reinventing Political Activism",
    "place": "Cambridge",
    "publisher": "Cambridge University Press",
    "year": "2002",
}
SALLIS = {
    "type": "book",
    "author": "Sallis, John",
    "title": "The Return of Nature: On the Beyond of Sense",
    "place": "Bloomington",
    "publisher": "Indiana University Press",
    "year": "2016",
}
EDGINTON = {
    "type": "book",
    "author": "Edginton, Beth; Montgomery, Martin",
    "title": "The Media",
    "place": "London",
    "publisher": "The British Council",
    "year": "1996",
}
SIBSANKAR = {
    "type": "article",
    "author": "Sibsankar, Jana",
    "title": "Digital Humanities in the Context of Library and Information Science",
    "container": "DESIDOC Journal of Library & Information Technology",
    "volume": "43",
    "issue": "4",
    "year": "2023",
    "pages": "282-291",
    "doi": "10.14429/djlit.43.04.19216",
}
NASA = {
    "type": "web",
    "title": "NASA Webb’s First Full-Color Images, Data Are Set to Sound",
    "container": "NASA",
    "accessed": "2024-02-27",
    "url": "https://www.nasa.gov/universe/nasa-webbs-first-full-color-images-data-are-set-to-sound/",
}


def test_the_full_note_of_a_book_matches_the_guide() -> None:
    assert chicago.note(NORRIS, "135–137") + "." == (
        "Pippa Norris, *Democratic Phoenix: Reinventing Political Activism* "
        "(Cambridge: Cambridge University Press, 2002), 135–137."
    )


def test_ibid_matches_the_guide() -> None:
    assert chicago.ibid("194") + "." == "Ibid., 194."
    assert chicago.ibid() == "Ibid."


@pytest.mark.parametrize(
    ("source", "entry"),
    [
        (
            SALLIS,
            (
                "Sallis, John. *The Return of Nature: On the Beyond of Sense*. "
                "Bloomington: Indiana University Press, 2016."
            ),
        ),
        (
            EDGINTON,
            "Edginton, Beth and Martin Montgomery. *The Media*. London: The British Council, 1996.",
        ),
        (
            SIBSANKAR,
            (
                "Sibsankar, Jana. “Digital Humanities in the Context of Library and Information "
                "Science.” *DESIDOC Journal of Library & Information Technology* 43, no. 4 "
                "(2023): 282-291. doi: 10.14429/djlit.43.04.19216."
            ),
        ),
        (
            NASA,
            (
                "“NASA Webb’s First Full-Color Images, Data Are Set to Sound.” NASA. Accessed "
                "February 27, 2024. "
                "https://www.nasa.gov/universe/nasa-webbs-first-full-color-images-data-are-set-to-sound/."
            ),
        ),
    ],
)
def test_the_bibliography_entry_matches_the_guide(source: dict, entry: str) -> None:
    assert chicago.bibliography(source) == entry


def test_a_short_note_names_the_last_name_and_the_title_before_its_colon() -> None:
    assert chicago.short_note(NORRIS, "194") == "Norris, *Democratic Phoenix*, 194"
    assert (
        chicago.short_note(SIBSANKAR)
        == "Sibsankar, “Digital Humanities in the Context of Library and Information Science”"
    )
    assert chicago.short_note({**SIBSANKAR, "short": "Digital Humanities"}, "283") == (
        "Sibsankar, “Digital Humanities,” 283"
    )


def test_a_note_shortens_four_authors_and_the_bibliography_lists_them() -> None:
    four = {
        **EDGINTON,
        "author": "Nogueira, Rodrigo; Yang, Wei; Lin, Jimmy; Cho, Kyunghyun",
    }

    assert chicago.note(four).startswith("Rodrigo Nogueira et al., ")
    assert chicago.short_note(four).startswith("Nogueira et al., ")
    assert chicago.bibliography(four).startswith(
        "Nogueira, Rodrigo, Wei Yang, Jimmy Lin, and Kyunghyun Cho. "
    )


def test_the_bibliography_shows_seven_of_more_than_ten_authors() -> None:
    eleven = {**EDGINTON, "author": "; ".join(f"Last{n}, First{n}" for n in range(11))}

    entry = chicago.bibliography(eleven)

    assert entry.startswith("Last0, First0, First1 Last1, ")
    assert "First6 Last6, et al. *The Media*" in entry


def test_an_organisation_is_never_inverted() -> None:
    source = {**SALLIS, "author": "International Institute of Business Analysis"}

    assert chicago.note(source).startswith(
        "International Institute of Business Analysis, *"
    )
    assert chicago.bibliography(source).startswith(
        "International Institute of Business Analysis. *"
    )


def test_a_title_that_ends_in_a_question_mark_takes_no_comma() -> None:
    source = {**NASA, "title": "Is It Sound?"}

    assert chicago.note(source).startswith("“Is It Sound?” NASA, accessed")
    assert chicago.bibliography(source).startswith("“Is It Sound?” NASA. Accessed")


def test_the_list_puts_cyrillic_sources_first_then_sorts_by_name_or_title() -> None:
    russian = {**SALLIS, "author": "Иванов, Иван"}

    ordered = sorted([SALLIS, NASA, russian, EDGINTON], key=chicago.sort_key)

    assert ordered == [russian, EDGINTON, NASA, SALLIS]


def test_a_source_with_no_type_is_refused() -> None:
    with pytest.raises(ValueError, match="@x needs a title and a type"):
        chicago.read_sources("@x\ntitle: Something\n")


def test_sources_are_read_field_by_field_and_free_text_is_skipped() -> None:
    text = "# References\n\nSome words: here.\n\n@a\ntype: web\ntitle: A: B\n\n@b\ntype: book\ntitle: C\n"

    assert chicago.read_sources(text) == {
        "a": {"type": "web", "title": "A: B"},
        "b": {"type": "book", "title": "C"},
    }


@pytest.mark.parametrize(
    ("note", "finished"),
    [
        ("Sibsankar, “Digital Humanities”", "Sibsankar, “Digital Humanities.”"),
        ("“Is It Sound?”", "“Is It Sound?”"),
        ("Norris et al.", "Norris et al."),
        ("Norris, *Democratic Phoenix*, 194", "Norris, *Democratic Phoenix*, 194."),
    ],
)
def test_finish_puts_the_period_inside_a_closing_quotation_mark(
    note: str, finished: str
) -> None:
    assert chicago.finish(note) == finished


def test_one_author_s_sources_go_by_title_and_a_shorter_title_comes_first() -> None:
    def site(title: str) -> dict[str, str]:
        return {"type": "web", "author": "Chekan, Yauheni", "title": title, "container": "GitHub"}

    longer, shorter, later = site("libra — Architecture"), site("libra"), site("Notes")

    assert sorted([longer, later, shorter], key=chicago.sort_key) == [shorter, longer, later]


def test_a_source_with_no_author_goes_by_its_title_among_the_authors() -> None:
    regulation = {"type": "web", "title": "Regulation (EU) 2016/679"}
    ramirez = {"type": "web", "author": "Ramírez, Sebastián", "title": "FastAPI"}
    robertson = {"type": "web", "author": "Robertson, Stephen", "title": "BM25"}

    assert sorted([robertson, regulation, ramirez], key=chicago.sort_key) == [
        ramirez,
        regulation,
        robertson,
    ]


def test_a_repeated_author_becomes_a_dash_and_other_authors_stay_whole() -> None:
    def site(author: str, title: str) -> dict[str, str]:
        return {"type": "web", "author": author, "title": title}

    entries = chicago.bibliography_list(
        [
            site("Goyal, Kovid", "calibre"),
            site("Goyal, Kovid; Lee, Ann", "Plugins"),
            site("Goyal, Kovid", "What’s New"),
            {"type": "web", "title": "No Author"},
            {"type": "web", "title": "Nobody Either"},
        ]
    )

    assert entries == [
        "Goyal, Kovid. “calibre.”",
        f"{chicago.REPEATED_AUTHOR}. “What’s New.”",
        "Goyal, Kovid and Ann Lee. “Plugins.”",
        "“No Author.”",
        "“Nobody Either.”",
    ]
