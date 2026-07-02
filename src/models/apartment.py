import uuid
from datetime import datetime, timezone
from sqlalchemy import (
    Boolean, DateTime, DECIMAL, Float, ForeignKey, Integer,
    String, Text, BigInteger, func,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship
from src.models.base import Base, TimestampMixin
from src.models.types import TSVector


class Apartment(Base, TimestampMixin):
    __tablename__ = "apartments"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    title_uz: Mapped[str] = mapped_column(String(255), nullable=False)
    title_ru: Mapped[str] = mapped_column(String(255), nullable=False)
    title_en: Mapped[str] = mapped_column(String(255), nullable=False)
    description_uz: Mapped[str | None] = mapped_column(Text, nullable=True)
    description_ru: Mapped[str | None] = mapped_column(Text, nullable=True)
    description_en: Mapped[str | None] = mapped_column(Text, nullable=True)

    price: Mapped[float] = mapped_column(DECIMAL(15, 2), nullable=False, index=True)
    currency: Mapped[str] = mapped_column(String(3), nullable=False, default="UZS")

    city_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("cities.id"), nullable=False, index=True
    )
    district_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("districts.id"), nullable=False, index=True
    )
    complex_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("apartment_complexes.id"), nullable=True
    )
    address: Mapped[str | None] = mapped_column(String(500), nullable=True)
    latitude: Mapped[float | None] = mapped_column(DECIMAL(10, 7), nullable=True)
    longitude: Mapped[float | None] = mapped_column(DECIMAL(10, 7), nullable=True)

    rooms: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    bathrooms: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    area: Mapped[float | None] = mapped_column(Float, nullable=True)
    floor: Mapped[int | None] = mapped_column(Integer, nullable=True)
    total_floors: Mapped[int | None] = mapped_column(Integer, nullable=True)

    building_type: Mapped[str | None] = mapped_column(String(50), nullable=True)
    condition: Mapped[str | None] = mapped_column(String(50), nullable=True)
    renovation_year: Mapped[int | None] = mapped_column(Integer, nullable=True)
    bathroom_type: Mapped[str | None] = mapped_column(String(20), nullable=True)
    has_balcony: Mapped[bool] = mapped_column(Boolean, default=False)
    balcony_type: Mapped[str | None] = mapped_column(String(30), nullable=True)
    near_metro: Mapped[bool] = mapped_column(Boolean, default=False)
    metro_station: Mapped[str | None] = mapped_column(String(100), nullable=True)
    has_gas: Mapped[bool] = mapped_column(Boolean, default=True)
    heating_type: Mapped[str | None] = mapped_column(String(30), nullable=True)
    water_heater_type: Mapped[str | None] = mapped_column(String(30), nullable=True)

    is_furnished: Mapped[bool] = mapped_column(Boolean, default=False)
    has_internet: Mapped[bool] = mapped_column(Boolean, default=False)
    has_wifi: Mapped[bool] = mapped_column(Boolean, default=False)
    has_tv: Mapped[bool] = mapped_column(Boolean, default=False)
    has_washing_machine: Mapped[bool] = mapped_column(Boolean, default=False)
    has_air_conditioner: Mapped[bool] = mapped_column(Boolean, default=False)
    ac_count: Mapped[int] = mapped_column(Integer, default=0)
    has_heating: Mapped[bool] = mapped_column(Boolean, default=True)
    has_parking: Mapped[bool] = mapped_column(Boolean, default=False)
    parking_type: Mapped[str | None] = mapped_column(String(30), nullable=True)
    has_elevator: Mapped[bool] = mapped_column(Boolean, default=False)
    has_kitchen: Mapped[bool] = mapped_column(Boolean, default=False)
    has_kitchen_furniture: Mapped[bool] = mapped_column(Boolean, default=False)

    smoking_allowed: Mapped[bool] = mapped_column(Boolean, default=False)
    pets_allowed: Mapped[bool] = mapped_column(Boolean, default=False)
    pet_types: Mapped[str | None] = mapped_column(String(50), nullable=True)
    tenant_type: Mapped[str] = mapped_column(String(30), nullable=False, default="anyone")
    min_rental_period: Mapped[str] = mapped_column(String(30), default="any")
    entry_type: Mapped[str | None] = mapped_column(String(30), nullable=True)

    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="active", index=True
    )
    is_premium: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    is_verified: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    is_pinned: Mapped[bool] = mapped_column(Boolean, default=False)

    views_count: Mapped[int] = mapped_column(Integer, default=0)
    favorites_count: Mapped[int] = mapped_column(Integer, default=0)
    shares_count: Mapped[int] = mapped_column(Integer, default=0)
    reports_count: Mapped[int] = mapped_column(Integer, default=0)

    owner_name: Mapped[str] = mapped_column(String(255), nullable=False)
    owner_phone: Mapped[str] = mapped_column(String(20), nullable=False)
    owner_telegram: Mapped[str | None] = mapped_column(String(255), nullable=True)

    admin_notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    search_vector: Mapped[str | None] = mapped_column(
        TSVector, nullable=True
    )

    published_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    city = relationship("City", back_populates="apartments")
    district = relationship("District", back_populates="apartments")
    complex = relationship("ApartmentComplex", back_populates="apartments")
    photos = relationship(
        "ApartmentPhoto", back_populates="apartment",
        cascade="all, delete-orphan", order_by="ApartmentPhoto.sort_order"
    )
    favorites = relationship("Favorite", back_populates="apartment", cascade="all, delete-orphan")
    reports = relationship("Report", back_populates="apartment", cascade="all, delete-orphan")
    promotions = relationship("PaidPromotion", back_populates="apartment", cascade="all, delete-orphan")
