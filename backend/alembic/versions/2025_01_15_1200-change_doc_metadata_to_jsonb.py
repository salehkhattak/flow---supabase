"""change doc_metadata to jsonb

Revision ID: change_doc_metadata_to_jsonb
Revises: bfa6d7a6d839
Create Date: 2025-01-15 12:00:00.000000

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = 'change_doc_metadata_to_jsonb'
down_revision = 'bfa6d7a6d839'
branch_labels = None
depends_on = None


def upgrade():
    # Alter the doc_metadata column from JSON to JSONB
    op.alter_column('documents', 'doc_metadata',
                    existing_type=sa.JSON(),
                    type_=postgresql.JSONB(),
                    existing_nullable=True,
                    existing_server_default=sa.text("'{}'::json"))


def downgrade():
    # Revert the doc_metadata column from JSONB to JSON
    op.alter_column('documents', 'doc_metadata',
                    existing_type=postgresql.JSONB(),
                    type_=sa.JSON(),
                    existing_nullable=True,
                    existing_server_default=sa.text("'{}'::json"))
