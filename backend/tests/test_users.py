"""User administration and self-service profile edits."""

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session

from app.auth import SESSION_COOKIE, resolve_session
from app.login_throttle import MAX_FAILURES_PER_ADDRESS
from app.models import Book, Note, User, UserBookState
from app.routers.users import CURRENT_PASSWORD_MISSING, CURRENT_PASSWORD_WRONG
from tests.conftest import USER_PASSWORD


def test_admin_creates_a_user(admin_client: TestClient) -> None:
    response = admin_client.post(
        "/users", json={"username": "Newcomer", "password": "a-good-password"}
    )

    assert response.status_code == 201
    body = response.json()
    assert body["username"] == "newcomer"  # normalised on the way in
    assert body["is_admin"] is False
    assert "password_hash" not in body


def test_duplicate_usernames_are_rejected_case_insensitively(
    admin_client: TestClient, user: User
) -> None:
    response = admin_client.post("/users", json={"username": "READER", "password": "x"})

    assert response.status_code == 409


def test_empty_username_or_password_is_rejected(admin_client: TestClient) -> None:
    assert admin_client.post("/users", json={"username": "  ", "password": "x"}).status_code == 422
    assert admin_client.post("/users", json={"username": "ok", "password": ""}).status_code == 422


def test_listing_users_never_exposes_hashes(admin_client: TestClient, user: User) -> None:
    response = admin_client.get("/users")

    assert response.status_code == 200
    assert "password_hash" not in response.text


def test_a_user_can_update_their_own_kindle_address(client: TestClient, user: User) -> None:
    response = client.patch(f"/users/{user.id}", json={"kindle_email": "me@kindle.com"})

    assert response.status_code == 200
    assert response.json()["kindle_email"] == "me@kindle.com"


def test_a_user_cannot_update_somebody_else(
    client: TestClient, user: User, admin_user: User
) -> None:
    response = client.patch(f"/users/{admin_user.id}", json={"kindle_email": "mine@kindle.com"})

    assert response.status_code == 403


def test_a_user_cannot_promote_themselves(client: TestClient, user: User) -> None:
    """The obvious privilege-escalation route: patching your own row is
    allowed, so `is_admin` has to be checked separately from ownership."""
    response = client.patch(f"/users/{user.id}", json={"is_admin": True})

    assert response.status_code == 403


def test_an_admin_can_promote_someone(admin_client: TestClient, user: User) -> None:
    response = admin_client.patch(f"/users/{user.id}", json={"is_admin": True})

    assert response.status_code == 200
    assert response.json()["is_admin"] is True


def test_an_admin_cannot_demote_themselves(
    admin_client: TestClient, session: Session, admin_user: User
) -> None:
    """The same rule as self-deletion, for the same reason.

    Only an admin may clear the flag, and no admin may clear their own, so
    every request leaves at least one administrator standing. An instance
    can never be locked out of its own admin page.
    """
    response = admin_client.patch(f"/users/{admin_user.id}", json={"is_admin": False})

    assert response.status_code == 409
    session.refresh(admin_user)
    assert admin_user.is_admin is True


def test_an_admin_can_demote_another_admin(
    admin_client: TestClient, session: Session, user: User
) -> None:
    """The guard is about the caller's own row, not about the flag."""
    user.is_admin = True
    session.add(user)
    session.commit()

    response = admin_client.patch(f"/users/{user.id}", json={"is_admin": False})

    assert response.status_code == 200
    assert response.json()["is_admin"] is False


def test_an_admin_may_send_their_own_flag_back_unchanged(
    admin_client: TestClient, admin_user: User
) -> None:
    """Only `false` is refused. A form that posts every field still works."""
    response = admin_client.patch(f"/users/{admin_user.id}", json={"is_admin": True})

    assert response.status_code == 200
    assert response.json()["is_admin"] is True


NEW_PASSWORD = "a-new-password"


def _sign_in(client: TestClient, password: str, username: str = "reader") -> int:
    client.cookies.clear()
    return client.post("/auth/login", json={"username": username, "password": password}).status_code


def test_changing_a_password_takes_effect(
    client: TestClient, anon_client: TestClient, user: User
) -> None:
    response = client.patch(
        f"/users/{user.id}", json={"password": NEW_PASSWORD, "current_password": USER_PASSWORD}
    )

    assert response.status_code == 200
    assert _sign_in(anon_client, USER_PASSWORD) == 401
    assert _sign_in(anon_client, NEW_PASSWORD) == 200


@pytest.mark.parametrize(
    ("given", "detail"),
    [
        ({}, CURRENT_PASSWORD_MISSING),
        ({"current_password": ""}, CURRENT_PASSWORD_MISSING),
        ({"current_password": "a-guess"}, CURRENT_PASSWORD_WRONG),
    ],
    ids=["left out", "empty", "wrong"],
)
def test_your_own_password_needs_the_current_one(
    client: TestClient, anon_client: TestClient, user: User, given: dict, detail: str
) -> None:
    """An open session alone must not be enough to take the account over."""
    response = client.patch(f"/users/{user.id}", json={"password": NEW_PASSWORD, **given})

    assert response.status_code == 422
    assert response.json()["detail"] == detail
    assert _sign_in(anon_client, USER_PASSWORD) == 200


