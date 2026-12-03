import datetime
from uuid import UUID
from typing import Literal

from balanceteshaters.model.base import JobStatus
from pydantic import AliasChoices, BaseModel, Field


class Author(BaseModel):
    name: str
    account_href: str


class Comment(BaseModel):
    id: str
    comment_id: str | None = None
    comment_url: str | None = None
    author: Author
    text_content: str
    replies: list["Comment"] = []


class ClassificationJob(BaseModel):
    social_network: Literal["youtube", "instagram"] | None = None
    post_id: str | None = None
    title: str | None = None
    author: Author
    text_content: str | None = None
    comments: list[Comment] = []


class CommentClassificationResult(BaseModel):
    classification: list[str]
    hate_score: float = Field(
        ge=0,
        le=1,
        validation_alias=AliasChoices("hate_score", "score"),
    )
    classified_at: datetime.datetime
    inf_model: str | None = None


class ClassificationJobResult(BaseModel):
    id: UUID
    comments: dict[str, CommentClassificationResult] | None
    status: JobStatus
