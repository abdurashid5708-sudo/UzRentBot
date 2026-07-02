from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from src.core.database import get_session
from src.services.apartment_service import ApartmentService
from src.api.routers.apartments import ApartmentResponse, _apartment_to_response
from typing import Optional

router = APIRouter()


@router.get("/", response_model=dict)
async def search_apartments(
    city_id: Optional[int] = Query(None),
    district_id: Optional[int] = Query(None),
    min_price: Optional[float] = Query(None),
    max_price: Optional[float] = Query(None),
    rooms: Optional[int] = Query(None),
    min_area: Optional[float] = Query(None),
    max_area: Optional[float] = Query(None),
    tenant_type: Optional[str] = Query(None),
    is_premium: Optional[bool] = Query(None),
    is_verified: Optional[bool] = Query(None),
    has_elevator: Optional[bool] = Query(None),
    has_air_conditioner: Optional[bool] = Query(None),
    has_parking: Optional[bool] = Query(None),
    has_wifi: Optional[bool] = Query(None),
    is_furnished: Optional[bool] = Query(None),
    smoking_allowed: Optional[bool] = Query(None),
    pets_allowed: Optional[bool] = Query(None),
    sort: str = Query("newest"),
    limit: int = Query(20, le=100),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_session),
):
    filters = {"status": "active", "sort": sort}
    if city_id: filters["city_id"] = city_id
    if district_id: filters["district_id"] = district_id
    if min_price: filters["min_price"] = min_price
    if max_price: filters["max_price"] = max_price
    if rooms: filters["rooms"] = rooms
    if min_area: filters["min_area"] = min_area
    if max_area: filters["max_area"] = max_area
    if tenant_type: filters["tenant_type"] = tenant_type
    if is_premium is not None: filters["is_premium"] = is_premium
    if is_verified is not None: filters["is_verified"] = is_verified
    if has_elevator is not None: filters["has_elevator"] = has_elevator
    if has_air_conditioner is not None: filters["has_air_conditioner"] = has_air_conditioner
    if has_parking is not None: filters["has_parking"] = has_parking
    if has_wifi is not None: filters["has_wifi"] = has_wifi
    if is_furnished is not None: filters["is_furnished"] = is_furnished
    if smoking_allowed is not None: filters["smoking_allowed"] = smoking_allowed
    if pets_allowed is not None: filters["pets_allowed"] = pets_allowed

    service = ApartmentService(db)
    apartments, total = await service.search(filters, offset=offset, limit=limit)
    items = [await _apartment_to_response(a) for a in apartments]
    return {"total": total, "offset": offset, "limit": limit, "items": items}
