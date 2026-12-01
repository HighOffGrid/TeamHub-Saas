import logging
import sys
from datetime import UTC, datetime
from pathlib import Path

from app.core.celery_app import celery_app
from app.core.config import settings

logger = logging.getLogger(__name__)

LOG_DIR = Path("logs")
AUDIT_FILE = LOG_DIR / "audit.log"

audit_logger = logging.getLogger("teamhub.audit")
audit_logger.setLevel(logging.INFO)
audit_logger.propagate = False
if not audit_logger.handlers:
    _handler = logging.StreamHandler(sys.stdout)
    _handler.setFormatter(logging.Formatter("AUDIT | %(message)s"))
    audit_logger.addHandler(_handler)


def _format_line(action: str, actor_id: str, target: str, metadata: str) -> str:
    return (
        f"{datetime.now(UTC).isoformat()} | {action} | "
        f"actor={actor_id} | target={target} | {metadata}"
    )


@celery_app.task(bind=True, max_retries=3, default_retry_delay=5)
def write_audit_log(self, action: str, actor_id: str, target: str, metadata: str = ""):
    try:
        LOG_DIR.mkdir(parents=True, exist_ok=True)
        with AUDIT_FILE.open("a", encoding="utf-8") as f:
            f.write(_format_line(action, actor_id, target, metadata) + "\n")
    except Exception as exc:
        raise self.retry(exc=exc) from exc


def dispatch_audit_log(action: str, actor_id: str, target: str, metadata: str = ""):
    if settings.AUDIT_MODE == "log":
        audit_logger.info(_format_line(action, actor_id, target, metadata))
        return

    try:
        write_audit_log.delay(action, actor_id, target, metadata)
    except Exception:
        logger.exception("Falha ao enfileirar audit log")
