from sqlalchemy import inspect,text

def migrate(engine):
    with engine.begin() as c:
        inspector=inspect(c)
        for table in ('activities','events','plans','reports'):
            if 'revision' not in {x['name'] for x in inspector.get_columns(table)}:
                c.execute(text(f'ALTER TABLE {table} ADD COLUMN revision INTEGER NOT NULL DEFAULT 1'))
        if 'time_basis' not in {x['name'] for x in inspect(c).get_columns('activities')}:
            c.execute(text("ALTER TABLE activities ADD COLUMN time_basis VARCHAR(20) NOT NULL DEFAULT 'legacy'"))
        if 'tasks' in inspect(c).get_table_names() and 'source_plan_section' not in {x['name'] for x in inspect(c).get_columns('tasks')}:
            c.execute(text('ALTER TABLE tasks ADD COLUMN source_plan_section TEXT'))
        if 'agent_runs' in inspect(c).get_table_names() and 'grounding_json' not in {x['name'] for x in inspect(c).get_columns('agent_runs')}:
            c.execute(text("ALTER TABLE agent_runs ADD COLUMN grounding_json JSON NOT NULL DEFAULT '[]'"))
        for table,parent in [('plan_versions','plan_id'),('report_versions','report_id')]:
            duplicate=c.execute(text(f'SELECT {parent},version_number FROM {table} GROUP BY {parent},version_number HAVING COUNT(*)>1 LIMIT 1')).first()
            if duplicate:raise RuntimeError(f'{table} 存在重复历史版本号，须人工核对后迁移；未删除任何记录')
            c.execute(text(f'CREATE UNIQUE INDEX IF NOT EXISTS ux_{table}_number ON {table} ({parent},version_number)'))
