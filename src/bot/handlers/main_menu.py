from aiogram import Router, F
from aiogram.types import CallbackQuery, Message
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.filters import StateFilter
from src.config import ADMIN_IDS
from src.bot.keyboards.inline import (
    main_menu_keyboard,
    admin_menu_keyboard,
    filter_categories_keyboard,
)
from src.bot.handlers.search import show_filter_panel

router = Router()


class FeedbackState(StatesGroup):
    waiting_feedback = State()


def _is_admin(user: any) -> bool:
    return user.is_admin or user.telegram_id in ADMIN_IDS


@router.callback_query(F.data == "menu:main")
async def back_to_main(callback: CallbackQuery, user: any, get_text: any):
    keyboard = main_menu_keyboard(
        is_admin=_is_admin(user),
        get_text=get_text,
    )
    await callback.message.edit_text(
        "🏠 *Bosh menyu*",
        reply_markup=keyboard,
        parse_mode="Markdown",
    )
    await callback.answer()


@router.callback_query(F.data == "menu:search")
async def menu_search(callback: CallbackQuery, state: FSMContext, user: any, get_text: any):
    await show_filter_panel(callback.message, state, user, get_text, callback)
    await callback.answer()


@router.callback_query(F.data == "menu:favorites")
async def menu_favorites(callback: CallbackQuery, user: any, db_session: any, get_text: any):
    from src.services.favorite_service import FavoriteService
    from src.bot.formatters import format_apartment_card
    from src.bot.keyboards.inline import apartment_navigation_keyboard
    service = FavoriteService(db_session)
    favorites = await service.get_user_favorites(user.telegram_id, limit=10)
    if not favorites:
        await callback.message.edit_text(
            get_text("favorites.empty"),
            reply_markup=main_menu_keyboard(is_admin=_is_admin(user), get_text=get_text),
        )
        await callback.answer()
        return
    apt = favorites[0]
    text = format_apartment_card(apt, position=1, total=len(favorites), lang=user.language_code)
    keyboard = apartment_navigation_keyboard(
        position=1,
        total=len(favorites),
        apartment_id=str(apt.id),
        get_text=get_text,
    )
    await callback.message.edit_text(
        text,
        reply_markup=keyboard,
        parse_mode="Markdown",
    )
    await callback.answer()


@router.callback_query(F.data == "menu:profile")
async def menu_profile(callback: CallbackQuery, user: any, get_text: any):
    from src.bot.keyboards.inline import language_keyboard
    text = f"{get_text('profile.title')}\n\n🆔 ID: {user.telegram_id}\n👤 {user.first_name}\n🌐 {user.language_code}"
    await callback.message.edit_text(
        text,
        reply_markup=main_menu_keyboard(is_admin=_is_admin(user), get_text=get_text),
    )
    await callback.answer()


@router.callback_query(F.data == "menu:admin")
async def menu_admin(callback: CallbackQuery, user: any, get_text: any):
    if not _is_admin(user):
        await callback.answer(get_text("common.access_denied"), show_alert=True)
        return
    keyboard = admin_menu_keyboard(get_text=get_text)
    await callback.message.edit_text(
        get_text("admin.menu"),
        reply_markup=keyboard,
        parse_mode="Markdown",
    )
    await callback.answer()


@router.callback_query(F.data == "menu:feedback")
async def menu_feedback(callback: CallbackQuery, state: FSMContext, user: any, get_text: any):
    await state.set_state(FeedbackState.waiting_feedback)
    await callback.message.edit_text(
        get_text("feedback.prompt"),
        reply_markup=main_menu_keyboard(is_admin=_is_admin(user), get_text=get_text),
    )
    await callback.answer()


@router.message(StateFilter(FeedbackState.waiting_feedback))
async def feedback_received(message: Message, state: FSMContext, db_session: any, user: any, get_text: any):
    text = message.text.strip()
    if not text:
        await message.answer(get_text("feedback.prompt"))
        return
    from src.models.feedback import Feedback
    feedback = Feedback(
        user_id=user.telegram_id,
        message=text,
    )
    db_session.add(feedback)
    await db_session.commit()
    await state.clear()
    from src.repositories.user_repo import UserRepository
    repo = UserRepository(db_session)
    admins = await repo.get_active_admins()
    notified_ids = set()
    for a in admins:
        if a.telegram_id not in notified_ids:
            notified_ids.add(a.telegram_id)
            try:
                await message.bot.send_message(
                    a.telegram_id,
                    f"💬 *Yangi fikr*\n\n"
                    f"👤 {user.first_name} (@{user.username or '—'})\n"
                    f"🆔 `{user.telegram_id}`\n"
                    f"📝 {text}",
                    parse_mode="Markdown",
                )
            except Exception:
                pass
    for admin_id in ADMIN_IDS:
        if admin_id not in notified_ids:
            try:
                await message.bot.send_message(
                    admin_id,
                    f"💬 *Yangi fikr*\n\n"
                    f"👤 {user.first_name} (@{user.username or '—'})\n"
                    f"🆔 `{user.telegram_id}`\n"
                    f"📝 {text}",
                    parse_mode="Markdown",
                )
            except Exception:
                pass
    await message.answer("✅ Fikringiz uchun rahmat!", reply_markup=main_menu_keyboard(is_admin=_is_admin(user), get_text=get_text))


@router.callback_query(F.data == "menu:premium")
async def menu_premium(callback: CallbackQuery, user: any, db_session: any, get_text: any):
    from src.services.apartment_service import ApartmentService
    service = ApartmentService(db_session)
    premium = await service.get_premium_listings(limit=5)
    if not premium:
        await callback.message.edit_text(
            get_text("premium.empty"),
            reply_markup=main_menu_keyboard(is_admin=_is_admin(user), get_text=get_text),
        )
        await callback.answer()
        return
    apt = premium[0]
    from src.bot.formatters import format_apartment_card
    text = format_apartment_card(apt, position=1, total=len(premium), lang=user.language_code)
    from src.bot.keyboards.inline import apartment_navigation_keyboard
    keyboard = apartment_navigation_keyboard(
        position=1,
        total=len(premium),
        apartment_id=str(apt.id),
        get_text=get_text,
    )
    await callback.message.edit_text(
        text,
        reply_markup=keyboard,
        parse_mode="Markdown",
    )
    await callback.answer()


@router.callback_query(F.data == "admin:feedback")
async def admin_feedback_list(callback: CallbackQuery, user: any, db_session: any, get_text: any):
    if not _is_admin(user):
        await callback.answer("🚫", show_alert=True)
        return
    from src.repositories.base import BaseRepository
    from src.models.feedback import Feedback
    repo = BaseRepository(db_session, Feedback)
    feedbacks = await repo.get_many(order_by="created_at", limit=10)
    if not feedbacks:
        await callback.message.edit_text(
            get_text("feedback.empty"),
            reply_markup=admin_menu_keyboard(get_text=get_text),
        )
        await callback.answer()
        return
    lines = []
    for fb in feedbacks[:5]:
        lines.append(f"🆔 `{fb.user_id}` ★{fb.rating or '—'}: {fb.message[:50]}")
    text = f"{get_text('feedback.admin_title')}\n\n" + "\n".join(lines)
    await callback.message.edit_text(text, reply_markup=admin_menu_keyboard(get_text=get_text), parse_mode="Markdown")
    await callback.answer()


