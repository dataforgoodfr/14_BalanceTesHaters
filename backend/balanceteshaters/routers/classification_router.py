import datetime
import logging
from typing import Annotated
from uuid import UUID

from balanceteshaters.classification.classification_task import ClassificationTask
from balanceteshaters.infra.container import Container
from balanceteshaters.infra.database import Database
from balanceteshaters.infra.metrics import track_background_task
from balanceteshaters.infra.settings import Settings
from balanceteshaters.model.base import JobStatus
from balanceteshaters.model.repositories import (
    classification_job as classification_job_repository,
)
from balanceteshaters.routers.classification_model import (
    ClassificationJob,
    ClassificationJobExport,
    ClassificationJobResult,
)
from balanceteshaters.services.classification_export import build_job_export
from dependency_injector.wiring import Provide, inject
from fastapi import APIRouter, BackgroundTasks, Depends, Header, HTTPException

router = APIRouter()

logger = logging.getLogger(
    f"{__name__}",
)


@router.post("/")
@inject
async def post_classification_job(
    job: ClassificationJob,
    db: Annotated[Database, Depends(Provide[Container.database])],
    classificationTask: Annotated[
        ClassificationTask, Depends(Provide[Container.classification_task])
    ],
    settings: Annotated[Settings, Depends(Provide[Container.settings])],
    background_tasks: BackgroundTasks,
    x_token: Annotated[str | None, Header()] = None,
):
    if not x_token or x_token != settings.public_api_token:
        raise HTTPException(401, {"error": "Unauthorized"})
    async with db.get_session() as session, session.begin():
        classification_job = classification_job_repository.create_job(
            session,
            datetime.datetime.now(datetime.UTC),
            job.title,
            job.text_content,
            JobStatus.SUBMITTED,
            job.author.model_dump(),
            job.model_dump()["comments"],
            social_network=job.social_network,
            post_id=job.post_id,
        )
        await session.commit()
        background_tasks.add_task(
            track_background_task, classificationTask.classify, classification_job.id
        )
        return {"job_id": str(classification_job.id)}


@router.get("/{job_id}", response_model=ClassificationJobResult)
@inject
async def get_classification_job(
    job_id: str,
    db: Annotated[Database, Depends(Provide[Container.database])],
    settings: Annotated[Settings, Depends(Provide[Container.settings])],
    x_token: Annotated[str | None, Header()] = None,
):
    if not x_token or x_token != settings.public_api_token:
        raise HTTPException(401, {"error": "Unauthorized"})
    async with db.get_session() as session, session.begin():
        classification_job = await classification_job_repository.find_by_id(
            session, UUID(job_id)
        )
        if not classification_job:
            raise HTTPException(404, {"error": "Classification job not found"})
        return {
            "id": str(classification_job.id),
            "comments": classification_job.result,
            "status": classification_job.status.value,
        }


@router.get("/")
@inject
async def list_classification_jobs(
    db: Annotated[Database, Depends(Provide[Container.database])],
    settings: Annotated[Settings, Depends(Provide[Container.settings])],
    x_token: Annotated[str | None, Header()] = None,
):
    if not x_token or x_token != settings.private_api_token:
        raise HTTPException(401, {"error": "Unauthorized"})
    async with db.get_session() as session, session.begin():
        classification_jobs = await classification_job_repository.list_jobs(session)
        return [
            {
                "id": str(job.id),
                "title": job.title,
                "author": job.author,
                "text_content": job.text_content,
                "status": job.status.value,
                "submitted_at": job.submitted_at.isoformat().replace("+00:00", "Z"),
            }
            for job in classification_jobs
        ]


@router.get("/{job_id}/comments")
@inject
async def get_classification_job_comments(
    job_id: str,
    db: Annotated[Database, Depends(Provide[Container.database])],
    settings: Annotated[Settings, Depends(Provide[Container.settings])],
    x_token: Annotated[str | None, Header()] = None,
):
    if not x_token or x_token != settings.private_api_token:
        raise HTTPException(401, {"error": "Unauthorized"})
    async with db.get_session() as session, session.begin():
        classification_job = await classification_job_repository.find_by_id(
            session, UUID(job_id)
        )
        if not classification_job:
            raise HTTPException(404, {"error": "Classification job not found"})
        return classification_job.comments


@router.get("/{job_id}/export", response_model=ClassificationJobExport)
@inject
async def export_classification_job(
    job_id: UUID,
    db: Annotated[Database, Depends(Provide[Container.database])],
    settings: Annotated[Settings, Depends(Provide[Container.settings])],
    x_token: Annotated[str | None, Header()] = None,
):
    if not x_token or x_token != settings.private_api_token:
        raise HTTPException(401, {"error": "Unauthorized"})
    async with db.get_session() as session, session.begin():
        job = await classification_job_repository.find_by_id(session, job_id)
        if not job:
            raise HTTPException(404, {"error": "Classification job not found"})
        return build_job_export(job)
