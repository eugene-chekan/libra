"""Administrative commands."""

import argparse
import getpass
import os
import sys

from sqlmodel import Session, col, delete, select

from app import instance_settings
from app.auth import get_user_by_username, hash_password, normalise_username
from app.db import get_engine, run_migrations
from app.models import User, UserSession


def _read_password(username: str) -> str:
    """Take the password from the environment, or prompt for it."""
    from_env = os.environ.get("LIBRA_ADMIN_PASSWORD")
    if from_env:
        return from_env

    print(f"Creating the first account: {username!r}.")
    password = _prompt_twice(f"Choose a password for {username!r}: ")
    if password is None:
        raise SystemExit(1)
    return password


def _prompt_twice(prompt: str) -> str | None:
    """A password typed the same way twice, or None, with the reason on standard error."""
    password = getpass.getpass(prompt)
    if password != getpass.getpass("Confirm password: "):
        print("Passwords do not match.", file=sys.stderr)
        return None
    return password


def create_admin(username: str, *, if_missing: bool = False) -> int:
    username = normalise_username(username)
    if not username:
        print("Username must not be empty.", file=sys.stderr)
        return 1

    # The database may not exist yet — this is plausibly the first command
    # ever run against a fresh install.
    run_migrations()

    with Session(get_engine()) as session:
        # `--if-missing` asks "does this installation have anybody yet?", not
        # "does this name exist?". A start script runs on every boot, and the
        # per-name check would happily add a second admin the first time
        # someone ran it with a different username.
        if if_missing and session.exec(select(User)).first():
            print("An account already exists; leaving accounts alone.")
            return 0

        if session.exec(select(User).where(User.username == username)).first():
            print(f"User {username!r} already exists.", file=sys.stderr)
            return 1

        password = _read_password(username)
        if not password:
            print("Password must not be empty.", file=sys.stderr)
            return 1

        session.add(
            User(
                username=username,
                password_hash=hash_password(password),
                is_admin=True,
            )
        )
        session.commit()

    print(f"Created admin user {username!r}.")
    return 0


def reset_password(username: str) -> int:
    """Set a new password for an account, and sign it out everywhere."""
    username = normalise_username(username)
    run_migrations()

    with Session(get_engine()) as session:
        user = get_user_by_username(session, username)
        if user is None:
            print(f"There is no account {username!r}.", file=sys.stderr)
            return 1

        if sys.stdin.isatty():
            password = _prompt_twice(f"New password for {username!r}: ")
        else:
            password = sys.stdin.readline().rstrip("\r\n")
        if password is None:
            return 1
        if not password:
            print("Password must not be empty.", file=sys.stderr)
            return 1

        user.password_hash = hash_password(password)
        session.add(user)
        session.exec(delete(UserSession).where(col(UserSession.user_id) == user.id))
        session.commit()

    print(f"The password of {username!r} is changed, and the account is signed out everywhere.")
    return 0


def _read_secret(key: str) -> str:
    """A secret from a hidden prompt, or from standard input when it is not a terminal."""
    if sys.stdin.isatty():
        return getpass.getpass(f"New value for {key} (hidden; empty removes it): ")
    return sys.stdin.readline().strip()


def _parse(key: str, text: str) -> object:
    if isinstance(instance_settings.DEFAULTS[key], bool):
        lowered = text.strip().lower()
        if lowered not in ("true", "false"):
            raise instance_settings.SettingError(f"{key} takes true or false")
        return lowered == "true"
    if not text.strip() and instance_settings.DEFAULTS[key] is None:
        # Not set: a mail field then takes its LIBRA_ value again.
        return None
    return text


def settings_command(key: str | None, value: str | None) -> int:
    """Show the settings, or set one; a secret is never taken from the command line."""
    run_migrations()
    try:
        with Session(get_engine()) as session:
            instance_settings.seed_defaults(session)
            if key is None:
                current = instance_settings.load(session)
                for name, shown in current.model_dump().items():
                    if name in instance_settings.SECRETS:
                        shown = "set" if shown is not None else "not set"
                    print(f"{name} = {shown}")
                return 0
            if key in instance_settings.SECRETS:
                if value is not None:
                    raise instance_settings.SettingError(
                        f"{key} is a secret: run the command without a value, so it is not "
                        "kept in the shell history"
                    )
                value = _read_secret(key)
            elif value is None:
                raise instance_settings.SettingError(f"give a value for {key}")
            else:
                value = _parse(key, value)
            instance_settings.update(session, {key: value})
    except instance_settings.SettingError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    print(f"{key} is changed.")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="app.cli", description=__doc__)
    subcommands = parser.add_subparsers(dest="command", required=True)

    admin = subcommands.add_parser("create-admin", help="Create an admin user")
    admin.add_argument("--username", required=True)
    admin.add_argument(
        "--if-missing",
        action="store_true",
        help="Do nothing (and succeed) if the installation already has any user",
    )

    reset = subcommands.add_parser(
        "reset-password", help="Set a new password for an account; it is asked for"
    )
    reset.add_argument("--username", required=True)

    settings = subcommands.add_parser(
        "settings", help="Show the instance settings, or set one (an admin's job)"
    )
    settings_commands = settings.add_subparsers(dest="settings_command", required=True)
    settings_commands.add_parser(
        "show", help="Show every setting; a secret shows only if it is set"
    )
    setter = settings_commands.add_parser(
        "set", help="Set one setting; a secret is asked for, never taken as an argument"
    )
    setter.add_argument("key", choices=sorted(instance_settings.DEFAULTS))
    setter.add_argument("value", nargs="?")

    args = parser.parse_args(argv)
    if args.command == "create-admin":
        return create_admin(args.username, if_missing=args.if_missing)
    if args.command == "reset-password":
        return reset_password(args.username)
    if args.command == "settings" and args.settings_command == "show":
        return settings_command(None, None)
    if args.command == "settings" and args.settings_command == "set":
        return settings_command(args.key, args.value)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
