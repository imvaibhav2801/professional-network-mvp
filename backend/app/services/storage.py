"""S3-compatible object storage adapter. Disabled cleanly until credentials are configured."""
from functools import lru_cache
from typing import BinaryIO
from botocore.exceptions import BotoCoreError, ClientError
import boto3
from app.core.config import settings

class StorageNotConfigured(RuntimeError):
    pass

@lru_cache(maxsize=1)
def _client():
    if not all((settings.object_storage_bucket, settings.object_storage_access_key, settings.object_storage_secret_key)):
        raise StorageNotConfigured("Configure OBJECT_STORAGE_BUCKET, OBJECT_STORAGE_ACCESS_KEY and OBJECT_STORAGE_SECRET_KEY.")
    options = {"service_name": "s3", "region_name": settings.object_storage_region,
        "aws_access_key_id": settings.object_storage_access_key,
        "aws_secret_access_key": settings.object_storage_secret_key}
    if settings.object_storage_endpoint:
        options["endpoint_url"] = settings.object_storage_endpoint
    return boto3.client(**options)

def upload_object(key: str, body: BinaryIO, content_type: str) -> str:
    """Upload bytes under a server-generated key and return that key, never a public URL."""
    if not key or key.startswith("/") or ".." in key.split("/"):
        raise ValueError("Invalid object key")
    try:
        _client().upload_fileobj(body, settings.object_storage_bucket, key,
            ExtraArgs={"ContentType": content_type, "ServerSideEncryption": "AES256"})
        return key
    except (BotoCoreError, ClientError) as exc:
        raise RuntimeError("Object storage upload failed") from exc

def create_download_url(key: str, expires_seconds: int = 300) -> str:
    if not 30 <= expires_seconds <= 3600:
        raise ValueError("Download URL expiry must be between 30 and 3600 seconds")
    try:
        return _client().generate_presigned_url("get_object", Params={"Bucket": settings.object_storage_bucket, "Key": key}, ExpiresIn=expires_seconds)
    except (BotoCoreError, ClientError) as exc:
        raise RuntimeError("Could not create download URL") from exc

def delete_object(key: str) -> None:
    try:
        _client().delete_object(Bucket=settings.object_storage_bucket, Key=key)
    except (BotoCoreError, ClientError) as exc:
        raise RuntimeError("Object storage delete failed") from exc
