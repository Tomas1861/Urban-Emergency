"""Activity roles, sessions, SOP execution and review evidence."""
from alembic import op
from app.models.workspace import LoginSession, WorkspaceSetup, ActivityMember, WorkItem, WorkEvidence, Experience, PreparationReview
revision='20260918_workbench'
down_revision='20260917_preparations'
branch_labels=None
depends_on=None
TABLES=[LoginSession,WorkspaceSetup,ActivityMember,WorkItem,WorkEvidence,Experience,PreparationReview]
def upgrade():
    for model in TABLES:model.__table__.create(op.get_bind(),checkfirst=True)
def downgrade():
    for model in reversed(TABLES):model.__table__.drop(op.get_bind(),checkfirst=True)
