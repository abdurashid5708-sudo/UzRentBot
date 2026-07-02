from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder
from typing import Any


def language_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="🇺🇿 O'zbekcha", callback_data="lang:uz"),
        InlineKeyboardButton(text="🇷🇺 Русский", callback_data="lang:ru"),
        InlineKeyboardButton(text="🇬🇧 English", callback_data="lang:en"),
    )
    return builder.as_markup()


def main_menu_keyboard(is_admin: bool = False, get_text: Any = None, unread_notifications: int = 0) -> InlineKeyboardMarkup:
    t = get_text or (lambda x: x)
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text=t("main_menu.search"), callback_data="menu:search"),
        InlineKeyboardButton(text=t("main_menu.favorites"), callback_data="menu:favorites"),
    )
    notif_text = t("main_menu.notifications")
    if unread_notifications > 0:
        notif_text += f" ({unread_notifications})"
    builder.row(
        InlineKeyboardButton(text=notif_text, callback_data="menu:notifications"),
        InlineKeyboardButton(text=t("main_menu.profile"), callback_data="menu:profile"),
    )
    builder.row(
        InlineKeyboardButton(text=t("main_menu.premium"), callback_data="menu:premium"),
        InlineKeyboardButton(text="🌐 Web App (Tez kunda)", url="https://t.me/your_bot_username/app"),
    )
    builder.row(
        InlineKeyboardButton(text=t("main_menu.feedback"), callback_data="menu:feedback"),
    )
    if is_admin:
        builder.row(
            InlineKeyboardButton(text=t("main_menu.admin_panel"), callback_data="menu:admin"),
        )
    return builder.as_markup()


def admin_menu_keyboard(get_text: Any = None) -> InlineKeyboardMarkup:
    t = get_text or (lambda x: x)
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text=t("admin.add_apartment"), callback_data="admin:add"),
        InlineKeyboardButton(text=t("admin.edit_apartment"), callback_data="admin:edit"),
    )
    builder.row(
        InlineKeyboardButton(text=t("admin.change_status"), callback_data="admin:status"),
        InlineKeyboardButton(text=t("admin.upload_photos"), callback_data="admin:photos"),
    )
    builder.row(
        InlineKeyboardButton(text=t("admin.statistics"), callback_data="admin:stats"),
        InlineKeyboardButton(text=t("admin.broadcast"), callback_data="admin:broadcast"),
    )
    builder.row(
        InlineKeyboardButton(text=t("admin.users"), callback_data="admin:users"),
        InlineKeyboardButton(text=t("admin.reports"), callback_data="admin:reports"),
    )
    builder.row(
        InlineKeyboardButton(text=t("admin.feedback"), callback_data="admin:feedback"),
        InlineKeyboardButton(text=t("admin.languages"), callback_data="admin:cities"),
    )
    builder.row(
        InlineKeyboardButton(text=t("admin.export"), callback_data="admin:export"),
        InlineKeyboardButton(text=t("admin.import"), callback_data="admin:import"),
    )
    builder.row(
        InlineKeyboardButton(text=t("admin.promotions", "🚀 Reklamalar"), callback_data="admin:promotions"),
        InlineKeyboardButton(text=t("admin.analytics", "📊 Analitika"), callback_data="admin:analytics"),
    )
    builder.row(
        InlineKeyboardButton(text="💾 DB Nusxasi (Backup)", callback_data="admin:backup"),
    )
    builder.row(
        InlineKeyboardButton(text=t("common.back"), callback_data="menu:main"),
    )
    return builder.as_markup()


def filter_categories_keyboard(active_count: int = 0, get_text: Any = None) -> InlineKeyboardMarkup:
    t = get_text or (lambda x: x)
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text=t("search.category_location"), callback_data="filter:cat:location"),
        InlineKeyboardButton(text=t("search.category_price"), callback_data="filter:cat:price"),
    )
    builder.row(
        InlineKeyboardButton(text=t("search.category_details"), callback_data="filter:cat:details"),
        InlineKeyboardButton(text=t("search.category_amenities"), callback_data="filter:cat:amenities"),
    )
    builder.row(
        InlineKeyboardButton(text=t("search.category_tenant"), callback_data="filter:cat:tenant"),
        InlineKeyboardButton(text=t("search.category_status"), callback_data="filter:cat:status"),
    )
    builder.row(
        InlineKeyboardButton(text=t("search.reset_all"), callback_data="filter:reset"),
        InlineKeyboardButton(text=t("search.search_now"), callback_data="filter:search"),
    )
    if active_count > 0:
        builder.row(
            InlineKeyboardButton(text="💾 " + t("search.save_search", "Save Search"), callback_data="filter:save"),
        )
    builder.row(
        InlineKeyboardButton(text=t("common.back"), callback_data="menu:main"),
    )
    return builder.as_markup()


