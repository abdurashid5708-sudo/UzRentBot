from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from src.core.database import get_session
from src.models.city import City
from src.models.district import District
from pydantic import BaseModel
from typing import Optional

router = APIRouter()


class CityResponse(BaseModel):
    id: int
    name_uz: str
    name_ru: str
    name_en: str
    is_active: bool
    sort_order: int


class DistrictResponse(BaseModel):
    id: int
    city_id: int
    name_uz: str
    name_ru: str
    name_en: str
    is_active: bool


@router.get("/cities", response_model=list[CityResponse])
async def list_cities(
    lang: Optional[str] = Query(None),
    db: AsyncSession = Depends(get_session),
):
    result = await db.execute(
        select(City).where(City.is_active == True).order_by(City.sort_order)
    )
    cities = result.scalars().all()
    return [CityResponse(
        id=c.id,
        name_uz=c.name_uz,
        name_ru=c.name_ru,
        name_en=c.name_en,
        is_active=c.is_active,
        sort_order=c.sort_order,
    ) for c in cities]


@router.get("/cities/{city_id}/districts", response_model=list[DistrictResponse])
async def list_districts(
    city_id: int,
    db: AsyncSession = Depends(get_session),
):
    result = await db.execute(
        select(District)
        .where(District.city_id == city_id, District.is_active == True)
        .order_by(District.sort_order)
    )
    districts = result.scalars().all()
    return [DistrictResponse(
        id=d.id,
        city_id=d.city_id,
        name_uz=d.name_uz,
        name_ru=d.name_ru,
        name_en=d.name_en,
        is_active=d.is_active,
    ) for d in districts]
