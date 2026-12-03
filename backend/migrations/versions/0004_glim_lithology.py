"""Register the GLiM lithology polygons."""

from pathlib import Path

from alembic import op

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None


def upgrade():
    sql = Path(__file__).with_suffix(".sql").read_text(encoding="utf-8")
    op.execute(sql.strip())


def downgrade():
    raise RuntimeError(
        "Revision 0004 is irreversible because the table may contain imported GIS data."
    )
