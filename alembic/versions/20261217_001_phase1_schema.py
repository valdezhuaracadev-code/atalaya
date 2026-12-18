"""Phase 1 tenants, clientes and activos schema."""

from alembic import op
import sqlalchemy as sa
from geoalchemy2 import Geometry
from sqlalchemy.dialects import postgresql


revision = "20261217_001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS postgis")
    op.create_table(
        "tenants",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("nombre", sa.String(200), nullable=False),
    )
    op.create_table(
        "clientes",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("tenant_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("nombre", sa.String(200), nullable=False),
        sa.ForeignKeyConstraint(["tenant_id"], ["tenants.id"]),
        sa.UniqueConstraint("id", "tenant_id", name="uq_clientes_id_tenant"),
    )
    op.create_index("ix_clientes_tenant_id", "clientes", ["tenant_id"])
    op.create_table(
        "activos",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("tenant_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("cliente_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("nombre", sa.String(200), nullable=False),
        sa.Column("tipo", sa.String(100), nullable=False),
        sa.Column("ubicacion", Geometry("POINT", srid=4326), nullable=False),
        sa.Column("longitud", sa.Numeric(9, 6), nullable=False),
        sa.Column("latitud", sa.Numeric(9, 6), nullable=False),
        sa.Column("creado_en", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["tenant_id"], ["tenants.id"]),
        sa.ForeignKeyConstraint(
            ["cliente_id", "tenant_id"],
            ["clientes.id", "clientes.tenant_id"],
            name="fk_activos_cliente_tenant",
        ),
    )
    op.create_index("ix_activos_tenant_id", "activos", ["tenant_id"])
    op.create_index("ix_activos_cliente_id", "activos", ["cliente_id"])


def downgrade() -> None:
    op.drop_index("ix_activos_cliente_id", table_name="activos")
    op.drop_index("ix_activos_tenant_id", table_name="activos")
    op.drop_table("activos")
    op.drop_index("ix_clientes_tenant_id", table_name="clientes")
    op.drop_table("clientes")
    op.drop_table("tenants")
