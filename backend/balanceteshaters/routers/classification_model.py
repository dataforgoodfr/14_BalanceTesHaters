import datetime
from typing import Literal
from uuid import UUID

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
    social_network: Literal["YOUTUBE", "INSTAGRAM"] | None = None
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
    model_id: str | None = None


class ClassificationJobResult(BaseModel):
    id: UUID
    comments: dict[str, CommentClassificationResult] | None
    status: JobStatus


class ExportAuthor(BaseModel):
    name: str | None = None
    account_href: str | None = None


class CommentClassificationExport(BaseModel):
    classification: list[str] | None = None
    hate_score: float | None = Field(
        default=None, ge=0, le=1, validation_alias=AliasChoices("hate_score", "score")
    )
    classified_at: datetime.datetime | None = None
    model_id: str | None = None


class ExportComment(BaseModel):
    id: str
    comment_id: str | None = None
    comment_url: str | None = None
    author: ExportAuthor | None = None
    text_content: str | None = None
    replies: list["ExportComment"] = Field(default_factory=list)
    classification_result: CommentClassificationExport | None = None


class ClassificationJobExport(BaseModel):
    id: UUID
    submitted_at: datetime.datetime
    status: JobStatus
    social_network: Literal["YOUTUBE", "INSTAGRAM"] | None = None
    post_id: str | None = None
    title: str | None = None
    text_content: str | None = None
    author: ExportAuthor | None = None
    comments: list[ExportComment] = Field(default_factory=list)
