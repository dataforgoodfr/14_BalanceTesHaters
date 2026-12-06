from balanceteshaters.model.base import ClassificationJob
from balanceteshaters.routers.classification_model import (
    ClassificationJobExport,
    ExportComment,
)


def build_job_export(job: ClassificationJob) -> ClassificationJobExport:
    """Build an export using only metadata and classification results stored in this capture."""
    return ClassificationJobExport(
        id=job.id,
        submitted_at=job.submitted_at,
        status=job.status,
        social_network=job.social_network,
        post_id=job.post_id,
        title=job.title,
        text_content=job.text_content,
        author=job.author,
        comments=export_comments(job.comments or [], job.result or {}),
    )


def export_comments(comments: list[dict], results: dict) -> list[ExportComment]:
    """Join only results from this job, using the capture's snapshot IDs."""
    return [
        ExportComment.model_validate(
            {
                **comment,
                "replies": export_comments(comment.get("replies") or [], results),
                "classification_result": results.get(comment["id"]),
            }
        )
        for comment in comments
    ]
