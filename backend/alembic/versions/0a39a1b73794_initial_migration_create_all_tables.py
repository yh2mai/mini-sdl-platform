"""Initial migration - create all tables

Revision ID: 0a39a1b73794
Revises: 
Create Date: 2025-12-16 14:22:43.338396

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision: str = '0a39a1b73794'
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # Enums will be created automatically when tables are created
    
    # Create experiments table
    op.create_table(
        'experiments',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('experiment_type', sa.String(100), nullable=False, default='simulation'),
        sa.Column('parameters', postgresql.JSONB(), nullable=False),
        sa.Column('status', sa.String(20), nullable=False, default='pending'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('started_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('completed_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_by', sa.String(255), nullable=False, default='system'),
        sa.Column('version', sa.Integer(), nullable=False, default=1),
        sa.Column('experiment_metadata', postgresql.JSONB(), default={}),
    )
    
    # Create experiment_results table
    op.create_table(
        'experiment_results',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('experiment_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('input_parameter_k', sa.Numeric(10, 6), nullable=False),
        sa.Column('result_value', sa.Numeric(10, 6), nullable=False),
        sa.Column('execution_time', sa.Numeric(10, 6), nullable=False, default=0.0),
        sa.Column('result_metadata', postgresql.JSONB(), default={}),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(['experiment_id'], ['experiments.id']),
    )
    
    # Create optimization_suggestions table
    op.create_table(
        'optimization_suggestions',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('suggested_k', sa.Numeric(10, 6), nullable=False),
        sa.Column('confidence_score', sa.Numeric(5, 4), nullable=False),
        sa.Column('expected_result', sa.Numeric(10, 6), nullable=False),
        sa.Column('reasoning', sa.Text()),
        sa.Column('objective', sa.String(20), nullable=False, default='maximize'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('used_in_experiment_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.ForeignKeyConstraint(['used_in_experiment_id'], ['experiments.id']),
    )
    
    # Create workflow_runs table
    op.create_table(
        'workflow_runs',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('experiment_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('dag_id', sa.String(255), nullable=False),
        sa.Column('run_id', sa.String(255), nullable=False),
        sa.Column('status', sa.String(50), nullable=False),
        sa.Column('started_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('completed_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('logs', postgresql.JSONB(), default={}),
        sa.ForeignKeyConstraint(['experiment_id'], ['experiments.id']),
    )
    
    # Create audit_log table
    op.create_table(
        'audit_log',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('experiment_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('action', sa.String(50), nullable=False),
        sa.Column('old_values', postgresql.JSONB()),
        sa.Column('new_values', postgresql.JSONB()),
        sa.Column('changed_by', sa.String(255), nullable=False),
        sa.Column('changed_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('correlation_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.ForeignKeyConstraint(['experiment_id'], ['experiments.id']),
    )


def downgrade() -> None:
    """Downgrade schema."""
    # Drop tables in reverse order
    op.drop_table('audit_log')
    op.drop_table('workflow_runs')
    op.drop_table('optimization_suggestions')
    op.drop_table('experiment_results')
    op.drop_table('experiments')
    
    # Drop enums
    op.execute('DROP TYPE IF EXISTS optimizationobjective')
    op.execute('DROP TYPE IF EXISTS experimentstatus')
