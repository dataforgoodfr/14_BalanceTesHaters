"""Build comment rows and apply NocoDB capture-preservation rules."""

from collections import defaultdict
from collections.abc import Callable, Iterable, Iterator
from itertools import chain
from typing import Any

import requests
from balanceteshaters.services.nocodb import NocoDBService


def comment_rows(job: dict) -> Iterator[dict[str, Any]]:
    post_author = job.get("author") or {}
    post_metadata = {
        "social_network": job.get("social_network"),
        "post_title": job.get("title"),
        "post_id": job.get("post_id"),
        "post_text": job.get("text_content"),
        "post_author_href": post_author.get("account_href"),
        "post_author_name": post_author.get("name"),
    }

    def walk(comments, ancestors):
        previous = None
        for comment in comments:
            author = comment.get("author") or {}
            classification_result = comment.get("classification_result") or {}
            chain = None
            if ancestors:
                chain = "\n—\n".join(
                    f"from {(a.get('author') or {}).get('name') or '<unknown author>'}\n{a.get('text_content') or ''}"
                    for a in ancestors
                )
            yield {
                **post_metadata,
                "comment_snapshot_id": comment.get("id"),
                "comment": comment.get("text_content"),
                "comment_id": comment.get("comment_id"),
                "comment_url": comment.get("comment_url"),
                "author_href": author.get("account_href"),
                "author_name": author.get("name"),
                "parent_comment_id": ancestors[-1].get("comment_id")
                if ancestors
                else None,
                "previous_sibling_comment_id": previous,
                "parent_chain_content": chain,
                "inf_hate_score": classification_result.get("hate_score"),
                "inf_date": classification_result.get("classified_at"),
                "inf_model": classification_result.get("model_id"),
            }
            yield from walk(comment.get("replies") or [], [*ancestors, comment])
            previous = comment.get("comment_id")

    yield from walk(job.get("comments") or [], [])


def create_existing_records_index(
    service: NocoDBService,
    table_id: str | None,
    existing_columns: set[str],
    *,
    dry_run: bool = False,
) -> defaultdict[tuple[str | None, str | None], list[dict[str, Any]]]:
    """Group existing records by platform and comment ID, retaining duplicates."""
    existing_records_by_key: defaultdict[
        tuple[str | None, str | None], list[dict[str, Any]]
    ] = defaultdict(list)
    if table_id is None and not dry_run:
        raise ValueError("An existing table ID is required for writes")
    missing_id_columns = {
        "social_network",
        "comment_id",
        "comment_snapshot_id",
    } - existing_columns
    if not dry_run and missing_id_columns:
        names = ", ".join(sorted(missing_id_columns))
        raise ValueError(f"Missing NocoDB key columns: {names}")
    # A proposed table or platform key column may not exist during a dry run.
    if table_id is None or not {"social_network", "comment_id"}.issubset(
        existing_columns
    ):
        return existing_records_by_key

    # Without a snapshot column, existing platform keys still match and must be skipped.
    identity_fields = [
        name
        for name in ("social_network", "comment_id", "comment_snapshot_id")
        if name in existing_columns
    ]
    for record in service.iter_records(table_id, fields=identity_fields):
        fields = record["fields"]
        comment_key = (fields.get("social_network"), fields.get("comment_id"))
        existing_records_by_key[comment_key].append(record)
    return existing_records_by_key


def upload_jobs(
    service: NocoDBService,
    table_id: str | None,
    jobs: Iterable[dict],
    existing_columns: set[str],
    dry_run: bool = False,
    report: Callable[[str], None] = print,
) -> dict[str, int]:
    """Upload comments using the prepared table's available columns."""
    counts: dict[str, int] = dict.fromkeys(
        ("created", "updated", "skipped", "failed"), 0
    )
    existing_records_by_key = create_existing_records_index(
        service, table_id, existing_columns, dry_run=dry_run
    )

    failed_keys: set[tuple[str | None, str | None]] = set()
    for row in chain.from_iterable(comment_rows(job) for job in jobs):
        key = (row["social_network"], row["comment_id"])
        snapshot = row["comment_snapshot_id"]
        if key[0] not in {"YOUTUBE", "INSTAGRAM"} or not key[1] or not snapshot:
            counts["skipped"] += 1
            report(f"Skipped snapshot {snapshot!r}: missing or invalid identity fields")
            continue
        if key in failed_keys:
            counts["skipped"] += 1
            report(f"Skipped {key!r}: an earlier write failed; rerun to recheck NocoDB")
            continue
        matches = existing_records_by_key[key]
        if len(matches) > 1:
            counts["skipped"] += 1
            report(f"Skipped {key!r}: multiple NocoDB records match")
            continue
        if matches and matches[0]["fields"].get("comment_snapshot_id") != snapshot:
            counts["skipped"] += 1
            report(f"Skipped {key!r}: a different capture already exists")
            continue
        action = "updated" if matches else "created"
        record_id: str | int | None = None
        if not dry_run and table_id is not None:
            try:
                if matches:
                    service.update_record(table_id, matches[0]["id"], row)
                else:
                    response = service.create_record(table_id, row)
                    record_id = response["records"][0]["id"]
            except (
                requests.RequestException,
                ValueError,
                KeyError,
                IndexError,
                TypeError,
            ) as exc:
                # A timed-out write may have succeeded. Recheck NocoDB on the next run.
                failed_keys.add(key)
                counts["failed"] += 1
                report(f"Failed {key!r}: {exc}")
                continue
        if not matches:
            existing_records_by_key[key].append({"id": record_id, "fields": row})
        counts[action] += 1
        verb = {"created": "create", "updated": "update"}[action]
        report(f"Would {verb} {key!r}" if dry_run else f"{action.capitalize()} {key!r}")
    return counts
