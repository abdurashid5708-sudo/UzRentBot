import io
import uuid
from typing import BinaryIO
from PIL import Image
from src.core.storage import get_storage
from src.config import settings


THUMBNAIL_SIZE = (320, 320)
MAX_IMAGE_SIZE = (1920, 1920)


class PhotoService:
    async def process_and_upload(
        self,
        photo_data: bytes,
        apartment_id: uuid.UUID,
        photo_id: uuid.UUID,
        filename: str = "photo.jpg",
    ) -> tuple[str, str]:
        image = Image.open(io.BytesIO(photo_data))
        if image.mode != "RGB":
            image = image.convert("RGB")
        image.thumbnail(MAX_IMAGE_SIZE, Image.LANCZOS)
        original_buffer = io.BytesIO()
        image.save(original_buffer, format="JPEG", quality=85, optimize=True)
        original_buffer.seek(0)
        thumb = image.copy()
        thumb.thumbnail(THUMBNAIL_SIZE, Image.LANCZOS)
        thumb_buffer = io.BytesIO()
        thumb.save(thumb_buffer, format="JPEG", quality=75, optimize=True)
        thumb_buffer.seek(0)
        storage = get_storage()
        bucket = settings.storage_bucket
        original_key = f"apartments/{apartment_id}/{photo_id}_original.jpg"
        thumb_key = f"apartments/{apartment_id}/{photo_id}_thumb.jpg"
        storage.put_object(
            bucket,
            original_key,
            original_buffer,
            length=original_buffer.getbuffer().nbytes,
            content_type="image/jpeg",
        )
        storage.put_object(
            bucket,
            thumb_key,
            thumb_buffer,
            length=thumb_buffer.getbuffer().nbytes,
            content_type="image/jpeg",
        )
        protocol = "https" if settings.storage_use_ssl else "http"
        base_url = f"{protocol}://{settings.storage_endpoint}/{bucket}"
        original_url = f"{base_url}/{original_key}"
        thumb_url = f"{base_url}/{thumb_key}"
        return original_url, thumb_url

    async def upload_from_telegram(
        self,
        telegram_file_id: str,
        apartment_id: uuid.UUID,
        photo_id: uuid.UUID,
    ) -> tuple[str, str]:
        import httpx
        from aiogram import Bot
        bot = Bot(token=settings.bot_token)
        try:
            file = await bot.get_file(telegram_file_id)
            file_bytes = await bot.download_file(file.file_path)
            data = file_bytes.read()
            return await self.process_and_upload(data, apartment_id, photo_id)
        finally:
            await bot.session.close()
