import subprocess
import unittest
from datetime import datetime
from pathlib import Path
from unittest import mock

from backups import database

ENV = {
    "POSTGRES_HOST": "postgres",
    "POSTGRES_PORT": "5432",
    "POSTGRES_USER": "app",
    "POSTGRES_PASSWORD": "secret",
    "POSTGRES_DB": "app",
    **{name: "value" for name in database.STORAGE_SETTINGS},
}
MOMENT = datetime(2026, 12, 21, 6, 0, tzinfo=database.TIMEZONE)


class DatabaseBackupTest(unittest.TestCase):
    def test_uploads_the_dump_and_removes_the_local_file(self):
        with mock.patch.object(database.subprocess, "run") as dump, mock.patch.object(database, "storage_client") as storage:
            key = database.run(env=ENV, moment=MOMENT)

        self.assertEqual("app-db/20261221T060000+0900.dump", key)
        path, bucket, uploaded = storage.return_value.upload_file.call_args.args
        self.assertEqual(("value", key), (bucket, uploaded))
        self.assertFalse(Path(path).exists())
        self.assertEqual("secret", dump.call_args.kwargs["env"]["PGPASSWORD"])
        self.assertNotIn("secret", " ".join(dump.call_args.args[0]))

    def test_fails_when_storage_is_not_configured(self):
        with mock.patch.object(database.subprocess, "run") as dump:
            with self.assertRaises(database.BackupNotConfigured):
                database.run(env={**ENV, "BACKUP_S3_BUCKET": ""})

        dump.assert_not_called()

    def test_does_not_upload_when_the_dump_fails(self):
        error = subprocess.CalledProcessError(1, "pg_dump")
        with mock.patch.object(database.subprocess, "run", side_effect=error), mock.patch.object(database, "storage_client") as storage:
            with self.assertRaises(subprocess.CalledProcessError):
                database.run(env=ENV, moment=MOMENT)

        storage.assert_not_called()
