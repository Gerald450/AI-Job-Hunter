"""Aggregate job listings from all configured list sources into PostgreSQL."""

from __future__ import annotations

import argparse
import asyncio
import logging
from datetime import datetime, timezone

from clients.db import SessionLocal, create_database
from database.crud import delete_stale_jobs, insert_jobs
from database.jobmodel import JobModel
from enrich import enrich_pending_jobs
from processors.age import load_max_age_days
from processors.digest import deliver_queue_digest, load_inserted_jobs
from processors.freshness import refresh_open_postings
from sources.aggregation import JobAggregationService

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
)
logger = logging.getLogger(__name__)


def main() -> None:
    parser = argparse.ArgumentParser(description="Aggregate US early-career jobs.")
    parser.add_argument(
        "--enrich",
        action="store_true",
        help=(
            "After upsert, fetch job descriptions and run the Sponsorship "
            "Detection Engine on jobs that have not been analyzed yet."
        ),
    )
    parser.add_argument(
        "--enrich-limit",
        type=int,
        default=None,
        help="Max jobs to enrich when --enrich is set (default: all pending).",
    )
    parser.add_argument(
        "--digest",
        action="store_true",
        help=(
            "After ingest, notify about roles this run added to Today's list. "
            "Applied and flagged roles are left out."
        ),
    )
    parser.add_argument(
        "--close-check",
        action="store_true",
        help=(
            "Re-fetch apply URLs for open roles and mark closed when the ATS "
            "says the posting is gone."
        ),
    )
    parser.add_argument(
        "--close-check-limit",
        type=int,
        default=None,
        help="Max open roles to re-check when --close-check is set.",
    )
    args = parser.parse_args()

    logger.info("Creating database (if needed)...")
    create_database()

    db = SessionLocal()
    try:
        max_age_days = load_max_age_days()
        removed = delete_stale_jobs(db, max_age_days=max_age_days)
        logger.info(
            "Dropped %s jobs older than %s days",
            removed,
            max_age_days,
        )

        service = JobAggregationService(max_age_days=max_age_days)
        normalized, stats = asyncio.run(service.aggregate())
        logger.info(
            "Aggregation kept %s jobs (fetched=%s dupes=%s stale=%s failures=%s)",
            len(normalized),
            stats.fetched,
            stats.duplicates_skipped,
            stats.stale_skipped,
            len(stats.failures),
        )

        logger.info("Upserting %s jobs...", len(normalized))
        inserted_after = datetime.now(timezone.utc)
        result = insert_jobs(db, normalized)
        count = db.query(JobModel).count()
        logger.info(
            "Upsert submitted=%s database size=%s",
            result.get("submitted"),
            count,
        )

        checked_ids: list = []
        if args.enrich:
            logger.info("Running sponsorship enrichment...")
            enrich_result = asyncio.run(
                enrich_pending_jobs(db, limit=args.enrich_limit, force=False)
            )
            checked_ids = list(enrich_result.get("checked_ids") or [])

        if args.close_check:
            from enrich import rewrite_broken_apply_urls

            fixed = rewrite_broken_apply_urls(db)
            if fixed:
                logger.info("Rewrote %s apply URLs before the closed check", fixed)
            logger.info("Re-checking open apply URLs...")
            asyncio.run(
                refresh_open_postings(
                    db,
                    skip_ids=checked_ids,
                    limit=args.close_check_limit,
                )
            )

        if args.digest:
            db.expire_all()
            inserted = load_inserted_jobs(
                db,
                (job.fingerprint for job in normalized),
                inserted_after,
            )
            summary = deliver_queue_digest(inserted)
            if summary:
                logger.info("Queue digest\n%s", summary)
            else:
                logger.info("Queue digest: no new roles")
    finally:
        db.close()


if __name__ == "__main__":
    main()
