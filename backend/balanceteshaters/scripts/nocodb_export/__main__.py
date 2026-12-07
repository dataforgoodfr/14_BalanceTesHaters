"""Export backend captures to NocoDB without replacing other captures or labels."""

import json
import sys
from collections.abc import Callable, Iterable, Iterator
from datetime import datetime
from urllib.parse import quote

import requests
from balanceteshaters.services.nocodb import NocoDBService

from .config import parse_config, parse_export_date
from .noco_table_schema import prepare_schema
from .uploader import upload_jobs


def completed_jobs_since(jobs: list[dict], since: datetime) -> list[dict]:
    selected = [
        job
        for job in jobs
        if job["status"] == "COMPLETED"
        and parse_export_date(job["submitted_at"]) >= since
    ]
    # The earliest capture wins when several jobs contain the same platform key.
    return sorted(
        selected, key=lambda job: (parse_export_date(job["submitted_at"]), job["id"])
    )


def iter_job_exports(
    jobs: Iterable[dict],
    get_backend: Callable[[str], dict],
    failed_jobs: list[str],
) -> Iterator[dict]:
    """Fetch batch exports lazily, reporting failures and continuing the batch."""
    for job in jobs:
        try:
            print(f"Exporting job {job['id']} submitted at {job['submitted_at']}")
            yield get_backend(f"/{job['id']}/export")
        except (requests.RequestException, ValueError, KeyError, TypeError) as exc:
            failed_jobs.append(job["id"])
            print(f"Failed to export job {job['id']}: {exc}", file=sys.stderr)


def main(argv: list[str] | None = None) -> int:
    config = parse_config(argv)
    try:
        headers = {"x-token": config.backend_token}

        def get_backend(path):
            response = requests.get(
                f"{config.backend_url}/classification{path}",
                headers=headers,
                timeout=config.timeout,
            )
            response.raise_for_status()
            return response.json()

        nocodb = config.nocodb
        if nocodb is None:
            for job in get_backend("/"):
                print(
                    f"{job['id']} @ {job['submitted_at']}: {job['title']} ({job['status']})"
                )
            return 0

        failed_jobs: list[str] = []
        captures: Iterable[dict]
        if config.job_id:
            captures = [get_backend(f"/{config.job_id}/export")]
        elif config.submitted_after is not None:
            selected = completed_jobs_since(get_backend("/"), config.submitted_after)
            if not selected:
                print("No completed jobs match the submission date filter.")
                return 0
            print(f"Selected {len(selected)} completed jobs, oldest first.")
            captures = iter_job_exports(selected, get_backend, failed_jobs)
        else:
            raise ValueError("An export requires a job ID or submission date")

        service = NocoDBService(
            nocodb_url=nocodb.url,
            token=nocodb.token,
            base_id=nocodb.base_id,
            timeout=config.timeout,
        )
        table_id, existing_columns = prepare_schema(
            service,
            nocodb.table_name,
            dry_run=config.dry_run,
            create_table=config.create_table,
        )
        counts = upload_jobs(
            service,
            table_id,
            captures,
            existing_columns=existing_columns,
            dry_run=config.dry_run,
        )
        print(f"{'Dry run: ' if config.dry_run else ''}{json.dumps(counts)}")
        if failed_jobs:
            print(
                f"Failed jobs ({len(failed_jobs)}): {', '.join(failed_jobs)}",
                file=sys.stderr,
            )
        print(f"Target table: {nocodb.table_name}")
        base_url = (
            f"{nocodb.url.rstrip('/')}/dashboard/#/nc/{quote(nocodb.base_id, safe='')}"
        )
        if table_id is not None:
            print(f"Open in NocoDB: {base_url}/{quote(table_id, safe='')}")
        else:
            print("Table creation planned (dry run).")
            print(f"Open base in NocoDB: {base_url}")
        return 1 if counts["failed"] or failed_jobs else 0
    except (requests.RequestException, ValueError, KeyError, TypeError) as exc:
        print(f"Export failed: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
