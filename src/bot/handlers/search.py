from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from src.bot.keyboards.inline import (
    filter_categories_keyboard,
    district_keyboard,
    rooms_keyboard,
    tenant_type_keyboard,
    yes_no_keyboard,
)
from src.services.search_service import SearchService
from src.services.apartment_service import ApartmentService
from src.bot.formatters import format_apartment_card
from src.bot.keyboards.inline import apartment_navigation_keyboard, main_menu_keyboard
from src.models.city import City
from src.models.district import District
from sqlalchemy import select

router = Router()


def get_text_fn(lang: str):
    from src.utils.i18n import I18n
    return I18n.get(lang).get_text


async def show_filter_panel(message: Message | CallbackQuery, state: FSMContext, user: any, get_text: any, callback: CallbackQuery = None):
    from src.services.search_service import SearchService
    from src.core.database import get_session
    async for session in get_session():
        search_service = SearchService(session)
        filters = await search_service.get_filter_state(user.telegram_id)
        break
    active_count = sum(1 for v in filters.values() if v is not None and v != "" and v != 0 and v != {})
    keyboard = filter_categories_keyboard(active_count=active_count, get_text=get_text)
    if active_count > 0:
        filters_text = _format_active_filters(filters, get_text)
        text = f"{get_text('search.title')}\n\n{get_text('search.active_filters', count=active_count)}\n{filters_text}"
    else:
        text = f"{get_text('search.title')}\n\n{get_text('search.no_filters')}"
    if callback:
        await callback.message.edit_text(text, reply_markup=keyboard, parse_mode="Markdown")
    else:
        await message.answer(text, reply_markup=keyboard, parse_mode="Markdown")


def _format_active_filters(filters: dict, get_text: any = None) -> str:
    t = get_text or (lambda x: x)
    parts = []
    if filters.get("city_id"):
        city_name = filters.get("city_name", filters["city_id"])
        parts.append(f"📍 {t('search.city')}: {city_name}")
    if filters.get("district_id") and filters.get("district_name"):
        parts.append(f"   {t('search.district')}: {filters['district_name']}")
    if filters.get("min_price"):
        parts.append(f"💰 {t('search.min_price')}: {filters['min_price']}")
    if filters.get("max_price"):
        parts.append(f"💰 {t('search.max_price')}: {filters['max_price']}")
    if filters.get("rooms"):
        parts.append(f"🛏 {t('search.rooms')}: {filters['rooms']}")
    if filters.get("tenant_type"):
        tenant_labels = {
            "family": "search.tenant_family",
            "students": "search.tenant_students",
            "girls": "search.tenant_girls",
            "boys": "search.tenant_boys",
            "anyone": "search.tenant_anyone",
        }
        label_key = tenant_labels.get(filters["tenant_type"], filters["tenant_type"])
        parts.append(f"👨 {t(label_key)}")
    return "\n".join(parts) if parts else ""


@router.callback_query(F.data == "filter:cat:location")
async def filter_location(callback: CallbackQuery, state: FSMContext, user: any, get_text: any, db_session: any, lang: str = "uz"):
    query = select(City).where(City.is_active == True).order_by(City.sort_order).limit(1)
    city = (await db_session.execute(query)).scalar_one_or_none()
    if not city:
        await callback.answer("❌ Shahar topilmadi", show_alert=True)
        return
    city_id = city.id
    from src.services.search_service import SearchService
    service = SearchService(db_session)
    filters = await service.get_filter_state(user.telegram_id)
    filters["city_id"] = city_id
    filters.pop("district_id", None)
    filters.pop("district_name", None)
    filters["city_name"] = getattr(city, f"name_{lang}", city.name_uz)
    await service.save_filter_state(user.telegram_id, filters)
    query = select(District).where(District.city_id == city_id, District.is_active == True).order_by(District.sort_order)
    result = await db_session.execute(query)
    districts = result.scalars().all()
    if districts:
        keyboard = district_keyboard(districts, get_text=get_text, lang=lang)
        await callback.message.edit_text(
            f"{get_text('search.district')}:",
            reply_markup=keyboard,
        )
    else:
        await show_filter_panel(callback.message, state, user, get_text, callback)
    await callback.answer()


@router.callback_query(F.data.startswith("flt:district:"))
async def select_district(callback: CallbackQuery, state: FSMContext, user: any, get_text: any, db_session: any, lang: str = "uz"):
    district_id = int(callback.data.split(":")[2])
    from src.services.search_service import SearchService
    service = SearchService(db_session)
    filters = await service.get_filter_state(user.telegram_id)
    filters["district_id"] = district_id
    query = select(District).where(District.id == district_id)
    district = (await db_session.execute(query)).scalar_one_or_none()
    filters["district_name"] = getattr(district, f"name_{lang}", district.name_uz) if district else ""
    await service.save_filter_state(user.telegram_id, filters)
    await show_filter_panel(callback.message, state, user, get_text, callback)
    await callback.answer()


@router.callback_query(F.data == "filter:cat:price")
async def filter_price(callback: CallbackQuery, state: FSMContext, user: any, get_text: any):
    from src.bot.keyboards.inline import yes_no_keyboard
    await callback.message.edit_text(
        f"{get_text('search.min_price')}:\n(raqam kiriting, masalan: 3000000)",
    )
    await callback.answer()


