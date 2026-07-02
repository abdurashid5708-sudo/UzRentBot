from aiogram import Router, F
from aiogram.types import CallbackQuery, Message
from aiogram.fsm.context import FSMContext
from aiogram.filters import StateFilter
from sqlalchemy import select

from src.bot.states.admin_panel import AdminPanelStates
from src.bot.keyboards.admin_keyboards import cities_management_keyboard, city_edit_keyboard, districts_list_keyboard
from src.bot.keyboards.inline import admin_menu_keyboard
from src.repositories.base import BaseRepository
from src.models.city import City
from src.models.district import District
from src.config import ADMIN_IDS

router = Router()


def _is_admin(user: any) -> bool:
    return user.is_admin or user.telegram_id in ADMIN_IDS


@router.callback_query(F.data == "admin:cities")
async def admin_cities_list(callback: CallbackQuery, user: any, db_session: any, get_text: any):
    if not _is_admin(user):
        await callback.answer("🚫 Faqat adminlar uchun", show_alert=True)
        return
    repo = BaseRepository(db_session, City)
    cities = await repo.get_many(order_by="sort_order")
    text = "🏙 *Shaharlarni boshqarish*" + ("" if cities else "\n\nHech qanday shahar yo'q.")
    keyboard = cities_management_keyboard(cities, lang=user.language_code, get_text=get_text) if cities else admin_menu_keyboard(get_text=get_text)
    await callback.message.edit_text(text, reply_markup=keyboard, parse_mode="Markdown")
    await callback.answer()


# --- ADD CITY ---

@router.callback_query(F.data == "adm_city:add")
async def admin_city_add_uz(callback: CallbackQuery, state: FSMContext, user: any):
    if not _is_admin(user):
        await callback.answer("🚫", show_alert=True)
        return
    await state.set_state(AdminPanelStates.city_add_name_uz)
    await callback.message.edit_text("🏙 Yangi shahar nomini kiriting (O'zbekcha):")
    await callback.answer()


@router.message(StateFilter(AdminPanelStates.city_add_name_uz))
async def admin_city_add_ru(message: Message, state: FSMContext):
    await state.update_data(name_uz=message.text)
    await state.set_state(AdminPanelStates.city_add_name_ru)
    await message.answer("Shahar nomini kiriting (Ruscha):")


@router.message(StateFilter(AdminPanelStates.city_add_name_ru))
async def admin_city_add_en(message: Message, state: FSMContext):
    await state.update_data(name_ru=message.text)
    await state.set_state(AdminPanelStates.city_add_name_en)
    await message.answer("Shahar nomini kiriting (Inglizcha):")


@router.message(StateFilter(AdminPanelStates.city_add_name_en))
async def admin_city_save(message: Message, state: FSMContext, db_session: any):
    data = await state.get_data()
    data["name_en"] = message.text
    repo = BaseRepository(db_session, City)
    await repo.create(
        name_uz=data["name_uz"],
        name_ru=data["name_ru"],
        name_en=data["name_en"],
        is_active=True,
        sort_order=0,
    )
    await state.clear()
    cities = await repo.get_many(order_by="sort_order")
    await message.answer(
        f"✅ Shahar «{data['name_uz']}» qo'shildi!",
        reply_markup=cities_management_keyboard(cities),
    )


# --- EDIT CITY ---

@router.callback_query(F.data.startswith("adm_city:edit:"))
async def admin_city_edit(callback: CallbackQuery, user: any, db_session: any, get_text: any):
    if not _is_admin(user):
        await callback.answer("🚫", show_alert=True)
        return
    city_id = int(callback.data.split(":")[2])
    repo = BaseRepository(db_session, City)
    city = await repo.get(id=city_id)
    if not city:
        await callback.answer("❌ Topilmadi", show_alert=True)
        return
    text = (
        f"🏙 *{city.name_uz}*\n"
        f"🇺🇿 {city.name_uz}\n"
        f"🇷🇺 {city.name_ru}\n"
        f"🇬🇧 {city.name_en}\n"
        f"📊 Holat: {'Faol' if city.is_active else 'Nofaol'}"
    )
    await callback.message.edit_text(text, reply_markup=city_edit_keyboard(city_id, get_text=get_text), parse_mode="Markdown")
    await callback.answer()


