from datetime import datetime
from uuid import UUID

from balanceteshaters.model.base import ClassificationJob, JobStatus
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession


def create_job(
    session: AsyncSession,
    submitted_at: datetime,
    title: str | None,
    text_content: str | None,
    status: JobStatus,
    author: dict | None,
    comments: list | None,
    social_network: str | None = None,
    post_id: str | None = None,
):
    job = ClassificationJob(
        submitted_at=submitted_at,
        social_network=social_network,
        post_id=post_id,
        title=title,
        text_content=text_content,
        author=author,
        comments=comments,
        status=status,
    )
    session.add(job)
    return job


async def find_by_id(session: AsyncSession, job_id: UUID) -> ClassificationJob | None:
    return await session.get(ClassificationJob, job_id)


async def update_job_status(
    session: AsyncSession, job_id: UUID, status: JobStatus
) -> ClassificationJob | None:
    classification_job = await find_by_id(session, job_id)
    if not classification_job:
        return None
    classification_job.status = status
    return classification_job


async def update_job_result(
    session: AsyncSession, job_id: UUID, result: dict
) -> ClassificationJob | None:
    classification_job = await find_by_id(session, job_id)
    if not classification_job:
        return None
    classification_job.result = result
    return classification_job


async def list_jobs(session: AsyncSession) -> list[ClassificationJob]:
    result = await session.execute(select(ClassificationJob))
    return result.scalars().all()


async def list_jobs_by_status(
    session: AsyncSession, status: JobStatus
) -> list[ClassificationJob]:
    result = await session.execute(
        select(ClassificationJob).where(ClassificationJob.status == status)
    )
    return result.scalars().all()


async def delete_job_created_before(
    session: AsyncSession, cutoff_date: datetime
) -> int:
    stmt = (
        delete(ClassificationJob)
        .where(ClassificationJob.created_at < cutoff_date)
        .returning(ClassificationJob.id)
    )
    deleted_ids = await session.execute(stmt)
    return len(deleted_ids.all())
