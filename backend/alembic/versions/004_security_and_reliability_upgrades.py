"""Security upgrades and reliability indexes

Revision ID: 004_sec_rel_upgrades
Revises: 21ec014fe157
Create Date: 2026-11-03 12:00:00.000000

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '004_sec_rel_upgrades'
down_revision: Union[str, None] = '21ec014fe157'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Revoked tokens table for JWT logout & revocation
    op.create_table(
        'revoked_tokens',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('jti', sa.String(length=36), nullable=False),
        sa.Column('revoked_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('expires_at', sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_revoked_tokens_jti', 'revoked_tokens', ['jti'], unique=True)

    # 2. Audit log hash chaining columns
    op.add_column('audit_logs', sa.Column('prev_hash', sa.String(length=64), nullable=True))
    op.add_column('audit_logs', sa.Column('entry_hash', sa.String(length=64), nullable=True))
    op.create_index('ix_audit_logs_timestamp', 'audit_logs', ['timestamp'])

    # 3. DB Performance indexes for hot queries
    op.create_index('ix_alerts_status', 'alerts', ['status'])
    op.create_index('ix_alerts_severity', 'alerts', ['severity'])
    op.create_index('ix_alerts_created_at', 'alerts', ['created_at'])
    op.create_index('ix_alerts_risk_score', 'alerts', ['risk_score'])

    op.create_index('ix_risk_scores_entity_id', 'risk_scores', ['entity_id'])
    op.create_index('ix_risk_scores_calculated_at', 'risk_scores', ['calculated_at'])

    op.create_index('ix_entities_risk_score', 'entities', ['risk_score'])
    op.create_index('ix_entities_last_seen', 'entities', ['last_seen'])


def downgrade() -> None:
    op.drop_index('ix_entities_last_seen', table_name='entities')
    op.drop_index('ix_entities_risk_score', table_name='entities')

    op.drop_index('ix_risk_scores_calculated_at', table_name='risk_scores')
    op.drop_index('ix_risk_scores_entity_id', table_name='risk_scores')

    op.drop_index('ix_alerts_risk_score', table_name='alerts')
    op.drop_index('ix_alerts_created_at', table_name='alerts')
    op.drop_index('ix_alerts_severity', table_name='alerts')
    op.drop_index('ix_alerts_status', table_name='alerts')

    op.drop_index('ix_audit_logs_timestamp', table_name='audit_logs')
    op.drop_column('audit_logs', 'entry_hash')
    op.drop_column('audit_logs', 'prev_hash')

    op.drop_index('ix_revoked_tokens_jti', table_name='revoked_tokens')
    op.drop_table('revoked_tokens')
