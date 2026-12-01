from alembic import op
revision='0001'
down_revision=None
def upgrade():
    op.execute('CREATE EXTENSION IF NOT EXISTS vector')
    op.execute('CREATE TABLE IF NOT EXISTS users(id bigserial PRIMARY KEY,email text UNIQUE NOT NULL,password text NOT NULL)')
    op.execute('CREATE TABLE IF NOT EXISTS documents(id bigserial PRIMARY KEY,owner bigint REFERENCES users(id),name text NOT NULL,hash text NOT NULL, UNIQUE(owner,hash))')
    op.execute('CREATE TABLE IF NOT EXISTS chunks(id bigserial PRIMARY KEY,document_id bigint REFERENCES documents(id) ON DELETE CASCADE,page int,content text,embedding vector(384))')
    op.execute('CREATE TABLE IF NOT EXISTS messages(id bigserial PRIMARY KEY,owner bigint REFERENCES users(id),question text,answer text,sources jsonb,provider text,created timestamptz DEFAULT now())')
def downgrade():
    raise RuntimeError('Destructive downgrade disabled')
