"""Register the imported study-area boundary and align spatial indexes."""

from pathlib import Path

from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade():
    sql = Path(__file__).with_suffix(".sql").read_text(encoding="utf-8")
    op.execute(sql.strip())


def downgrade():
    raise RuntimeError(
        "Revision 0003 is irreversible because these tables may contain imported GIS data."
    )
