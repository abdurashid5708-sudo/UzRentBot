from aiogram import Router, F
from aiogram.types import CallbackQuery, Message
from aiogram.fsm.context import FSMContext
from aiogram.filters import StateFilter

from src.bot.states.admin_panel import AdminPanelStates
from src.bot.keyboards.admin_keyboards import user_management_keyboard, user_action_keyboard, users_list_keyboard
from src.bot.keyboards.inline import admin_menu_keyboard
from src.services.user_service import UserService
from src.repositories.user_repo import UserRepository
from src.config import ADMIN_IDS

router = Router()


def _is_admin(user: any) -> bool:
    return user.is_admin or user.telegram_id in ADMIN_IDS


@router.callback_query(F.data == "admin:users")
async def admin_users_menu(callback: CallbackQuery, user: any, get_text: any):
    if not _is_admin(user):
        await callback.answer("🚫 Faqat adminlar uchun", show_alert=True)
        return
    await callback.message.edit_text(
        "👥 *Foydalanuvchilarni boshqarish*",
        reply_markup=user_management_keyboard(get_text=get_text),
        parse_mode="Markdown",
    )
    await callback.answer()


@router.callback_query(F.data == "adm_usr:search")
async def admin_users_search_start(callback: CallbackQuery, state: FSMContext, user: any, get_text: any):
    if not _is_admin(user):
        await callback.answer("🚫", show_alert=True)
        return
    await state.set_state(AdminPanelStates.user_search)
    await callback.message.edit_text(
        "🔍 Foydalanuvchi ID sini yoki username ni kiriting:",
    )
    await callback.answer()


@router.message(StateFilter(AdminPanelStates.user_search))
async def admin_users_search_result(message: Message, state: FSMContext, db_session: any):
    query = message.text.strip()
    repo = UserRepository(db_session)
    if query.isdigit():
        user_obj = await repo.get_by_telegram_id(int(query))
        users = [user_obj] if user_obj else []
    else:
        users = await repo.search_by_username(query)
    await state.clear()
    if not users:
        await message.answer("❌ Foydalanuvchi topilmadi")
        return
    if len(users) == 1:
        u = users[0]
        text = (
            f"👤 *Foydalanuvchi:* {u.first_name} {u.last_name or ''}\n"
            f"🆔 ID: `{u.telegram_id}`\n"
            f"🌐 Til: {u.language_code}\n"
            f"📊 Holat: {'🔴 Bloklangan' if u.is_blocked else '🟢 Faol'}\n"
            f"👑 Admin: {'Ha' if u.is_admin else 'Yo\'q'}\n"
            f"📅 Oxirgi faollik: {u.last_activity_at.strftime('%Y-%m-%d %H:%M') if u.last_activity_at else '—'}"
        )
        await message.answer(text, reply_markup=user_action_keyboard(u))
    else:
        await message.answer(
            f"{len(users)} ta foydalanuvchi topildi:",
            reply_markup=users_list_keyboard(users, get_text=lambda x: x),
        )


@router.callback_query(F.data.startswith("adm_usr:detail:"))
async def admin_user_detail(callback: CallbackQuery, db_session: any, get_text: any, user: any):
    if not _is_admin(user):
        await callback.answer("🚫", show_alert=True)
        return
    tg_id = int(callback.data.split(":")[2])
    uservice = UserService(db_session)
    u = await uservice.get_user(tg_id)
    if not u:
        await callback.answer("❌ Topilmadi", show_alert=True)
        return
    text = (
        f"👤 *Foydalanuvchi:* {u.first_name} {u.last_name or ''}\n"
        f"🆔 ID: `{u.telegram_id}`\n"
        f"🌐 Til: {u.language_code}\n"
        f"📊 Holat: {'🔴 Bloklangan' if u.is_blocked else '🟢 Faol'}\n"
        f"👑 Admin: {'Ha' if u.is_admin else 'Yo\'q'}\n"
        f"📅 Oxirgi faollik: {u.last_activity_at.strftime('%Y-%m-%d %H:%M') if u.last_activity_at else '—'}"
    )
    await callback.message.edit_text(text, reply_markup=user_action_keyboard(u, get_text=get_text), parse_mode="Markdown")
    await callback.answer()


@router.callback_query(F.data.startswith("adm_usr:block:"))
async def admin_user_block(callback: CallbackQuery, db_session: any, get_text: any, user: any):
    if not _is_admin(user):
        await callback.answer("🚫", show_alert=True)
        return
    tg_id = int(callback.data.split(":")[2])
    uservice = UserService(db_session)
    await uservice.block_user(tg_id)
    await callback.message.edit_text(f"✅ Foydalanuvchi `{tg_id}` bloklandi", reply_markup=admin_menu_keyboard(get_text=get_text), parse_mode="Markdown")
    await callback.answer()


@router.callback_query(F.data.startswith("adm_usr:unblock:"))
async def admin_user_unblock(callback: CallbackQuery, db_session: any, get_text: any, user: any):
    if not _is_admin(user):
        await callback.answer("🚫", show_alert=True)
        return
    tg_id = int(callback.data.split(":")[2])
    uservice = UserService(db_session)
    await uservice.unblock_user(tg_id)
    await callback.message.edit_text(f"✅ Foydalanuvchi `{tg_id}` blokdan chiqarildi", reply_markup=admin_menu_keyboard(get_text=get_text), parse_mode="Markdown")
    await callback.answer()


@router.callback_query(F.data.startswith("adm_usr:admin:"))
async def admin_user_toggle_admin(callback: CallbackQuery, db_session: any, get_text: any, user: any):
    if not _is_admin(user):
        await callback.answer("🚫", show_alert=True)
        return
    tg_id = int(callback.data.split(":")[2])
    uservice = UserService(db_session)
    u = await uservice.get_user(tg_id)
    if not u:
        await callback.answer("❌ Topilmadi", show_alert=True)
        return
    new_admin = not u.is_admin
    await uservice.repo.update(filters={"telegram_id": tg_id}, update_data={"is_admin": new_admin})
    status = "admin qilindi" if new_admin else "adminlikdan olib tashlandi"
    await callback.message.edit_text(f"✅ Foydalanuvchi `{tg_id}` {status}", reply_markup=admin_menu_keyboard(get_text=get_text), parse_mode="Markdown")
    await callback.answer()


@router.callback_query(F.data.startswith("adm_usr:list:"))
async def admin_users_list(callback: CallbackQuery, db_session: any, get_text: any, user: any):
    if not _is_admin(user):
        await callback.answer("🚫", show_alert=True)
        return
    page = int(callback.data.split(":")[2])
    repo = UserRepository(db_session)
    all_users = await repo.get_many(limit=100)
    offset = page * 10
    page_users = all_users[offset:offset + 10]
    text = f"👥 *Foydalanuvchilar* (jami {len(all_users)})"
    await callback.message.edit_text(text, reply_markup=users_list_keyboard(page_users, page=page, get_text=get_text), parse_mode="Markdown")
    await callback.answer()
