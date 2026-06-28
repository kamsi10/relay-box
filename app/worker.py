import logging
import time
from datetime import UTC, datetime

from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.database import SessionLocal, init_db
from app.models import DeliveryAttempt
from app.routes.deliveries import attempt_delivery


logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)


def process_due_deliveries(limit: int = 10, db: Session | None = None) -> int:
    if db is not None:
        return _process_due_deliveries(db=db, limit=limit)

    with SessionLocal() as db:
        return _process_due_deliveries(db=db, limit=limit)


def _process_due_deliveries(*, db: Session, limit: int) -> int:
    now = datetime.now(UTC)

    deliveries = (
        db.query(DeliveryAttempt)
        .filter(DeliveryAttempt.status.in_(["queued", "failed"]))
        .filter(or_(DeliveryAttempt.next_attempt_at.is_(None), DeliveryAttempt.next_attempt_at <= now))
        .order_by(DeliveryAttempt.created_at.asc())
        .limit(limit)
        .all()
    )

    for delivery in deliveries:
        logger.info("Attempting delivery %s", delivery.id)
        attempt_delivery(delivery.id, db=db)

    return len(deliveries)


def run_worker(poll_interval_seconds: int = 5) -> None:
    init_db()
    logger.info("RelayBox worker started")

    while True:
        processed_count = process_due_deliveries()
        if processed_count:
            logger.info("Processed %s delivery attempt(s)", processed_count)

        time.sleep(poll_interval_seconds)


if __name__ == "__main__":
    run_worker()
