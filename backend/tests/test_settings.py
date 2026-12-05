import os
import unittest
from unittest.mock import patch

from balanceteshaters.infra.settings import Settings


class SettingsTest(unittest.TestCase):
    def settings_environment(self, **overrides):
        environment = {
            "BTH_LOGGING_CONFIGURATION_FILE": "logging.ini",
            "BTH_PRIVATE_API_TOKEN": "private-token",
            "BTH_PUBLIC_API_TOKEN": "public-token",
            **overrides,
        }
        return patch.dict(os.environ, environment, clear=True)

    def test_prefers_clever_cloud_addon_uri_over_stale_bth_dsn(self):
        with self.settings_environment(
            BTH_PG_DSN="postgresql+asyncpg://old-host/db",
            POSTGRESQL_ADDON_URI="postgresql://user:password@new-host:50014/db",
        ):
            settings = Settings(_env_file=None)

        self.assertEqual(
            settings.pg_dsn,
            "postgresql+asyncpg://user:password@new-host:50014/db",
        )

    def test_uses_local_bth_dsn_without_addon_uri(self):
        with self.settings_environment(
            BTH_PG_DSN="postgresql+asyncpg://localhost:5432/bth",
        ):
            settings = Settings(_env_file=None)

        self.assertEqual(settings.pg_dsn, "postgresql+asyncpg://localhost:5432/bth")


if __name__ == "__main__":
    unittest.main()
