from sqlalchemy import inspect

EXPECTED = {
    "ix_projects_org_created",
    "ix_tasks_project_created",
    "ix_tasks_assignee_id",
}


def test_performance_indexes_are_declared(session):
    inspector = inspect(session.get_bind())

    found = {
        index["name"]
        for table in ("projects", "tasks")
        for index in inspector.get_indexes(table)
    }

    assert EXPECTED <= found