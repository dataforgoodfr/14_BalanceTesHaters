import json
from collections.abc import Mapping, Sequence
from typing import Any

import requests


def response_json(response: requests.Response) -> Any:
    """Keep API validation details when raising an HTTP error."""
    try:
        response.raise_for_status()
    except requests.HTTPError as exc:
        detail = response.text[:2000].strip()
        raise requests.HTTPError(
            f"{exc}; response: {detail}" if detail else str(exc),
            response=response,
            request=response.request,
        ) from exc
    return response.json()


class NocoDBService:
    def __init__(self, nocodb_url: str, token: str, base_id: str, timeout: float = 30):
        self.nocodb_url = nocodb_url
        self.token = token
        self.base_id = base_id
        self.timeout = timeout

    def create_record(self, table_id: str, data: dict[str, Any]) -> dict[str, Any]:
        url = f"{self.nocodb_url}/api/v3/data/{self.base_id}/{table_id}/records"
        headers = {"accept": "application/json", "xc-token": self.token}
        payload = {"fields": data}
        response = requests.post(
            url, headers=headers, json=payload, timeout=self.timeout
        )
        return response_json(response)

    def get_records(
        self,
        table_id: str,
        limit: int | None = None,
        offset: int | None = None,
        where_str: str | None = None,
        fields: list[str] | None = None,
        page: int | None = None,
        page_size: int | None = None,
    ) -> dict[str, Any]:
        url = f"{self.nocodb_url}/api/v3/data/{self.base_id}/{table_id}/records"
        headers = {"accept": "application/json", "xc-token": self.token}
        params = {}
        if limit is not None:
            params["limit"] = limit
        if offset is not None:
            params["offset"] = offset
        if page is not None:
            params["page"] = page
        if page_size is not None:
            params["pageSize"] = page_size
        if where_str is not None:
            params["where"] = where_str
        if fields is not None:
            params["fields"] = json.dumps(fields)
        response = requests.get(
            url, headers=headers, params=params, timeout=self.timeout
        )
        return response_json(response)

    def get_table_info(self, table_id: str) -> dict[str, Any]:
        """Fetch table metadata from NocoDB."""
        url = f"{self.nocodb_url}/api/v3/meta/bases/{self.base_id}/tables/{table_id}"
        headers = {"accept": "application/json", "xc-token": self.token}

        response = requests.get(url, headers=headers, timeout=self.timeout)
        return response_json(response)

    def count_records(self, table_id: str, where_str: str | None = None) -> int:
        """Count the number of records in a NocoDB table."""
        url = f"{self.nocodb_url}/api/v3/data/{self.base_id}/{table_id}/count"
        headers = {"accept": "application/json", "xc-token": self.token}
        params = {}
        if where_str is not None:
            params["where"] = where_str

        response = requests.get(
            url, headers=headers, params=params, timeout=self.timeout
        )
        data = response_json(response)
        return data.get("count", 0)

    def update_record(
        self, table_id: str, record_id: str | int, data: dict[str, Any]
    ) -> dict[str, Any]:
        """Patch only supplied fields, preserving annotations and the primary key."""
        url = f"{self.nocodb_url}/api/v3/data/{self.base_id}/{table_id}/records"
        response = requests.patch(
            url,
            headers={"accept": "application/json", "xc-token": self.token},
            json={"id": record_id, "fields": data},
            timeout=self.timeout,
        )
        return response_json(response)

    def iter_records(self, table_id: str, fields: list[str] | None = None):
        page_number = 1
        while True:
            page = self.get_records(
                table_id, page=page_number, page_size=100, fields=fields
            )
            records = page["records"]
            yield from records
            if not page.get("next"):
                break
            if not records:
                raise ValueError("NocoDB returned an empty page with a next page")
            page_number += 1

    def create_field(self, table_id: str, field: Mapping[str, Any]) -> dict[str, Any]:
        url = f"{self.nocodb_url}/api/v3/meta/bases/{self.base_id}/tables/{table_id}/fields"
        response = requests.post(
            url,
            headers={"accept": "application/json", "xc-token": self.token},
            json=dict(field),
            timeout=self.timeout,
        )
        return response_json(response)

    def list_tables(self) -> list[dict[str, Any]]:
        """The v3 metadata endpoint returns all tables in this base."""
        url = f"{self.nocodb_url}/api/v3/meta/bases/{self.base_id}/tables"
        response = requests.get(
            url,
            headers={"accept": "application/json", "xc-token": self.token},
            timeout=self.timeout,
        )
        return response_json(response)["list"]

    def create_table(
        self, title: str, fields: Sequence[Mapping[str, Any]]
    ) -> dict[str, Any]:
        """NocoDB creates the generated primary key; callers supply other fields."""
        url = f"{self.nocodb_url}/api/v3/meta/bases/{self.base_id}/tables"
        response = requests.post(
            url,
            headers={"accept": "application/json", "xc-token": self.token},
            json={"title": title, "fields": [dict(field) for field in fields]},
            timeout=self.timeout,
        )
        return response_json(response)
