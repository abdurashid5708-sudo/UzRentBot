from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from src.core.database import get_session
from src.models.apartment import Apartment
from src.models.city import City
from src.models.district import District
from src.models.photo import ApartmentPhoto
from pydantic import BaseModel
from typing import Optional
import uuid

router = APIRouter()


class ApartmentResponse(BaseModel):
    id: str
    title_uz: str
    title_ru: str
    title_en: str
    description_uz: Optional[str] = None
    description_ru: Optional[str] = None
    description_en: Optional[str] = None
    price: float
    currency: str
    city_id: int
    district_id: int
    address: Optional[str] = None
    rooms: int
    area: Optional[float] = None
    floor: Optional[int] = None
    total_floors: Optional[int] = None
    tenant_type: str
    status: str
    is_premium: bool
    is_verified: bool
    owner_name: str
    owner_phone: str
    owner_telegram: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    views_count: int
    photos: list[str] = []
    created_at: Optional[str] = None


async def _apartment_to_response(apt: Apartment) -> ApartmentResponse:
    photos = []
    if apt.photos:
        photos = [p.telegram_file_id for p in apt.photos[:5]]
    return ApartmentResponse(
        id=str(apt.id),
        title_uz=apt.title_uz,
        title_ru=apt.title_ru,
        title_en=apt.title_en,
        description_uz=apt.description_uz,
        description_ru=apt.description_ru,
        description_en=apt.description_en,
        price=float(apt.price),
        currency=apt.currency,
        city_id=apt.city_id,
        district_id=apt.district_id,
        address=apt.address,
        rooms=apt.rooms,
        area=apt.area,
        floor=apt.floor,
        total_floors=apt.total_floors,
        tenant_type=apt.tenant_type,
        status=apt.status,
        is_premium=apt.is_premium,
        is_verified=apt.is_verified,
        owner_name=apt.owner_name,
        owner_phone=apt.owner_phone,
        owner_telegram=apt.owner_telegram,
        latitude=apt.latitude,
        longitude=apt.longitude,
        views_count=apt.views_count,
        photos=photos,
        created_at=apt.published_at.isoformat() if apt.published_at else None,
    )


@router.get("/", response_model=list[ApartmentResponse])
async def list_apartments(
    city_id: Optional[int] = Query(None),
    status: str = Query("active"),
    limit: int = Query(20, le=100),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_session),
):
    from src.services.apartment_service import ApartmentService
    service = ApartmentService(db)
    filters = {"status": status}
    if city_id:
        filters["city_id"] = city_id
    apartments, total = await service.search(filters, offset=offset, limit=limit)
    return [await _apartment_to_response(a) for a in apartments]


@router.get("/{apartment_id}", response_model=ApartmentResponse)
async def get_apartment(apartment_id: uuid.UUID, db: AsyncSession = Depends(get_session)):
    from src.services.apartment_service import ApartmentService
    service = ApartmentService(db)
    apt = await service.get_apartment(apartment_id)
    if not apt:
        raise HTTPException(status_code=404, detail="Apartment not found")
    return await _apartment_to_response(apt)


@router.get("/{apartment_id}/increment-view")
async def increment_view(apartment_id: uuid.UUID, db: AsyncSession = Depends(get_session)):
    from src.services.apartment_service import ApartmentService
    service = ApartmentService(db)
    await service.increment_views(apartment_id)
    return {"status": "ok"}
