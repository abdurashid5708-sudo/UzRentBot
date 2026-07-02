from minio import Minio
from src.config import settings

_storage_client: Minio | None = None


def get_storage() -> Minio:
    global _storage_client
    if _storage_client is None:
        _storage_client = Minio(
            endpoint=settings.storage_endpoint,
            access_key=settings.storage_access_key,
            secret_key=settings.storage_secret_key,
            secure=settings.storage_use_ssl,
            region=settings.storage_region,
        )
        bucket = settings.storage_bucket
        try:
            if not _storage_client.bucket_exists(bucket):
                _storage_client.make_bucket(bucket)
        except Exception as e:
            from loguru import logger
            logger.warning(f"Could not connect to MinIO: {e}. Running without S3 storage.")
    return _storage_client


async def init_storage() -> None:
    get_storage()


async def close_storage() -> None:
    global _storage_client
    _storage_client = None
