from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder
from typing import Any

from src.models.report import Report
from src.models.user import User


def status_change_keyboard(get_text: Any = None) -> InlineKeyboardMarkup:
    t = get_text or (lambda x: x)
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="✅ Faol", callback_data="adm_status:active"),
        InlineKeyboardButton(text="🚫 Ijaraga berilgan", callback_data="adm_status:rented"),
    )
    builder.row(
        InlineKeyboardButton(text="⏳ Band qilingan", callback_data="adm_status:reserved"),
        InlineKeyboardButton(text="❌ Nofaol", callback_data="adm_status:inactive"),
    )
    builder.row(InlineKeyboardButton(text="🔙", callback_data="menu:admin"))
    return builder.as_markup()


def reports_list_keyboard(reports: list[Report], page: int = 0, get_text: Any = None) -> InlineKeyboardMarkup:
    t = get_text or (lambda x: x)
    builder = InlineKeyboardBuilder()
    for r in reports[:5]:
        label = f"🚩 {str(r.id)[:8]}... — {r.reason}"
        builder.row(InlineKeyboardButton(text=label, callback_data=f"adm_rpt:view:{r.id}"))
    nav = []
    if page > 0:
        nav.append(InlineKeyboardButton(text="◀️", callback_data=f"adm_rpt:page:{page-1}"))
    nav.append(InlineKeyboardButton(text="🔙", callback_data="menu:admin"))
    if len(reports) > 5:
        nav.append(InlineKeyboardButton(text="▶️", callback_data=f"adm_rpt:page:{page+1}"))
    builder.row(*nav)
    return builder.as_markup()


def report_detail_keyboard(report_id: str, get_text: Any = None) -> InlineKeyboardMarkup:
    t = get_text or (lambda x: x)
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="✅ Hal qilingan", callback_data=f"adm_rpt:resolve:{report_id}"),
        InlineKeyboardButton(text="❌ Rad etish", callback_data=f"adm_rpt:dismiss:{report_id}"),
    )
    builder.row(
        InlineKeyboardButton(text="👁 Ko'rish", callback_data=f"adm_rpt:apartment:{report_id}"),
        InlineKeyboardButton(text="🔙", callback_data="adm_rpt:list:0"),
    )
    return builder.as_markup()


def user_management_keyboard(get_text: Any = None) -> InlineKeyboardMarkup:
    t = get_text or (lambda x: x)
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="🔍 Foydalanuvchini qidirish", callback_data="adm_usr:search"))
    builder.row(InlineKeyboardButton(text="👥 Barcha userlar", callback_data="adm_usr:list:0"))
    builder.row(InlineKeyboardButton(text="🔙", callback_data="menu:admin"))
    return builder.as_markup()


def user_action_keyboard(user: User, get_text: Any = None) -> InlineKeyboardMarkup:
    t = get_text or (lambda x: x)
    builder = InlineKeyboardBuilder()
    if user.is_blocked:
        builder.row(InlineKeyboardButton(text="✅ Blokdan chiqarish", callback_data=f"adm_usr:unblock:{user.telegram_id}"))
    else:
        builder.row(InlineKeyboardButton(text="🚫 Bloklash", callback_data=f"adm_usr:block:{user.telegram_id}"))
    admin_toggle = "❌ Adminlikni olib tashlash" if user.is_admin else "✅ Admin qilish"
    builder.row(InlineKeyboardButton(text=admin_toggle, callback_data=f"adm_usr:admin:{user.telegram_id}"))
    builder.row(InlineKeyboardButton(text="🔙", callback_data="adm_usr:search"))
    return builder.as_markup()


def users_list_keyboard(users: list[User], page: int = 0, get_text: Any = None) -> InlineKeyboardMarkup:
    t = get_text or (lambda x: x)
    builder = InlineKeyboardBuilder()
    for u in users[:10]:
        status = "🔴" if u.is_blocked else "🟢"
        label = f"{status} {u.first_name[:15]} (@{u.username or '—'})"
        builder.row(InlineKeyboardButton(text=label, callback_data=f"adm_usr:detail:{u.telegram_id}"))
    nav = []
    if page > 0:
        nav.append(InlineKeyboardButton(text="◀️", callback_data=f"adm_usr:list:{page-1}"))
    nav.append(InlineKeyboardButton(text="🔙", callback_data="menu:admin"))
    if len(users) > 10:
        nav.append(InlineKeyboardButton(text="▶️", callback_data=f"adm_usr:list:{page+1}"))
    if nav:
        builder.row(*nav)
    return builder.as_markup()


def broadcast_keyboard(get_text: Any = None) -> InlineKeyboardMarkup:
    t = get_text or (lambda x: x)
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="📤 Yuborish", callback_data="adm_brd:send"))
    builder.row(InlineKeyboardButton(text="❌ Bekor qilish", callback_data="menu:admin"))
    return builder.as_markup()


def cities_management_keyboard(cities: list, lang: str = "uz", get_text: Any = None) -> InlineKeyboardMarkup:
    t = get_text or (lambda x: x)
    builder = InlineKeyboardBuilder()
    for c in cities:
        name = getattr(c, f"name_{lang}", None) or c.name_uz
        label = f"🏙 {name}"
        builder.row(InlineKeyboardButton(text=label, callback_data=f"adm_city:edit:{c.id}"))
    builder.row(InlineKeyboardButton(text="➕ Yangi shahar", callback_data="adm_city:add"))
    builder.row(InlineKeyboardButton(text="🔙", callback_data="menu:admin"))
    return builder.as_markup()


def city_edit_keyboard(city_id: int, get_text: Any = None) -> InlineKeyboardMarkup:
    t = get_text or (lambda x: x)
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="✏️ Nomi (UZ)", callback_data=f"adm_city:edit_name_uz:{city_id}"))
    builder.row(InlineKeyboardButton(text="✏️ Nomi (RU)", callback_data=f"adm_city:edit_name_ru:{city_id}"))
    builder.row(InlineKeyboardButton(text="✏️ Nomi (EN)", callback_data=f"adm_city:edit_name_en:{city_id}"))
    builder.row(InlineKeyboardButton(text="📍 Tumanlar", callback_data=f"adm_city:districts:{city_id}"))
    builder.row(InlineKeyboardButton(text="❌ O'chirish", callback_data=f"adm_city:delete:{city_id}"))
    builder.row(InlineKeyboardButton(text="🔙", callback_data="adm_city:list"))
    return builder.as_markup()


def districts_list_keyboard(districts: list, city_id: int, lang: str = "uz", get_text: Any = None) -> InlineKeyboardMarkup:
    t = get_text or (lambda x: x)
    builder = InlineKeyboardBuilder()
    for d in districts:
        name = getattr(d, f"name_{lang}", None) or d.name_uz
        builder.row(InlineKeyboardButton(text=f"📍 {name}", callback_data=f"adm_dist:edit:{d.id}"))
    builder.row(InlineKeyboardButton(text="➕ Yangi tuman", callback_data=f"adm_dist:add:{city_id}"))
    builder.row(InlineKeyboardButton(text="🔙", callback_data=f"adm_city:edit:{city_id}"))
    return builder.as_markup()
