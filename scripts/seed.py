"""Seed the database from data/jobs.csv and build the FAISS search index.

Run once before starting the API:

    python -m scripts.seed
"""

from __future__ import annotations

import csv
import logging
import os

from sqlalchemy import select

from app.db import Base, SessionLocal, engine
from app.models import Job
from app.services.search import SearchService

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
logger = logging.getLogger("seed")

CSV_PATH = os.path.join("data", "jobs.csv")


def load_jobs_from_csv() -> int:
    """Insert jobs from the CSV if the table is empty. Returns total job count."""
    Base.metadata.create_all(bind=engine)

    with SessionLocal() as db:
        existing = db.execute(select(Job)).scalars().first()
        if existing is not None:
            count = len(db.execute(select(Job)).scalars().all())
            logger.info("Jobs already present (%s). Skipping CSV load.", count)
            return count

        with open(CSV_PATH, newline="", encoding="utf-8") as handle:
            reader = csv.DictReader(handle)
            jobs = [
                Job(
                    title=row["title"],
                    company=row["company"],
                    location=row["location"],
                    skills=row["skills"],
                    description=row["description"],
                )
                for row in reader
            ]
        db.add_all(jobs)
        db.commit()
        logger.info("Inserted %s jobs.", len(jobs))
        return len(jobs)


def build_index() -> None:
    """Build and persist the FAISS index from all jobs in the database."""
    with SessionLocal() as db:
        jobs = db.execute(select(Job).order_by(Job.id)).scalars().all()

    if not jobs:
        logger.warning("No jobs to index.")
        return

    service = SearchService()
    service.build_index(
        job_ids=[job.id for job in jobs],
        job_texts=[job.searchable_text() for job in jobs],
    )
    service.save()
    logger.info("Built and saved FAISS index for %s jobs.", len(jobs))


def main() -> None:
    load_jobs_from_csv()
    build_index()
    logger.info("Seed complete.")


if __name__ == "__main__":
    main()
