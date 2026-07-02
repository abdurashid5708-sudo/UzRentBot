from aiogram import Router, F
from aiogram.types import CallbackQuery
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.types import InlineKeyboardButton

from src.bot.keyboards.inline import main_menu_keyboard
from src.services.notification_service import NotificationService
from src.config import ADMIN_IDS

router = Router()


def _is_admin(user: any) -> bool:
    return user.is_admin or user.telegram_id in ADMIN_IDS


@router.callback_query(F.data == "menu:notifications")
async def menu_notifications(callback: CallbackQuery, user: any, db_session: any, get_text: any):
    service = NotificationService(db_session)
    notifications = await service.get_user_notifications(user.telegram_id, limit=20)
    unread = await service.get_unread_count(user.telegram_id)

    if not notifications:
        await callback.message.edit_text(
            get_text("notifications.empty"),
            reply_markup=main_menu_keyboard(is_admin=_is_admin(user), get_text=get_text),
        )
        await callback.answer()
        return

    builder = InlineKeyboardBuilder()
    for n in notifications[:10]:
        lang = user.language_code or "uz"
        title = getattr(n, f"title_{lang}", n.title_uz)
        prefix = "🆕" if not n.is_read else "✅"
        builder.row(
            InlineKeyboardButton(text=f"{prefix} {title[:30]}", callback_data=f"notif:view:{n.id}")
        )
    if unread > 0:
        builder.row(InlineKeyboardButton(text=get_text("notifications.mark_all_read"), callback_data="notif:read_all"))
    builder.row(InlineKeyboardButton(text="🔙", callback_data="menu:main"))

    text = get_text("notifications.title", count=unread)
    await callback.message.edit_text(text, reply_markup=builder.as_markup(), parse_mode="Markdown")
    await callback.answer()


@router.callback_query(F.data.startswith("notif:view:"))
async def notif_view(callback: CallbackQuery, user: any, db_session: any, get_text: any):
    import uuid
    notif_id = callback.data.split("notif:view:")[1]
    service = NotificationService(db_session)
    try:
        n = await service.repo.get(id=uuid.UUID(notif_id))
    except (ValueError, Exception):
        await callback.answer("❌ Topilmadi", show_alert=True)
        return
    if not n or n.user_id != user.telegram_id:
        await callback.answer("❌ Topilmadi", show_alert=True)
        return

    if not n.is_read:
        await service.mark_as_read(n.id)

    lang = user.language_code or "uz"
    title = getattr(n, f"title_{lang}", n.title_uz)
    body = getattr(n, f"body_{lang}", n.body_uz) or ""

    text = f"🔔 *{title}*\n\n{body}" if body else f"🔔 *{title}*"
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="🔙", callback_data="menu:notifications"))
    await callback.message.edit_text(text, reply_markup=builder.as_markup(), parse_mode="Markdown")
    await callback.answer()


@router.callback_query(F.data == "notif:read_all")
async def notif_read_all(callback: CallbackQuery, user: any, db_session: any, get_text: any):
    service = NotificationService(db_session)
    await service.mark_all_as_read(user.telegram_id)
    await callback.answer("✅ Hammasi o'qilgan deb belgilandi")
    await menu_notifications(callback, user, db_session, get_text)