def test_an_admin_needs_the_current_password_for_their_own_account(
    admin_client: TestClient, admin_user: User
) -> None:
    response = admin_client.patch(f"/users/{admin_user.id}", json={"password": NEW_PASSWORD})

    assert response.status_code == 422


def test_an_admin_sets_another_password_without_knowing_it(
    admin_client: TestClient, anon_client: TestClient, user: User
) -> None:
    response = admin_client.patch(f"/users/{user.id}", json={"password": NEW_PASSWORD})

    assert response.status_code == 200
    assert _sign_in(anon_client, NEW_PASSWORD) == 200


def test_guessing_the_current_password_reaches_the_sign_in_limit(
    client: TestClient, user: User
) -> None:
    guess = {"password": NEW_PASSWORD, "current_password": "a-guess"}
    for _ in range(MAX_FAILURES_PER_ADDRESS):
        assert client.patch(f"/users/{user.id}", json=guess).status_code == 422

    response = client.patch(
        f"/users/{user.id}", json={"password": NEW_PASSWORD, "current_password": USER_PASSWORD}
    )

    assert response.status_code == 429
    assert "retry-after" in response.headers


def test_a_new_password_signs_out_every_other_device(
    anon_client: TestClient, session: Session, user: User, other_user: User
) -> None:
    def signed_in_as(username: str) -> str:
        assert _sign_in(anon_client, USER_PASSWORD, username) == 200
        return anon_client.cookies[SESSION_COOKIE]

    phone, stranger, laptop = map(signed_in_as, ["reader", "roommate", "reader"])

    response = anon_client.patch(
        f"/users/{user.id}", json={"password": NEW_PASSWORD, "current_password": USER_PASSWORD}
    )

    assert response.status_code == 200
    assert resolve_session(session, laptop) == user
    assert resolve_session(session, phone) is None
    assert resolve_session(session, stranger) == other_user


def test_a_password_an_admin_sets_signs_the_reader_out(
    admin_client: TestClient, anon_client: TestClient, user: User
) -> None:
    assert _sign_in(anon_client, USER_PASSWORD) == 200

    admin_client.patch(f"/users/{user.id}", json={"password": NEW_PASSWORD})

    assert anon_client.get("/auth/me").status_code == 401


def test_a_change_that_is_not_a_password_signs_nobody_out(
    client: TestClient, anon_client: TestClient, user: User
) -> None:
    assert _sign_in(anon_client, USER_PASSWORD) == 200

    client.patch(f"/users/{user.id}", json={"kindle_email": "me@kindle.com"})

    assert anon_client.get("/auth/me").status_code == 200


def test_reading_numbers_count_only_the_callers_own(
    client: TestClient, session: Session, user: User, other_user: User
) -> None:
    books = [Book(title=t, author="A", format="epub", file_path=f"{t}.epub") for t in "abcd"]
    session.add_all(books)
    session.flush()
    done, half, untouched, theirs = (book.id for book in books)
    session.add_all(
        [
            UserBookState(user_id=user.id, book_id=done, progress=1.0),
            UserBookState(user_id=user.id, book_id=half, progress=0.4),
            UserBookState(user_id=user.id, book_id=untouched, rating=5),
            UserBookState(user_id=other_user.id, book_id=theirs, progress=1.0),
            Note(user_id=user.id, book_id=done, text="mine"),
            Note(user_id=user.id, book_id=theirs, text="mine too"),
            Note(user_id=other_user.id, book_id=done, text="theirs"),
        ]
    )
    session.commit()

    response = client.get("/users/me/reading")

    assert response.status_code == 200
    assert response.json() == {"finished": 1, "reading": 1, "notes": 2}


def test_reading_numbers_start_at_zero(client: TestClient) -> None:
    assert client.get("/users/me/reading").json() == {"finished": 0, "reading": 0, "notes": 0}


def test_patching_an_unknown_user_returns_404(admin_client: TestClient) -> None:
    assert (
        admin_client.patch("/users/999", json={"kindle_email": "x@kindle.com"}).status_code == 404
    )


@pytest.mark.parametrize(
    "address", ["not-an-address", "me@kindle", "@kindle.com", "two words@kindle.com"]
)
def test_a_kindle_address_that_is_not_an_address_is_refused(
    client: TestClient, user: User, address: str
) -> None:
    client.patch(f"/users/{user.id}", json={"kindle_email": "me@kindle.com"})

    response = client.patch(f"/users/{user.id}", json={"kindle_email": address})

    assert response.status_code == 422
    assert client.get("/auth/me").json()["kindle_email"] == "me@kindle.com"


def test_a_kindle_address_is_trimmed(client: TestClient, user: User) -> None:
    response = client.patch(f"/users/{user.id}", json={"kindle_email": "  me@kindle.com  "})

    assert response.json()["kindle_email"] == "me@kindle.com"


def test_an_empty_kindle_address_removes_it(client: TestClient, user: User) -> None:
    client.patch(f"/users/{user.id}", json={"kindle_email": "me@kindle.com"})

    response = client.patch(f"/users/{user.id}", json={"kindle_email": ""})

    assert response.json()["kindle_email"] is None


def test_a_new_account_with_a_bad_kindle_address_is_refused(admin_client: TestClient) -> None:
    response = admin_client.post(
        "/users", json={"username": "newbie", "password": "pw", "kindle_email": "nope"}
    )

    assert response.status_code == 422
