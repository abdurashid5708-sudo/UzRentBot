from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.filters import CommandStart, Command
from aiogram.fsm.context import FSMContext
from src.bot.keyboards.inline import language_keyboard, main_menu_keyboard
from src.services.user_service import UserService
from src.config import ADMIN_IDS

router = Router()


@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext, user: any, db_session: any, get_text: any):
    await state.clear()
    if user.is_admin or user.telegram_id in ADMIN_IDS:
        if not user.is_admin:
            user_service = UserService(db_session)
            await user_service.set_admin(user.telegram_id, True)
    keyboard = language_keyboard()
    await message.answer(
        get_text("start.choose_language"),
        reply_markup=keyboard,
    )


@router.callback_query(F.data.startswith("lang:"))
async def select_language(callback: CallbackQuery, state: FSMContext, user: any, db_session: any, get_text: any):
    lang = callback.data.split(":")[1]
    user_service = UserService(db_session)
    await user_service.set_language(user.telegram_id, lang)
    from src.core.redis import get_redis
    redis = await get_redis()
    await redis.set(f"user:lang:{user.telegram_id}", lang, ex=86400)
    is_admin = user.is_admin
    if not is_admin and user.telegram_id in ADMIN_IDS:
        await user_service.set_admin(user.telegram_id, True)
        is_admin = True
    from src.utils.i18n import I18n
    i18n = I18n.get(lang)
    new_get_text = i18n.get_text
    labels = {"uz": "O'zbek tili 🇺🇿", "ru": "Русский 🇷🇺", "en": "English 🇬🇧"}
    selected_text = labels.get(lang, lang)
    await callback.message.edit_text(
        f"✅ {selected_text}",
    )
    keyboard = main_menu_keyboard(
        is_admin=is_admin,
        get_text=new_get_text,
    )
    await callback.message.answer(
        new_get_text("start.welcome", name=user.first_name),
        reply_markup=keyboard,
        parse_mode="Markdown",
    )
    await callback.answer()


@router.message(Command("menu"))
async def cmd_menu(message: Message, user: any, get_text: any):
    keyboard = main_menu_keyboard(
        is_admin=(user.is_admin or user.telegram_id in ADMIN_IDS),
        get_text=get_text,
    )
    await message.answer(
        get_text("main_menu.title"),
        reply_markup=keyboard,
        parse_mode="Markdown",
    )
