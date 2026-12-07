import argparse
import os
from dataclasses import dataclass
from dataclasses import field as dataclass_field
from datetime import UTC, datetime


@dataclass(frozen=True)
class NocoConfig:
    url: str
    token: str = dataclass_field(repr=False)
    base_id: str
    table_name: str


@dataclass(frozen=True)
class UploadConfig:
    backend_url: str
    backend_token: str = dataclass_field(repr=False)
    job_id: str | None
    submitted_after: datetime | None
    timeout: float
    dry_run: bool
    create_table: bool
    nocodb: NocoConfig | None


def parse_export_date(value: str) -> datetime:
    """Date-only filters start at midnight UTC; timestamps require an offset."""
    try:
        if len(value) == 10:
            return datetime.strptime(value, "%Y-%m-%d").replace(tzinfo=UTC)
        parsed = datetime.fromisoformat(value)
        if parsed.tzinfo is None:
            raise ValueError("Timestamp must include a timezone")
        return parsed
    except ValueError as exc:
        raise ValueError(
            "Expected YYYY-MM-DD or an ISO 8601 timestamp with timezone, "
            "for example 2026-12-01T10:00:00Z"
        ) from exc


def parse_config(argv: list[str] | None = None) -> UploadConfig:
    parser = argparse.ArgumentParser(description=__doc__)
    selection = parser.add_mutually_exclusive_group()
    selection.add_argument(
        "--job-id", help="Export one job; omit both filters to list jobs"
    )
    selection.add_argument(
        "--submitted-after",
        type=parse_export_date,
        metavar="DATE",
        help="Export COMPLETED jobs submitted since DATE, inclusive; YYYY-MM-DD is UTC",
    )
    parser.add_argument(
        "--create-table",
        action="store_true",
        help="Create the table and missing columns if needed; dry run only reports them",
    )
    parser.add_argument(
        "--dry-run", action="store_true", help="Read and report without writes"
    )
    parser.add_argument(
        "--timeout", type=float, default=30, help="Request timeout in seconds"
    )
    args = parser.parse_args(argv)
    if args.timeout <= 0:
        parser.error("--timeout must be positive")
    exporting = bool(args.job_id or args.submitted_after)
    required = ["BTH_BACKEND_URL", "BTH_PRIVATE_API_TOKEN"]
    if exporting:
        required += [
            "NOCODB_BASE_URL",
            "NOCODB_TOKEN",
            "NOCODB_BASE_ID",
            "NOCODB_TABLE_NAME",
        ]
    missing = [name for name in required if not os.getenv(name, "").strip()]
    if missing:
        parser.error(f"Missing environment variables: {', '.join(missing)}")
    nocodb = None
    if exporting:
        nocodb = NocoConfig(
            url=os.environ["NOCODB_BASE_URL"].rstrip("/"),
            token=os.environ["NOCODB_TOKEN"],
            base_id=os.environ["NOCODB_BASE_ID"],
            table_name=os.environ["NOCODB_TABLE_NAME"],
        )
    return UploadConfig(
        backend_url=os.environ["BTH_BACKEND_URL"].rstrip("/"),
        backend_token=os.environ["BTH_PRIVATE_API_TOKEN"],
        job_id=args.job_id,
        submitted_after=args.submitted_after,
        timeout=args.timeout,
        dry_run=args.dry_run,
        create_table=args.create_table,
        nocodb=nocodb,
    )
