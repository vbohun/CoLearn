"""Add profile_picture to User model

Revision ID: 955170739176
Revises: 75ad824dd320
Create Date: 2025-02-21 10:42:53.466400

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '955170739176'
down_revision = '75ad824dd320'
branch_labels = None
depends_on = None

def upgrade():
    with op.batch_alter_table('users', schema=None) as batch_op:
        batch_op.alter_column('role', nullable=False)

def downgrade():
    with op.batch_alter_table('users', schema=None) as batch_op:
        batch_op.alter_column('role', nullable=True)

    # ### end Alembic commands ###
