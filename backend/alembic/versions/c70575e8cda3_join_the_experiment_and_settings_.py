"""join the experiment and settings histories

Revision ID: c70575e8cda3
Revises: 17e2caa4b444, 70d6ab360ab8
Create Date: 2026-12-02 20:06:24.263281

"""

from collections.abc import Sequence

# Autogenerate renders SQLModel's string columns as
# `sqlmodel.sql.sqltypes.AutoString()` but does not add this import itself,
# so every generated migration would fail with a NameError without it.
# Unused in migrations that touch no string column; hence the noqa.
import sqlmodel  # noqa: F401

# revision identifiers, used by Alembic.
revision: str = "c70575e8cda3"
down_revision: str | Sequence[str] | None = ("17e2caa4b444", "70d6ab360ab8")
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    pass


def downgrade() -> None:
    """Downgrade schema."""
    pass
