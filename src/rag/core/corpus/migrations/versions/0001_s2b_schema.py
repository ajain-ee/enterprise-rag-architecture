"""P1.S2b registry schema: documents, versions, fetch_events

Revision ID: 0001
Revises:
Create Date: 2026-12-31
"""
from __future__ import annotations

from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE documents (
            document_id VARCHAR PRIMARY KEY,
            title VARCHAR NOT NULL,
            issuer VARCHAR NOT NULL,
            filename VARCHAR NOT NULL,
            source_page_url VARCHAR NOT NULL,
            source_pdf_url VARCHAR NOT NULL,
            issue_date DATE NOT NULL,
            effective_date DATE NOT NULL,
            manifest_version VARCHAR NOT NULL,
            relation VARCHAR,
            relates_to VARCHAR,
            manifest_status VARCHAR NOT NULL,
            retrieved_on DATE NOT NULL,
            terms_note VARCHAR NOT NULL,
            synced_at TIMESTAMP NOT NULL
        )
        """
    )
    op.execute(
        """
        CREATE TABLE versions (
            document_id VARCHAR NOT NULL REFERENCES documents (document_id),
            version_no INTEGER NOT NULL,
            sha256 VARCHAR NOT NULL CHECK (length(sha256) = 64),
            size_bytes BIGINT NOT NULL,
            object_key VARCHAR NOT NULL,
            created_at TIMESTAMP NOT NULL,
            PRIMARY KEY (document_id, version_no)
        )
        """
    )
    op.execute("CREATE SEQUENCE fetch_event_seq")
    op.execute(
        """
        CREATE TABLE fetch_events (
            event_id BIGINT PRIMARY KEY DEFAULT nextval('fetch_event_seq'),
            document_id VARCHAR,
            locator VARCHAR NOT NULL,
            outcome VARCHAR NOT NULL,
            version_no INTEGER,
            sha256 VARCHAR,
            detail VARCHAR,
            occurred_at TIMESTAMP NOT NULL
        )
        """
    )


def downgrade() -> None:
    op.execute("DROP TABLE fetch_events")
    op.execute("DROP SEQUENCE fetch_event_seq")
    op.execute("DROP TABLE versions")
    op.execute("DROP TABLE documents")
