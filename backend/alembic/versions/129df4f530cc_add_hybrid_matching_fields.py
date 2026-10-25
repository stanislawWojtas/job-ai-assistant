"""add hybrid matching fields

Revision ID: 129df4f530cc
Revises: 1b1a683938d3
Create Date: 2026-10-25 12:00:00.000000

Adds the fields required by the hybrid (NLP + LLM) matching analysis.

WARNING: this migration DELETES all rows from match_analyses, cover_letters and
interview_simulations. They are test data produced before the matching algorithm
existed, and they cannot be converted to the new score columns (the old
missing_skills text cannot be cast to a JSONB list). The downgrade deletes them
again, because the new scores cannot be mapped back to the old cosine_similarity.

cv_documents.name is added with a temporary server default so existing rows get 'CV'.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
import pgvector.sqlalchemy


# revision identifiers, used by Alembic.
revision: str = '129df4f530cc'
down_revision: Union[str, Sequence[str], None] = '1b1a683938d3'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _delete_match_analyses() -> None:
    # Children first because of foreign keys
    op.execute("DELETE FROM cover_letters")
    op.execute("DELETE FROM interview_simulations")
    op.execute("DELETE FROM match_analyses")


def upgrade() -> None:
    """Upgrade schema."""
    _delete_match_analyses()

    # cv_documents
    op.add_column('cv_documents', sa.Column('name', sa.String(length=100), nullable=False, server_default='CV'))
    op.alter_column('cv_documents', 'name', server_default=None)
    op.add_column('cv_documents', sa.Column('extracted_skills', postgresql.JSONB(astext_type=sa.Text()), nullable=True))
    op.alter_column('cv_documents', 'content_embeddings', new_column_name='embedding')

    # job_offers
    op.add_column('job_offers', sa.Column('company', sa.String(length=100), nullable=True))
    op.add_column('job_offers', sa.Column('embedding', pgvector.sqlalchemy.vector.VECTOR(dim=384), nullable=True))
    op.add_column('job_offers', sa.Column('extracted_skills', postgresql.JSONB(astext_type=sa.Text()), nullable=True))
    op.alter_column('job_offers', 'title',
               existing_type=sa.String(),
               type_=sa.String(length=100),
               existing_nullable=False)

    # match_analyses (table is empty here, so NOT NULL columns need no default)
    op.drop_column('match_analyses', 'cosine_similarity')
    op.add_column('match_analyses', sa.Column('score_semantic', sa.Float(), nullable=False))
    op.add_column('match_analyses', sa.Column('score_skill', sa.Float(), nullable=False))
    op.add_column('match_analyses', sa.Column('score_final', sa.Float(), nullable=False))
    op.add_column('match_analyses', sa.Column('matched_skills', postgresql.JSONB(astext_type=sa.Text()), server_default='[]', nullable=False))
    op.alter_column('match_analyses', 'missing_skills',
               existing_type=sa.Text(),
               type_=postgresql.JSONB(astext_type=sa.Text()),
               server_default='[]',
               existing_nullable=False,
               postgresql_using='missing_skills::jsonb')
    op.add_column('match_analyses', sa.Column('method_version', sa.String(length=20), server_default='v1', nullable=False))
    op.add_column('match_analyses', sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False))

    # skills
    op.add_column('skills', sa.Column('aliases', postgresql.JSONB(astext_type=sa.Text()), server_default='[]', nullable=False))
    op.add_column('skills', sa.Column('category', sa.String(length=50), nullable=True))
    op.alter_column('skills', 'name',
               existing_type=sa.String(),
               type_=sa.String(length=100),
               existing_nullable=False)


def downgrade() -> None:
    """Downgrade schema."""
    _delete_match_analyses()

    # skills
    op.alter_column('skills', 'name',
               existing_type=sa.String(length=100),
               type_=sa.String(),
               existing_nullable=False)
    op.drop_column('skills', 'category')
    op.drop_column('skills', 'aliases')

    # match_analyses
    op.drop_column('match_analyses', 'created_at')
    op.drop_column('match_analyses', 'method_version')
    op.alter_column('match_analyses', 'missing_skills',
               existing_type=postgresql.JSONB(astext_type=sa.Text()),
               type_=sa.Text(),
               server_default=None,
               existing_nullable=False,
               postgresql_using='missing_skills::text')
    op.drop_column('match_analyses', 'matched_skills')
    op.drop_column('match_analyses', 'score_final')
    op.drop_column('match_analyses', 'score_skill')
    op.drop_column('match_analyses', 'score_semantic')
    op.add_column('match_analyses', sa.Column('cosine_similarity', sa.Numeric(), nullable=False))

    # job_offers
    op.alter_column('job_offers', 'title',
               existing_type=sa.String(length=100),
               type_=sa.String(),
               existing_nullable=False)
    op.drop_column('job_offers', 'extracted_skills')
    op.drop_column('job_offers', 'embedding')
    op.drop_column('job_offers', 'company')

    # cv_documents
    op.alter_column('cv_documents', 'embedding', new_column_name='content_embeddings')
    op.drop_column('cv_documents', 'extracted_skills')
    op.drop_column('cv_documents', 'name')
