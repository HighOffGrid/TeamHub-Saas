import logging

from app.core import audit
from app.core.config import settings


def test_log_mode_writes_to_logger_and_skips_celery(monkeypatch, caplog):
    queued = []
    monkeypatch.setattr(settings, "AUDIT_MODE", "log")
    monkeypatch.setattr(
        audit.write_audit_log, "delay", lambda *a, **k: queued.append(a)
    )
    monkeypatch.setattr(audit.audit_logger, "propagate", True)

    with caplog.at_level(logging.INFO, logger="teamhub.audit"):
        audit.dispatch_audit_log("task_created", "user-1", "task-1", "project_id=p1")

    assert queued == []
    assert any("task_created" in r.getMessage() for r in caplog.records)


def test_celery_mode_enqueues_task(monkeypatch):
    queued = []
    monkeypatch.setattr(settings, "AUDIT_MODE", "celery")
    monkeypatch.setattr(
        audit.write_audit_log, "delay", lambda *a, **k: queued.append(a)
    )

    audit.dispatch_audit_log("task_created", "user-1", "task-1", "project_id=p1")

    assert queued == [("task_created", "user-1", "task-1", "project_id=p1")]