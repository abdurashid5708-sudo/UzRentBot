from aiogram import Router, F
from aiogram.types import CallbackQuery
from aiogram.fsm.context import FSMContext
from datetime import datetime, timezone

from src.bot.states.admin_panel import AdminPanelStates
from src.bot.keyboards.admin_keyboards import reports_list_keyboard, report_detail_keyboard
from src.bot.keyboards.inline import admin_menu_keyboard
from src.repositories.base import BaseRepository
from src.models.report import Report
from src.config import ADMIN_IDS

router = Router()


def _is_admin(user: any) -> bool:
    return user.is_admin or user.telegram_id in ADMIN_IDS


@router.callback_query(F.data == "admin:reports")
async def admin_reports_list(callback: CallbackQuery, user: any, db_session: any, get_text: any):
    if not _is_admin(user):
        await callback.answer("🚫 Faqat adminlar uchun", show_alert=True)
        return
    repo = BaseRepository(db_session, Report)
    reports = await repo.get_many(order_by="created_at", limit=10)
    text = "📋 *Shikoyatlar*" + ("" if reports else "\n\nHech qanday shikoyat yo'q.")
    keyboard = reports_list_keyboard(reports, get_text=get_text) if reports else admin_menu_keyboard(get_text=get_text)
    await callback.message.edit_text(text, reply_markup=keyboard, parse_mode="Markdown")
    await callback.answer()


@router.callback_query(F.data.startswith("adm_rpt:view:"))
async def admin_report_view(callback: CallbackQuery, db_session: any, get_text: any, user: any):
    if not _is_admin(user):
        await callback.answer("🚫", show_alert=True)
        return
    report_id = callback.data.split("adm_rpt:view:")[1]
    repo = BaseRepository(db_session, Report)
    report = await repo.get(id=report_id)
    if not report:
        await callback.answer("❌ Shikoyat topilmadi", show_alert=True)
        return
    text = (
        f"📋 *Shikoyat*\n\n"
        f"🆔 ID: `{report.id}`\n"
        f"👤 Foydalanuvchi: `{report.user_id}`\n"
        f"🏢 Kvartira: `{report.apartment_id}`\n"
        f"📌 Sabab: {report.reason}\n"
        f"📝 Tafsilot: {report.description or '—'}\n"
        f"📅 Sana: {report.created_at.strftime('%Y-%m-%d %H:%M')}\n"
        f"📌 Holat: {report.status}"
    )
    await callback.message.edit_text(text, reply_markup=report_detail_keyboard(str(report.id), get_text=get_text), parse_mode="Markdown")
    await callback.answer()


@router.callback_query(F.data.startswith("adm_rpt:resolve:"))
async def admin_report_resolve(callback: CallbackQuery, db_session: any, get_text: any, user: any):
    if not _is_admin(user):
        await callback.answer("🚫", show_alert=True)
        return
    report_id = callback.data.split("adm_rpt:resolve:")[1]
    repo = BaseRepository(db_session, Report)
    await repo.update(filters={"id": report_id}, update_data={"status": "resolved", "resolved_by": user.telegram_id, "resolved_at": datetime.now(timezone.utc)})
    await callback.message.edit_text("✅ Shikoyat hal qilingan deb belgilandi", reply_markup=admin_menu_keyboard(get_text=get_text))
    await callback.answer()


@router.callback_query(F.data.startswith("adm_rpt:dismiss:"))
async def admin_report_dismiss(callback: CallbackQuery, db_session: any, get_text: any, user: any):
    if not _is_admin(user):
        await callback.answer("🚫", show_alert=True)
        return
    report_id = callback.data.split("adm_rpt:dismiss:")[1]
    repo = BaseRepository(db_session, Report)
    await repo.update(filters={"id": report_id}, update_data={"status": "dismissed", "resolved_by": user.telegram_id, "resolved_at": datetime.now(timezone.utc)})
    await callback.message.edit_text("❌ Shikoyat rad etildi", reply_markup=admin_menu_keyboard(get_text=get_text))
    await callback.answer()


@router.callback_query(F.data.startswith("adm_rpt:page:"))
async def admin_report_page(callback: CallbackQuery, db_session: any, get_text: any, user: any):
    if not _is_admin(user):
        await callback.answer("🚫", show_alert=True)
        return
    page = int(callback.data.split(":")[2])
    repo = BaseRepository(db_session, Report)
    reports = await repo.get_many(order_by="created_at", offset=page * 10, limit=10)
    text = f"📋 *Shikoyatlar* (sahifa {page+1})"
    keyboard = reports_list_keyboard(reports, page=page, get_text=get_text)
    await callback.message.edit_text(text, reply_markup=keyboard, parse_mode="Markdown")
    await callback.answer()


@router.callback_query(F.data.startswith("adm_rpt:list:"))
async def admin_report_back(callback: CallbackQuery, db_session: any, get_text: any, user: any):
    if not _is_admin(user):
        await callback.answer("🚫", show_alert=True)
        return
    page = int(callback.data.split(":")[2])
    repo = BaseRepository(db_session, Report)
    reports = await repo.get_many(order_by="created_at", offset=page * 10, limit=10)
    text = "📋 *Shikoyatlar*" + ("" if reports else "\n\nHech qanday shikoyat yo'q.")
    keyboard = reports_list_keyboard(reports, page=page, get_text=get_text) if reports else admin_menu_keyboard(get_text=get_text)
    await callback.message.edit_text(text, reply_markup=keyboard, parse_mode="Markdown")
    await callback.answer()
