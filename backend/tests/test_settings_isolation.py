"""The suite's settings never come from a developer's .env file."""

from pathlib import Path

import pytest

from app.config import Settings


def test_a_dotenv_file_in_the_working_directory_is_ignored(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A .env with an unknown key and a changed value changes nothing."""
    (tmp_path / ".env").write_text("LIBRA_APP_NAME=from-dotenv\nLIBRA_NOT_A_SETTING=x\n")
    monkeypatch.chdir(tmp_path)

    assert Settings().app_name == Settings.model_fields["app_name"].default
