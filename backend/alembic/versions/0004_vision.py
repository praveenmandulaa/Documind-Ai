from alembic import op
revision='0004'
down_revision='0003'
def upgrade():
    op.execute('ALTER TABLE documents ADD COLUMN original bytea')
def downgrade():
    raise RuntimeError('Destructive downgrade disabled')
