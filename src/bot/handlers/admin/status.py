import uuid
from aiogram import Router, F
from aiogram.types import CallbackQuery, Message
from aiogram.fsm.context import FSMContext
from aiogram.filters import StateFilter

from src.bot.states.admin_panel import AdminPanelStates
from src.bot.keyboards.admin_keyboards import status_change_keyboard
from src.bot.keyboards.inline import admin_menu_keyboard
from src.services.apartment_service import ApartmentService
from src.config import ADMIN_IDS

router = Router()


def _is_admin(user: any) -> bool:
    return user.is_admin or user.telegram_id in ADMIN_IDS


@router.callback_query(F.data == "admin:status")
async def admin_status_start(callback: CallbackQuery, state: FSMContext, user: any, get_text: any):
    if not _is_admin(user):
        await callback.answer("🚫 Faqat adminlar uchun", show_alert=True)
        return
    await state.set_state(AdminPanelStates.status_waiting_id)
    await callback.message.edit_text(
        "🔄 *Holatni o'zgartirish*\n\n"
        "Kvartira ID sini kiriting:\n"
        "Misol: `550e8400-e29b-41d4-a716-446655440000`",
        parse_mode="Markdown",
    )
    await callback.answer()


@router.message(StateFilter(AdminPanelStates.status_waiting_id))
async def admin_status_id(message: Message, state: FSMContext, db_session: any):
    raw = message.text.strip()
    try:
        apt_id = uuid.UUID(raw)
    except ValueError:
        await message.answer("❌ Noto'g'ri ID formati. UUID formatida kiriting:\nMisol: `550e8400-e29b-41d4-a716-446655440000`", parse_mode="Markdown")
        return
    service = ApartmentService(db_session)
    apt = await service.get_apartment(apt_id)
    if not apt:
        await message.answer("❌ Bunday ID li kvartira topilmadi. Qayta urinib ko'ring:")
        return
    await state.update_data(apartment_id=apt_id)
    await state.set_state(AdminPanelStates.status_choosing)
    await message.answer(
        f"🏢 {apt.title_uz}\n"
        f"💰 {apt.price} UZS\n"
        f"📌 Hozirgi holat: `{apt.status}`\n\n"
        "Yangi holatni tanlang:",
        reply_markup=status_change_keyboard(),
        parse_mode="Markdown",
    )


@router.callback_query(F.data.startswith("adm_status:"), StateFilter(AdminPanelStates.status_choosing))
async def admin_status_choose(callback: CallbackQuery, state: FSMContext, db_session: any, get_text: any):
    new_status = callback.data.split(":")[1]
    data = await state.get_data()
    apt_id = data["apartment_id"]
    service = ApartmentService(db_session)
    await service.change_status(apt_id, new_status)
    await state.clear()
    await callback.message.edit_text(
        f"✅ Holat `{new_status}` ga o'zgartirildi!",
        reply_markup=admin_menu_keyboard(get_text=get_text),
        parse_mode="Markdown",
    )
    await callback.answer()