@router.callback_query(F.data.startswith("adm_city:delete:"))
async def admin_city_delete(callback: CallbackQuery, db_session: any, get_text: any, user: any):
    if not _is_admin(user):
        await callback.answer("🚫", show_alert=True)
        return
    city_id = int(callback.data.split(":")[2])
    repo = BaseRepository(db_session, City)
    await repo.delete(id=city_id)
    cities = await repo.get_many(order_by="sort_order")
    await callback.message.edit_text("✅ Shahar o'chirildi", reply_markup=cities_management_keyboard(cities, get_text=get_text))
    await callback.answer()


@router.callback_query(F.data.startswith("adm_city:districts:"))
async def admin_city_districts(callback: CallbackQuery, db_session: any, get_text: any, user: any):
    if not _is_admin(user):
        await callback.answer("🚫", show_alert=True)
        return
    city_id = int(callback.data.split(":")[2])
    repo = BaseRepository(db_session, District)
    districts = await repo.get_many(city_id=city_id, order_by="sort_order")
    text = f"📍 *Tumanlar*" + ("" if districts else "\n\nHech qanday tuman yo'q.")
    keyboard = districts_list_keyboard(districts, city_id, lang=user.language_code, get_text=get_text)
    await callback.message.edit_text(text, reply_markup=keyboard, parse_mode="Markdown")
    await callback.answer()


# --- ADD DISTRICT ---

@router.callback_query(F.data.startswith("adm_dist:add:"))
async def admin_district_add_name_uz(callback: CallbackQuery, state: FSMContext, user: any):
    if not _is_admin(user):
        await callback.answer("🚫", show_alert=True)
        return
    city_id = int(callback.data.split(":")[2])
    await state.update_data(district_city_id=city_id)
    await state.set_state(AdminPanelStates.district_add_name_uz)
    await callback.message.edit_text("📍 Yangi tuman nomini kiriting (O'zbekcha):")
    await callback.answer()


@router.message(StateFilter(AdminPanelStates.district_add_name_uz))
async def admin_district_ru(message: Message, state: FSMContext):
    await state.update_data(name_uz=message.text)
    await state.set_state(AdminPanelStates.district_add_name_ru)
    await message.answer("Tuman nomini kiriting (Ruscha):")


@router.message(StateFilter(AdminPanelStates.district_add_name_ru))
async def admin_district_en(message: Message, state: FSMContext):
    await state.update_data(name_ru=message.text)
    await state.set_state(AdminPanelStates.district_add_name_en)
    await message.answer("Tuman nomini kiriting (Inglizcha):")


@router.message(StateFilter(AdminPanelStates.district_add_name_en))
async def admin_district_save(message: Message, state: FSMContext, db_session: any):
    data = await state.get_data()
    data["name_en"] = message.text
    repo = BaseRepository(db_session, District)
    await repo.create(
        city_id=data["district_city_id"],
        name_uz=data["name_uz"],
        name_ru=data["name_ru"],
        name_en=data["name_en"],
        is_active=True,
        sort_order=0,
    )
    await state.clear()
    city_id = data["district_city_id"]
    districts = await repo.get_many(city_id=city_id, order_by="sort_order")
    city_repo = BaseRepository(db_session, City)
    city = await city_repo.get(id=city_id)
    cname = city.name_uz if city else ""
    await message.answer(
        f"✅ Tuman «{data['name_uz']}» ({cname}) qo'shildi!",
        reply_markup=districts_list_keyboard(districts, city_id),
    )
