from alembic import op
revision='0005'
down_revision='0004'
def upgrade():
    op.execute('CREATE TABLE evaluation_runs(id bigserial PRIMARY KEY, owner bigint NOT NULL REFERENCES users(id) ON DELETE CASCADE, message_id bigint NOT NULL REFERENCES messages(id) ON DELETE CASCADE, method text NOT NULL, metrics jsonb NOT NULL, strategy text NOT NULL, duration_ms integer, usage jsonb, created timestamptz NOT NULL DEFAULT now())')
    op.execute('CREATE INDEX evaluation_runs_owner_idx ON evaluation_runs(owner,id DESC)')
def downgrade():
    raise RuntimeError('Destructive downgrade disabled')
