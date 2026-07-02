import uuid
from aiogram import Router, F
from aiogram.types import CallbackQuery, Message
from aiogram.fsm.context import FSMContext
from aiogram.filters import StateFilter
from aiogram.fsm.state import State, StatesGroup

from src.bot.keyboards.inline import admin_menu_keyboard
from src.services.promotion_service import PromotionService
from src.config import ADMIN_IDS

router = Router()


class PromoStates(StatesGroup):
    waiting_apartment_id = State()
    waiting_duration = State()


def _is_admin(user: any) -> bool:
    return user.is_admin or user.telegram_id in ADMIN_IDS


@router.callback_query(F.data == "admin:promotions")
async def admin_promotions_menu(callback: CallbackQuery, user: any, db_session: any, get_text: any):
    if not _is_admin(user):
        await callback.answer("🚫", show_alert=True)
        return
    from aiogram.utils.keyboard import InlineKeyboardBuilder
    from aiogram.types import InlineKeyboardButton
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="➕ Premium qo'shish", callback_data="adm_promo:add"))
    builder.row(InlineKeyboardButton(text="📋 Faol reklamalar", callback_data="adm_promo:list"))
    builder.row(InlineKeyboardButton(text="🔙", callback_data="menu:admin"))
    await callback.message.edit_text(
        "⭐ *Reklamalarni boshqarish*",
        reply_markup=builder.as_markup(),
        parse_mode="Markdown",
    )
    await callback.answer()


@router.callback_query(F.data == "adm_promo:add")
async def admin_promo_add_start(callback: CallbackQuery, state: FSMContext, user: any):
    if not _is_admin(user):
        await callback.answer("🚫", show_alert=True)
        return
    await state.set_state(PromoStates.waiting_apartment_id)
    await callback.message.edit_text(
        "⭐ *Premium qo'shish*\n\n"
        "Kvartira ID sini kiriting:\n"
        "Misol: `550e8400-e29b-41d4-a716-446655440000`",
        parse_mode="Markdown",
    )
    await callback.answer()


@router.message(StateFilter(PromoStates.waiting_apartment_id))
async def admin_promo_apartment_id(message: Message, state: FSMContext, db_session: any):
    raw = message.text.strip()
    try:
        apt_id = uuid.UUID(raw)
    except ValueError:
        await message.answer("❌ Noto'g'ri ID. UUID formatida kiriting.")
        return
    from src.services.apartment_service import ApartmentService
    service = ApartmentService(db_session)
    apt = await service.get_apartment(apt_id)
    if not apt:
        await message.answer("❌ Bunday kvartira topilmadi. Qayta urinib ko'ring:")
        return
    await state.update_data(apartment_id=str(apt.id))
    await state.set_state(PromoStates.waiting_duration)
    await message.answer(
        f"🏢 {apt.title_uz}\n"
        f"💰 {apt.price} UZS\n\n"
        "Necha kunga premium qilamiz? (1-365):\n"
        "Misol: `30`",
        parse_mode="Markdown",
    )


@router.message(StateFilter(PromoStates.waiting_duration))
async def admin_promo_duration(message: Message, state: FSMContext, db_session: any, get_text: any):
    try:
        days = int(message.text.strip())
        if days < 1 or days > 365:
            await message.answer("❌ 1 dan 365 gacha son kiriting.")
            return
    except ValueError:
        await message.answer("❌ Faqat son kiriting.")
        return
    data = await state.get_data()
    promo_service = PromotionService(db_session)
    promo = await promo_service.create_promotion(
        apartment_id=uuid.UUID(data["apartment_id"]),
        duration_days=days,
    )
    await state.clear()
    await message.answer(
        f"✅ Premium aktivlashtirildi!\n"
        f"🆔 ID: {promo.id}\n"
        f"📅 {days} kun ({promo.start_date.strftime('%Y-%m-%d')} — {promo.end_date.strftime('%Y-%m-%d')})",
        reply_markup=admin_menu_keyboard(get_text=get_text),
    )


@router.callback_query(F.data == "adm_promo:list")
async def admin_promo_list(callback: CallbackQuery, user: any, db_session: any, get_text: any):
    if not _is_admin(user):
        await callback.answer("🚫", show_alert=True)
        return
    promo_service = PromotionService(db_session)
    promos = await promo_service.get_active_promotions()
    if not promos:
        await callback.message.edit_text(
            "⭐ Faol reklamalar yo'q.",
            reply_markup=admin_menu_keyboard(get_text=get_text),
        )
        await callback.answer()
        return
    from aiogram.utils.keyboard import InlineKeyboardBuilder
    from aiogram.types import InlineKeyboardButton
    builder = InlineKeyboardBuilder()
    for p in promos[:10]:
        label = f"🏢 {str(p.apartment_id)[:8]}... — {p.end_date.strftime('%d.%m')}gacha"
        builder.row(InlineKeyboardButton(text=label, callback_data=f"adm_promo:view:{p.id}"))
    builder.row(InlineKeyboardButton(text="🔙", callback_data="admin:promotions"))
    await callback.message.edit_text(
        f"⭐ *Faol reklamalar* ({len(promos)} ta)",
        reply_markup=builder.as_markup(),
        parse_mode="Markdown",
    )
    await callback.answer()


@router.callback_query(F.data.startswith("adm_promo:view:"))
async def admin_promo_view(callback: CallbackQuery, user: any, db_session: any, get_text: any):
    if not _is_admin(user):
        await callback.answer("🚫", show_alert=True)
        return
    promo_id = uuid.UUID(callback.data.split(":")[2])
    promo_service = PromotionService(db_session)
    promo = await promo_service.repo.get(id=promo_id)
    if not promo:
        await callback.answer("❌ Topilmadi", show_alert=True)
        return
    from aiogram.utils.keyboard import InlineKeyboardBuilder
    from aiogram.types import InlineKeyboardButton
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="❌ Bekor qilish", callback_data=f"adm_promo:del:{promo.id}"))
    builder.row(InlineKeyboardButton(text="🔙", callback_data="adm_promo:list"))
    await callback.message.edit_text(
        f"⭐ *Premium reklama*\n\n"
        f"🏢 Kvartira: `{promo.apartment_id}`\n"
        f"📅 {promo.start_date.strftime('%Y-%m-%d')} — {promo.end_date.strftime('%Y-%m-%d')}\n"
        f"💰 {promo.amount} {promo.currency}\n"
        f"💳 To'lov: {promo.payment_status}",
        reply_markup=builder.as_markup(),
        parse_mode="Markdown",
    )
    await callback.answer()


@router.callback_query(F.data.startswith("adm_promo:del:"))
async def admin_promo_delete(callback: CallbackQuery, user: any, db_session: any, get_text: any):
    if not _is_admin(user):
        await callback.answer("🚫", show_alert=True)
        return
    promo_id = uuid.UUID(callback.data.split(":")[2])
    promo_service = PromotionService(db_session)
    await promo_service.cancel_promotion(promo_id)
    await callback.message.edit_text(
        "✅ Reklama bekor qilindi.",
        reply_markup=admin_menu_keyboard(get_text=get_text),
    )
    await callback.answer()
