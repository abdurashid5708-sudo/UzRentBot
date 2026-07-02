from datetime import datetime
from typing import Any
from src.models.apartment import Apartment


def format_price(price: float, currency: str = "USD") -> str:
    return f"${price:,.0f}"


def format_currency(price: float, currency: str = "USD") -> str:
    return format_price(price, currency)


def format_date(dt: datetime | None) -> str:
    if dt is None:
        return ""
    return dt.strftime("%d.%m.%Y")


def get_rooms_label(rooms: int, lang: str = "uz") -> str:
    labels = {
        "uz": {1: "1 xona", 2: "2 xona", 3: "3 xona", 4: "4 xona", 5: "5+ xona"},
        "ru": {1: "1 комн", 2: "2 комн", 3: "3 комн", 4: "4 комн", 5: "5+ комн"},
        "en": {1: "1 room", 2: "2 rooms", 3: "3 rooms", 4: "4 rooms", 5: "5+ rooms"},
    }
    return labels.get(lang, labels["en"]).get(rooms, f"{rooms} rooms")


def format_apartment_short(apartment: Apartment, lang: str = "uz") -> str:
    city = apartment.city.name_uz if apartment.city else ""
    district = apartment.district.name_uz if apartment.district else ""
    floor_labels = {"uz": "qavat", "ru": "эт", "en": "fl"}
    fl = floor_labels.get(lang, "fl")
    lines = [
        f"💰 {format_price(apartment.price, apartment.currency)}",
        f"📍 {district}, {apartment.address or ''}",
        f"🛏 {get_rooms_label(apartment.rooms, lang)} | 📐 {apartment.area or '?'} m² | 🏢 {apartment.floor or '?'}/{apartment.total_floors or '?'} {fl}",
    ]
    return "\n".join(lines)


def format_apartment_card(apartment: Apartment, position: int = 0, total: int = 0, lang: str = "uz") -> str:
    city = apartment.city.name_uz if apartment.city else ""
    district_name = apartment.district.name_uz if apartment.district else ""
    title = getattr(apartment, f"title_{lang}", apartment.title_uz)
    desc = getattr(apartment, f"description_{lang}", apartment.description_uz)
    features = []

    def yesno(val: bool, lang: str) -> str:
        if lang == "uz":
            return "Ha" if val else "Yo'q"
        elif lang == "ru":
            return "Да" if val else "Нет"
        return "Yes" if val else "No"

    tenant_labels = {
        "uz": {"family": "Oila", "students": "Talabalar", "girls": "Qizlar", "boys": "Yigitlar", "anyone": "Har kim"},
        "ru": {"family": "Семья", "students": "Студенты", "girls": "Девушки", "boys": "Парни", "anyone": "Все"},
        "en": {"family": "Family", "students": "Students", "girls": "Girls", "boys": "Boys", "anyone": "Anyone"},
    }
    status_labels = {
        "uz": {"active": "Faol", "rented": "Ijaraga berilgan", "reserved": "Band qilingan", "hidden": "Yashirin"},
        "ru": {"active": "Активно", "rented": "Сдано", "reserved": "Забронировано", "hidden": "Скрыто"},
        "en": {"active": "Active", "rented": "Rented", "reserved": "Reserved", "hidden": "Hidden"},
    }
    section_labels = {
        "uz": {"tenant": "Ijarachi", "added": "Qo'shilgan", "description": "Ta'rif", "amenities": "Qulayliklar", "status": "Holat", "per_month": "oy", "floor": "qavat"},
        "ru": {"tenant": "Арендатор", "added": "Добавлено", "description": "Описание", "amenities": "Удобства", "status": "Статус", "per_month": "мес", "floor": "этаж"},
        "en": {"tenant": "Tenant", "added": "Added", "description": "Description", "amenities": "Amenities", "status": "Status", "per_month": "month", "floor": "floor"},
    }
    amenity_labels = {
        "uz": {"smoking": "Chekish", "pets": "Hayvonlar", "parking": "To'xtash joyi", "elevator": "Lift", "ac": "Konditsioner", "wifi": "WiFi", "furnished": "Mebel", "kitchen": "Oshxona", "washing": "Kir yuvish", "tv": "TV", "heating": "Isitish"},
        "ru": {"smoking": "Курение", "pets": "Животные", "parking": "Парковка", "elevator": "Лифт", "ac": "Кондиционер", "wifi": "WiFi", "furnished": "Мебель", "kitchen": "Кухня", "washing": "Стирка", "tv": "TV", "heating": "Отопление"},
        "en": {"smoking": "Smoking", "pets": "Pets", "parking": "Parking", "elevator": "Elevator", "ac": "A/C", "wifi": "WiFi", "furnished": "Furnished", "kitchen": "Kitchen", "washing": "Washing", "tv": "TV", "heating": "Heating"},
    }
    sl = section_labels.get(lang, section_labels["en"])
    al = amenity_labels.get(lang, amenity_labels["en"])
    tenant = tenant_labels.get(lang, tenant_labels["en"]).get(apartment.tenant_type, apartment.tenant_type)
    status_text = status_labels.get(lang, status_labels["en"]).get(apartment.status, apartment.status)
    lines = []
    if apartment.is_premium:
        lines.append("⭐ PREMIUM")
    if apartment.is_verified:
        lines.append("🟢 VERIFIED")
    lines.append(f"🏢 *{title}*")
    lines.append(f"📍 {district_name}, {apartment.address or ''}")
    lines.append(f"💰 *{format_price(apartment.price, apartment.currency)}* /{sl['per_month']}")
    lines.append(f"🛏 {get_rooms_label(apartment.rooms, lang)} | 📐 {apartment.area or '?'} m²")
    lines.append(f"🏢 {apartment.floor or '?'}/{apartment.total_floors or '?'} {sl['floor']}")
    lines.append(f"👨 *{sl['tenant']}:* {tenant}")
    lines.append(f"📅 *{sl['added']}:* {format_date(apartment.published_at)}")
    lines.append("")
    if desc:
        lines.append(f"📝 *{sl['description']}:*")
        lines.append(desc[:300])
        lines.append("")
    amenity_pairs = [
        (f"🚬 {al['smoking']}", apartment.smoking_allowed),
        (f"🐶 {al['pets']}", apartment.pets_allowed),
        (f"🅿 {al['parking']}", apartment.has_parking),
        (f"🛗 {al['elevator']}", apartment.has_elevator),
        (f"❄ {al['ac']}", apartment.has_air_conditioner),
        (f"🛜 {al['wifi']}", apartment.has_wifi),
        (f"🛋 {al['furnished']}", apartment.is_furnished),
        (f"🍳 {al['kitchen']}", apartment.has_kitchen),
        (f"🧺 {al['washing']}", apartment.has_washing_machine),
        (f"📺 {al['tv']}", apartment.has_tv),
        (f"🔥 {al['heating']}", apartment.has_heating),
    ]
    active_amenities = [f"{label}: {yesno(val, lang)}" for label, val in amenity_pairs if val]
    if active_amenities:
        lines.append(f"🔧 *{sl['amenities']}:*")
        lines.append(" | ".join(active_amenities))
        lines.append("")
    lines.append(f"📌 *{sl['status']}:* {status_text}")
    if total > 0:
        lines.append(f"———  {position}/{total}  ———")
    return "\n".join(lines)
