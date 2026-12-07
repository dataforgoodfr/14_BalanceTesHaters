"""NocoDB column definitions and table schema preparation."""

from collections.abc import Callable
from typing import Any, NotRequired, TypedDict

from balanceteshaters.services.nocodb import NocoDBService


class ColumnDefinition(TypedDict):
    title: str
    type: str
    description: str
    options: NotRequired[dict[str, Any]]


COLUMN_DEFINITIONS: list[ColumnDefinition] = [
    {
        "title": "comment_snapshot_id",
        "type": "SingleLineText",
        "description": "Backend Comment.id identifying this captured snapshot. Inference results are joined using this ID, not the platform comment ID.",
    },
    {
        "title": "comment",
        "type": "LongText",
        "description": "Comment text as recorded in this capture.",
    },
    {
        "title": "social_network",
        "type": "SingleLineText",
        "description": "Platform recorded on the job: YOUTUBE or INSTAGRAM. Together with comment_id, identifies a platform comment.",
    },
    {
        "title": "comment_id",
        "type": "SingleLineText",
        "description": "Comment ID supplied by the social platform. Distinct from comment_snapshot_id and the NocoDB record ID.",
    },
    {
        "title": "comment_url",
        "type": "URL",
        "description": "Comment URL recorded in this capture. Null when unavailable.",
    },
    {
        "title": "author_href",
        "type": "URL",
        "description": "Comment author's account URL recorded in this capture.",
    },
    {
        "title": "author_name",
        "type": "SingleLineText",
        "description": "Comment author's display name recorded in this capture.",
    },
    {
        "title": "post_title",
        "type": "LongText",
        "description": "Post title recorded on the backend job. Null when unavailable.",
    },
    {
        "title": "post_id",
        "type": "SingleLineText",
        "description": "Post ID supplied by the social platform. Null for captures without this metadata.",
    },
    {
        "title": "post_text",
        "type": "LongText",
        "description": "Post text recorded on the backend job. Null when unavailable.",
    },
    {
        "title": "post_author_href",
        "type": "URL",
        "description": "Post author's account URL recorded in this capture.",
    },
    {
        "title": "post_author_name",
        "type": "SingleLineText",
        "description": "Post author's display name recorded in this capture.",
    },
    {
        "title": "parent_comment_id",
        "type": "SingleLineText",
        "description": "Platform ID of the immediate parent comment. Null for root comments or when the parent's platform ID is unknown.",
    },
    {
        "title": "previous_sibling_comment_id",
        "type": "SingleLineText",
        "description": "Platform ID of the preceding comment in the same captured array. Null for the first sibling or when that ID is unknown.",
    },
    {
        "title": "parent_chain_content",
        "type": "LongText",
        "description": "Captured ancestors from oldest to immediate parent, excluding this comment. Each entry contains 'from <author>' and its text, using <unknown author> when the name is missing. Missing ancestor text is rendered as empty. Null for roots.",
    },
    {
        "title": "inf_hate_score",
        "type": "Decimal",
        "description": "Backend hate_score between 0 and 1, joined by snapshot ID from the same capture. Null when unavailable.",
        "options": {"precision": 4},
    },
    {
        "title": "inf_date",
        "type": "DateTime",
        "description": "Backend classified_at timestamp for this snapshot's classification result. Null when unavailable.",
    },
    {
        "title": "inf_model",
        "type": "SingleLineText",
        "description": "Backend model_id stored with this snapshot's classification result. Historical model provenance is never guessed.",
    },
    {
        "title": "lbl_legally_actionable",
        "type": "SingleSelect",
        "description": "Human assessment of whether the comment is legally actionable: yes or no. Leave empty when unassessed.",
        "options": {
            "choices": [
                {"title": "yes", "color": "#FF4A3F"},
                {"title": "no", "color": "#2DCA6E"},
            ]
        },
    },
    {
        "title": "lbl_potential_harassment",
        "type": "SingleSelect",
        "description": "Human assessment of potential harassment: yes or no. Leave empty when unassessed.",
        "options": {
            "choices": [
                {"title": "yes", "color": "#FF4A3F"},
                {"title": "no", "color": "#2DCA6E"},
            ]
        },
    },
    {
        "title": "lbl_comment",
        "type": "LongText",
        "description": "Human annotation notes.",
    },
]


def prepare_columns(
    service: NocoDBService,
    table_id: str | None,
    create_missing: bool,
    dry_run: bool,
    report: Callable[[str], None],
) -> set[str]:
    """A null table ID represents a table proposed by a dry run."""
    if table_id is None:
        if not dry_run:
            raise ValueError("An existing table ID is required for writes")
        existing: set[str] = set()
    else:
        existing = {
            field["title"] for field in service.get_table_info(table_id)["fields"]
        }
    missing = [field for field in COLUMN_DEFINITIONS if field["title"] not in existing]
    if missing and not create_missing:
        names = ", ".join(field["title"] for field in missing)
        raise ValueError(
            f"Missing NocoDB columns: {names}. Use --create-table to create them."
        )
    for field in missing:
        name = field["title"]
        if dry_run:
            report(f"Would create column {name} ({field['type']})")
        elif table_id is not None:
            service.create_field(table_id, field)
            existing.add(name)
            report(f"Created column {name} ({field['type']})")
    return existing


def resolve_table(
    service: NocoDBService,
    table_name: str,
    dry_run: bool = False,
    create_table: bool = False,
    report: Callable[[str], None] = print,
) -> str | None:
    """Find an exact table title or create its schema when requested."""
    if not table_name.strip():
        raise ValueError("Table name must not be empty")
    matches = [table for table in service.list_tables() if table["title"] == table_name]
    if len(matches) > 1:
        raise ValueError(
            f"Multiple NocoDB tables named {table_name!r}; use a unique name"
        )
    if matches:
        table_id = matches[0]["id"]
        report(f"Using table {table_name!r} ({table_id})")
    elif not create_table:
        raise ValueError(
            f"NocoDB table {table_name!r} not found. Use --create-table to create it."
        )
    elif dry_run:
        table_id = None
        report(f"Would create table {table_name!r}")
    else:
        table = service.create_table(table_name, COLUMN_DEFINITIONS)
        table_id = table["id"]
        report(f"Created table {table_name!r} ({table_id})")
    return table_id


def prepare_schema(
    service: NocoDBService,
    table_name: str,
    dry_run: bool = False,
    create_table: bool = False,
    report: Callable[[str], None] = print,
) -> tuple[str | None, set[str]]:
    """Resolve the target table and prepare its columns before uploading."""
    table_id = resolve_table(
        service, table_name, dry_run=dry_run, create_table=create_table, report=report
    )
    existing_columns = prepare_columns(service, table_id, create_table, dry_run, report)
    return table_id, existing_columns
