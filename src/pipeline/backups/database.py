import os
import subprocess
import tempfile
from datetime import datetime
from zoneinfo import ZoneInfo

import boto3
from botocore.config import Config

STORAGE_SETTINGS = (
    "BACKUP_S3_ENDPOINT",
    "BACKUP_S3_REGION",
    "BACKUP_S3_BUCKET",
    "BACKUP_S3_ACCESS_KEY",
    "BACKUP_S3_SECRET_KEY",
)
TIMEZONE = ZoneInfo("Asia/Seoul")


class BackupNotConfigured(Exception):
    pass


def object_key(moment):
    return f"app-db/{moment:%Y%m%dT%H%M%S%z}.dump"


def dump(path, env):
    command = [
        "pg_dump",
        "--format=custom",
        f"--file={path}",
        f"--host={env['POSTGRES_HOST']}",
        f"--port={env['POSTGRES_PORT']}",
        f"--username={env['POSTGRES_USER']}",
        env["POSTGRES_DB"],
    ]
    subprocess.run(command, env={**os.environ, "PGPASSWORD": env["POSTGRES_PASSWORD"]}, check=True)


def storage_client(env):
    return boto3.client(
        "s3",
        endpoint_url=env["BACKUP_S3_ENDPOINT"],
        region_name=env["BACKUP_S3_REGION"],
        aws_access_key_id=env["BACKUP_S3_ACCESS_KEY"],
        aws_secret_access_key=env["BACKUP_S3_SECRET_KEY"],
        config=Config(
            signature_version="s3v4",
            s3={"addressing_style": "path"},
            request_checksum_calculation="when_required",
            response_checksum_validation="when_required",
        ),
    )


def run(env=None, moment=None):
    env = os.environ if env is None else env
    missing = [name for name in STORAGE_SETTINGS if not env.get(name)]
    if missing:
        raise BackupNotConfigured(f"백업 저장소 설정이 없습니다: {', '.join(missing)}")
    key = object_key(moment or datetime.now(TIMEZONE))
    with tempfile.TemporaryDirectory() as folder:
        path = os.path.join(folder, "app.dump")
        dump(path, env)
        storage_client(env).upload_file(path, env["BACKUP_S3_BUCKET"], key)
    return key
