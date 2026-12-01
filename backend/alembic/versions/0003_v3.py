from alembic import op
revision='0003'
down_revision='0002'
def upgrade():
    op.execute("CREATE INDEX IF NOT EXISTS chunks_fts_idx ON chunks USING gin (to_tsvector('english',coalesce(content,'')))")
    op.execute('CREATE INDEX IF NOT EXISTS messages_conversation_idx ON messages(owner,conversation_id,id)')
    op.execute("ALTER TABLE messages ADD COLUMN workflow jsonb NOT NULL DEFAULT '{}'::jsonb")
def downgrade():
    raise RuntimeError('Destructive downgrade disabled')