def apartment_navigation_keyboard(
    position: int = 0,
    total: int = 0,
    is_favorite: bool = False,
    get_text: Any = None,
    apartment_id: str = "",
) -> InlineKeyboardMarkup:
    t = get_text or (lambda x: x)
    builder = InlineKeyboardBuilder()
    nav_row = []
    if position > 1:
        nav_row.append(InlineKeyboardButton(text="◀️", callback_data=f"nav:prev"))
    nav_row.append(InlineKeyboardButton(text=f"📋 {position}/{total}", callback_data="nav:info"))
    if position < total:
        nav_row.append(InlineKeyboardButton(text="▶️", callback_data=f"nav:next"))
    builder.row(*nav_row)
    builder.row(
        InlineKeyboardButton(text=t("results.contact"), callback_data=f"act:contact:{apartment_id}"),
        InlineKeyboardButton(
            text=t("results.saved") if is_favorite else t("results.save"),
            callback_data=f"act:fav:{apartment_id}",
        ),
    )
    builder.row(
        InlineKeyboardButton(text=t("results.share"), callback_data=f"act:share:{apartment_id}"),
        InlineKeyboardButton(text=t("results.location"), callback_data=f"act:loc:{apartment_id}"),
    )
    builder.row(
        InlineKeyboardButton(text=t("results.report"), callback_data=f"act:report:{apartment_id}"),
    )
    builder.row(
        InlineKeyboardButton(text=t("results.back_to_filters"), callback_data="nav:back"),
        InlineKeyboardButton(text=t("results.close"), callback_data="nav:close"),
    )
    return builder.as_markup()


def city_keyboard(cities: list, get_text: Any = None, lang: str = "uz") -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for city in cities:
        name = getattr(city, f"name_{lang}", None) or city.name_uz
        builder.row(
            InlineKeyboardButton(
                text=f"🏙 {name}",
                callback_data=f"flt:city:{city.id}",
            )
        )
    builder.row(InlineKeyboardButton(text="🔙", callback_data="filter:cat:back"))
    return builder.as_markup()


def district_keyboard(districts: list, get_text: Any = None, lang: str = "uz") -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for district in districts:
        name = getattr(district, f"name_{lang}", None) or district.name_uz
        builder.row(
            InlineKeyboardButton(
                text=f"📍 {name}",
                callback_data=f"flt:district:{district.id}",
            )
        )
    builder.row(InlineKeyboardButton(text="🔙", callback_data="filter:cat:location"))
    return builder.as_markup()


def rooms_keyboard(get_text: Any = None) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    rooms = [("1", "1"), ("2", "2"), ("3", "3"), ("4", "4"), ("5+", "5")]
    builder.row(*[InlineKeyboardButton(text=r, callback_data=f"flt:rooms:{v}") for r, v in rooms])
    builder.row(InlineKeyboardButton(text="🔙", callback_data="filter:cat:back"))
    return builder.as_markup()


def tenant_type_keyboard(get_text: Any = None) -> InlineKeyboardMarkup:
    t = get_text or (lambda x: x)
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text=t("search.tenant_family"), callback_data="flt:tenant:family"),
        InlineKeyboardButton(text=t("search.tenant_students"), callback_data="flt:tenant:students"),
    )
    builder.row(
        InlineKeyboardButton(text=t("search.tenant_girls"), callback_data="flt:tenant:girls"),
        InlineKeyboardButton(text=t("search.tenant_boys"), callback_data="flt:tenant:boys"),
    )
    builder.row(
        InlineKeyboardButton(text=t("search.tenant_anyone"), callback_data="flt:tenant:anyone"),
    )
    builder.row(InlineKeyboardButton(text="🔙", callback_data="filter:cat:back"))
    return builder.as_markup()


def yes_no_keyboard(callback_prefix: str, get_text: Any = None) -> InlineKeyboardMarkup:
    t = get_text or (lambda x: x)
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text=t("common.yes"), callback_data=f"{callback_prefix}:yes"),
        InlineKeyboardButton(text=t("common.no"), callback_data=f"{callback_prefix}:no"),
    )
    builder.row(InlineKeyboardButton(text="🔙", callback_data="filter:cat:back"))
    return builder.as_markup()