@router.callback_query(F.data == "filter:cat:tenant")
async def filter_tenant(callback: CallbackQuery, state: FSMContext, user: any, get_text: any):
    keyboard = tenant_type_keyboard(get_text=get_text)
    await callback.message.edit_text(
        get_text("search.tenant_type"),
        reply_markup=keyboard,
    )
    await callback.answer()


@router.callback_query(F.data == "filter:cat:rooms")
async def filter_rooms(callback: CallbackQuery, state: FSMContext, user: any, get_text: any):
    keyboard = rooms_keyboard(get_text=get_text)
    await callback.message.edit_text(
        get_text("search.rooms"),
        reply_markup=keyboard,
    )
    await callback.answer()


@router.callback_query(F.data.startswith("flt:rooms:"))
async def select_rooms(callback: CallbackQuery, state: FSMContext, user: any, get_text: any, db_session: any):
    rooms = callback.data.split(":")[2]
    from src.services.search_service import SearchService
    service = SearchService(db_session)
    filters = await service.get_filter_state(user.telegram_id)
    filters["rooms"] = int(rooms)
    await service.save_filter_state(user.telegram_id, filters)
    await show_filter_panel(callback.message, state, user, get_text, callback)
    await callback.answer()


@router.callback_query(F.data.startswith("flt:tenant:"))
async def select_tenant(callback: CallbackQuery, state: FSMContext, user: any, get_text: any, db_session: any):
    tenant = callback.data.split(":")[2]
    from src.services.search_service import SearchService
    service = SearchService(db_session)
    filters = await service.get_filter_state(user.telegram_id)
    filters["tenant_type"] = tenant
    await service.save_filter_state(user.telegram_id, filters)
    await show_filter_panel(callback.message, state, user, get_text, callback)
    await callback.answer()


@router.callback_query(F.data == "filter:cat:amenities")
async def filter_amenities(callback: CallbackQuery, state: FSMContext, user: any, get_text: any):
    from aiogram.types import InlineKeyboardButton
    from aiogram.utils.keyboard import InlineKeyboardBuilder
    amenities = [
        ("elevator", "search.elevator"),
        ("air_conditioner", "search.air_conditioner"),
        ("parking", "search.parking"),
        ("wifi", "search.wifi"),
        ("furnished", "search.furnished"),
    ]
    builder = InlineKeyboardBuilder()
    for key, label_key in amenities:
        builder.row(InlineKeyboardButton(text=get_text(label_key), callback_data=f"flt:amenity:{key}"))
    builder.row(InlineKeyboardButton(text="🔙", callback_data="filter:cat:back"))
    await callback.message.edit_text(
        get_text("search.category_amenities"),
        reply_markup=builder.as_markup(),
    )
    await callback.answer()


@router.callback_query(F.data == "filter:cat:back")
async def filter_back(callback: CallbackQuery, state: FSMContext, user: any, get_text: any):
    await show_filter_panel(callback.message, state, user, get_text, callback)
    await callback.answer()


@router.callback_query(F.data == "filter:reset")
async def filter_reset(callback: CallbackQuery, state: FSMContext, user: any, get_text: any, db_session: any):
    from src.services.search_service import SearchService
    service = SearchService(db_session)
    await service.save_filter_state(user.telegram_id, {})
    await show_filter_panel(callback.message, state, user, get_text, callback)
    await callback.answer()


@router.callback_query(F.data == "filter:save")
async def filter_save(callback: CallbackQuery, state: FSMContext, user: any, get_text: any, db_session: any):
    from src.services.search_service import SearchService
    from src.services.saved_search_service import SavedSearchService
    search_service = SearchService(db_session)
    saved_service = SavedSearchService(db_session)
    
    filters = await search_service.get_filter_state(user.telegram_id)
    if not filters:
        await callback.answer(get_text("search.no_filters"), show_alert=True)
        return
        
    await saved_service.save_search(
        user_id=user.telegram_id, 
        name=get_text("search.saved_search_default_name", "My Search"), 
        filters=filters
    )
    await callback.answer(get_text("search.search_saved", "Search saved successfully!"), show_alert=True)


@router.callback_query(F.data == "filter:search")
async def execute_search(callback: CallbackQuery, state: FSMContext, user: any, get_text: any, db_session: any):
    from src.services.search_service import SearchService
    service = SearchService(db_session)
    filters = await service.get_filter_state(user.telegram_id)
    if not filters.get("city_id"):
        await callback.answer(get_text("search.city"), show_alert=True)
        return
    await callback.message.edit_text(get_text("common.loading"))
    apartments, total = await service.execute_search(user.telegram_id, filters)
    if not apartments:
        await callback.message.edit_text(
            get_text("results.no_results"),
            reply_markup=filter_categories_keyboard(get_text=get_text),
        )
        await callback.answer()
        return
    apt = apartments[0]
    text = format_apartment_card(apt, position=1, total=total, lang=user.language_code)
    from src.bot.keyboards.inline import apartment_navigation_keyboard
    from src.services.favorite_service import FavoriteService
    fav_service = FavoriteService(db_session)
    is_fav = await fav_service.is_favorite(user.telegram_id, apt.id)
    keyboard = apartment_navigation_keyboard(
        position=1,
        total=total,
        is_favorite=is_fav,
        get_text=get_text,
        apartment_id=str(apt.id),
    )
    await callback.message.edit_text(
        text,
        reply_markup=keyboard,
        parse_mode="Markdown",
    )
    await callback.answer()


