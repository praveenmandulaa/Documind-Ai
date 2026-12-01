from alembic import op
revision='0002'
down_revision='0001'
def upgrade():
    op.execute('CREATE TABLE conversations(id bigserial PRIMARY KEY, owner bigint NOT NULL REFERENCES users(id), title text NOT NULL)')
    op.execute('ALTER TABLE messages ADD COLUMN conversation_id bigint REFERENCES conversations(id), ADD COLUMN model_name text, ADD COLUMN duration_ms integer, ADD COLUMN usage jsonb')
    op.execute("INSERT INTO conversations(owner,title) SELECT DISTINCT owner,'Imported V1 history' FROM messages WHERE owner IS NOT NULL")
    op.execute('UPDATE messages m SET conversation_id=c.id FROM conversations c WHERE m.owner=c.owner')
def downgrade():
    raise RuntimeError('Destructive downgrade disabled')
