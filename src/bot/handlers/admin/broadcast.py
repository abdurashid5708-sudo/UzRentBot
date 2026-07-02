from aiogram import Router, F
from aiogram.types import CallbackQuery, Message
from aiogram.fsm.context import FSMContext
from aiogram.filters import StateFilter

from src.bot.states.broadcast import BroadcastStates
from src.bot.keyboards.admin_keyboards import broadcast_keyboard
from src.bot.keyboards.inline import admin_menu_keyboard
from src.services.broadcast_service import BroadcastService
from src.config import ADMIN_IDS

router = Router()


def _is_admin(user: any) -> bool:
    return user.is_admin or user.telegram_id in ADMIN_IDS


@router.callback_query(F.data == "admin:broadcast")
async def admin_broadcast_start(callback: CallbackQuery, state: FSMContext, user: any, get_text: any):
    if not _is_admin(user):
        await callback.answer("🚫 Faqat adminlar uchun", show_alert=True)
        return
    await state.set_state(BroadcastStates.waiting_message_uz)
    await callback.message.edit_text(
        "📢 *Xabarni yozing*\n\n"
        "1/3. O'zbekcha matnni kiriting:",
        parse_mode="Markdown",
    )
    await callback.answer()


@router.message(StateFilter(BroadcastStates.waiting_message_uz))
async def admin_broadcast_uz(message: Message, state: FSMContext):
    await state.update_data(message_uz=message.text)
    await state.set_state(BroadcastStates.waiting_message_ru)
    await message.answer("2/3. Ruscha matnni kiriting:")


@router.message(StateFilter(BroadcastStates.waiting_message_ru))
async def admin_broadcast_ru(message: Message, state: FSMContext):
    await state.update_data(message_ru=message.text)
    await state.set_state(BroadcastStates.waiting_message_en)
    await message.answer("3/3. Inglizcha matnni kiriting:")


@router.message(StateFilter(BroadcastStates.waiting_message_en))
async def admin_broadcast_en(message: Message, state: FSMContext):
    await state.update_data(message_en=message.text)
    data = await state.get_data()
    text = (
        f"📢 *Xabar matni:*\n\n"
        f"🇺🇿 O'zbek: {data['message_uz']}\n"
        f"🇷🇺 Rus: {data['message_ru']}\n"
        f"🇬🇧 Ingliz: {data['message_en']}"
    )
    await state.set_state(BroadcastStates.confirm)
    await message.answer(text, reply_markup=broadcast_keyboard(), parse_mode="Markdown")


@router.callback_query(F.data == "adm_brd:send", StateFilter(BroadcastStates.confirm))
async def admin_broadcast_send(callback: CallbackQuery, state: FSMContext, db_session: any, user: any, get_text: any):
    data = await state.get_data()
    service = BroadcastService(db_session)
    await service.create_broadcast(
        admin_id=user.telegram_id,
        message_uz=data["message_uz"],
        message_ru=data["message_ru"],
        message_en=data["message_en"],
    )
    await state.clear()
    await callback.message.edit_text(
        "✅ Xabar saqlandi! Tez orada barcha foydalanuvchilarga yuboriladi.",
        reply_markup=admin_menu_keyboard(get_text=get_text),
    )
    await callback.answer()