@router.callback_query(F.data == "nav:next")
async def next_apartment(callback: CallbackQuery, user: any, get_text: any, db_session: any):
    from src.services.search_service import SearchService
    service = SearchService(db_session)
    apartment_id = await service.get_next_apartment_id(user.telegram_id)
    if not apartment_id:
        await callback.answer(get_text("results.no_results"), show_alert=True)
        return
    import uuid
    apt_service = ApartmentService(db_session)
    apt = await apt_service.get_apartment(uuid.UUID(apartment_id))
    if not apt:
        await callback.answer(get_text("common.error"))
        return
    pos, total = await service.get_current_position(user.telegram_id)
    text = format_apartment_card(apt, position=pos, total=total, lang=user.language_code)
    from src.services.favorite_service import FavoriteService
    fav_service = FavoriteService(db_session)
    is_fav = await fav_service.is_favorite(user.telegram_id, apt.id)
    keyboard = apartment_navigation_keyboard(
        position=pos, total=total, is_favorite=is_fav, get_text=get_text, apartment_id=str(apt.id),
    )
    await callback.message.edit_text(text, reply_markup=keyboard, parse_mode="Markdown")
    await callback.answer()


@router.callback_query(F.data == "nav:prev")
async def prev_apartment(callback: CallbackQuery, user: any, get_text: any, db_session: any):
    from src.services.search_service import SearchService
    service = SearchService(db_session)
    apartment_id = await service.get_previous_apartment_id(user.telegram_id)
    if not apartment_id:
        await callback.answer("Birinchi kvartira", show_alert=True)
        return
    import uuid
    apt_service = ApartmentService(db_session)
    apt = await apt_service.get_apartment(uuid.UUID(apartment_id))
    if not apt:
        await callback.answer(get_text("common.error"))
        return
    pos, total = await service.get_current_position(user.telegram_id)
    text = format_apartment_card(apt, position=pos, total=total, lang=user.language_code)
    from src.services.favorite_service import FavoriteService
    fav_service = FavoriteService(db_session)
    is_fav = await fav_service.is_favorite(user.telegram_id, apt.id)
    keyboard = apartment_navigation_keyboard(
        position=pos, total=total, is_favorite=is_fav, get_text=get_text, apartment_id=str(apt.id),
    )
    await callback.message.edit_text(text, reply_markup=keyboard, parse_mode="Markdown")
    await callback.answer()


@router.callback_query(F.data.startswith("act:fav:"))
async def toggle_favorite(callback: CallbackQuery, user: any, get_text: any, db_session: any):
    apartment_id = callback.data.split(":")[2]
    import uuid
    from src.services.favorite_service import FavoriteService
    service = FavoriteService(db_session)
    is_now_fav = await service.toggle_favorite(user.telegram_id, uuid.UUID(apartment_id))
    await callback.answer(
        get_text("favorites.added") if is_now_fav else get_text("favorites.removed"),
        show_alert=False,
    )
    from src.bot.keyboards.inline import apartment_navigation_keyboard
    from src.services.search_service import SearchService
    search_service = SearchService(db_session)
    pos, total = await search_service.get_current_position(user.telegram_id)
    current_id = await search_service.get_current_apartment_id(user.telegram_id)
    if current_id == apartment_id:
        keyboard = apartment_navigation_keyboard(
            position=pos, total=total, is_favorite=is_now_fav,
            get_text=get_text, apartment_id=apartment_id,
        )
        await callback.message.edit_reply_markup(reply_markup=keyboard)


@router.callback_query(F.data == "nav:back")
async def back_to_filters(callback: CallbackQuery, state: FSMContext, user: any, get_text: any):
    from src.bot.keyboards.inline import filter_categories_keyboard
    keyboard = filter_categories_keyboard(get_text=get_text)
    await callback.message.edit_text(
        get_text("search.title"),
        reply_markup=keyboard,
    )
    await callback.answer()


@router.callback_query(F.data == "nav:close")
async def close_search(callback: CallbackQuery, state: FSMContext, user: any, get_text: any):
    keyboard = main_menu_keyboard(is_admin=user.is_admin, get_text=get_text)
    await callback.message.edit_text(
        "🏠 *Bosh menyu*",
        reply_markup=keyboard,
        parse_mode="Markdown",
    )
    await callback.answer()


@router.callback_query(F.data == "nav:info")
async def search_info(callback: CallbackQuery, user: any, db_session: any):
    from src.services.search_service import SearchService
    service = SearchService(db_session)
    pos, total = await service.get_current_position(user.telegram_id)
    await callback.answer(f"📋 {pos}/{total}", show_alert=False)
