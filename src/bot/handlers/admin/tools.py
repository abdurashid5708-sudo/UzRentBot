import io
import json
import uuid
from datetime import datetime, timezone
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, BufferedInputFile
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.filters import StateFilter
from src.bot.keyboards.inline import admin_menu_keyboard
from src.services.apartment_service import ApartmentService
from src.services.analytics_service import AnalyticsService
from src.models.city import City
from src.models.district import District
from sqlalchemy import select

router = Router()


class AdminEditStates(StatesGroup):
    waiting_apartment_id = State()
    choosing_field = State()
    editing_field = State()


class AdminPhotoStates(StatesGroup):
    waiting_apartment_id = State()
    uploading_photos = State()


class AdminImportStates(StatesGroup):
    waiting_json = State()


FIELDS_MAP = {
    "title_uz": "Nomi (UZ)",
    "title_ru": "Nomi (RU)",
    "title_en": "Nomi (EN)",
    "description_uz": "Tavsif (UZ)",
    "description_ru": "Tavsif (RU)",
    "description_en": "Tavsif (EN)",
    "price": "Narx",
    "address": "Manzil",
    "rooms": "Xonalar",
    "area": "Maydon (m²)",
    "floor": "Qavat",
    "total_floors": "Umumiy qavatlar",
    "owner_name": "Egasi ismi",
    "owner_phone": "Telefon raqam",
    "owner_telegram": "Telegram username",
}


@router.callback_query(F.data == "admin:edit")
async def admin_edit_start(callback: CallbackQuery, state: FSMContext):
    await state.set_state(AdminEditStates.waiting_apartment_id)
    await callback.message.edit_text(
        "✏️ *Kvartirani tahrirlash*\n\n"
        "Kvartira ID sini yuboring:",
        parse_mode="Markdown",
        reply_markup=admin_menu_keyboard(),
    )
    await callback.answer()


@router.message(StateFilter(AdminEditStates.waiting_apartment_id))
async def admin_edit_apartment_id(message: Message, state: FSMContext, db_session: any):
    try:
        apt_id = uuid.UUID(message.text.strip())
    except ValueError:
        await message.answer("❌ Noto'g'ri ID format. Qayta urinib ko'ring:")
        return
    service = ApartmentService(db_session)
    apt = await service.get_apartment(apt_id)
    if not apt:
        await message.answer("❌ Kvartira topilmadi. Qayta urinib ko'ring:")
        return
    await state.update_data(apartment_id=str(apt.id))
    await state.set_state(AdminEditStates.choosing_field)
    await show_apartment_details(message, apt)


async def show_apartment_details(message: Message, apt):
    from aiogram.types import InlineKeyboardButton
    from aiogram.utils.keyboard import InlineKeyboardBuilder
    city_name = apt.city.name_uz if apt.city else ""
    district_name = apt.district.name_uz if apt.district else ""
    text = (
        f"🏢 *{apt.title_uz}*\n"
        f"💰 {apt.price} UZS\n"
        f"📍 {city_name}, {district_name}\n"
        f"🛏 {apt.rooms} xona | 📐 {apt.area or '?'} m²\n"
        f"🏢 {apt.floor or '?'}/{apt.total_floors or '?'} qavat\n"
        f"👤 {apt.owner_name} | 📞 {apt.owner_phone}\n"
        f"📌 {apt.status}\n\n"
        f"*Qaysi maydonni tahrirlaysiz?*"
    )
    builder = InlineKeyboardBuilder()
    for field_key, field_label in FIELDS_MAP.items():
        builder.row(InlineKeyboardButton(text=field_label, callback_data=f"adm_edit:{field_key}"))
    builder.row(InlineKeyboardButton(text="🔙", callback_data="menu:admin"))
    await message.answer(text, reply_markup=builder.as_markup(), parse_mode="Markdown")


@router.callback_query(F.data.startswith("adm_edit:"), StateFilter(AdminEditStates.choosing_field))
async def admin_edit_field(callback: CallbackQuery, state: FSMContext):
    field = callback.data.split(":", 1)[1]
    label = FIELDS_MAP.get(field, field)
    await state.update_data(editing_field=field)
    await state.set_state(AdminEditStates.editing_field)
    await callback.message.edit_text(
        f"✏️ *{label}*\n\nYangi qiymatni kiriting:",
        parse_mode="Markdown",
    )
    await callback.answer()


@router.message(StateFilter(AdminEditStates.editing_field))
async def admin_edit_save(message: Message, state: FSMContext, db_session: any):
    data = await state.get_data()
    field = data.get("editing_field")
    apt_id = uuid.UUID(data["apartment_id"])
    new_value = message.text.strip()
    numeric_fields = {"price", "rooms", "area", "floor", "total_floors"}
    if field in numeric_fields:
        try:
            if field == "price":
                new_value = float(new_value)
            else:
                new_value = int(new_value)
        except ValueError:
            await message.answer(f"❌ Noto'g'ri qiymat. Son kiriting:")
            return
    service = ApartmentService(db_session)
    await service.update_apartment(apt_id, {field: new_value})
    await state.clear()
    label = FIELDS_MAP.get(field, field)
    await message.answer(
        f"✅ {label} muvaffaqiyatli o'zgartirildi!",
        reply_markup=admin_menu_keyboard(),
    )


@router.callback_query(F.data == "admin:photos")
async def admin_photos_start(callback: CallbackQuery, state: FSMContext):
    await state.set_state(AdminPhotoStates.waiting_apartment_id)
    await callback.message.edit_text(
        "📸 *Rasm qo'shish*\n\n"
        "Kvartira ID sini yuboring:",
        parse_mode="Markdown",
        reply_markup=admin_menu_keyboard(),
    )
    await callback.answer()


@router.message(StateFilter(AdminPhotoStates.waiting_apartment_id))
async def admin_photos_apartment_id(message: Message, state: FSMContext, db_session: any):
    try:
        apt_id = uuid.UUID(message.text.strip())
    except ValueError:
        await message.answer("❌ Noto'g'ri ID. Qayta urinib ko'ring:")
        return
    service = ApartmentService(db_session)
    apt = await service.get_apartment(apt_id)
    if not apt:
        await message.answer("❌ Kvartira topilmadi. Qayta urinib ko'ring:")
        return
    await state.update_data(apartment_id=str(apt.id), photos=[])
    await state.set_state(AdminPhotoStates.uploading_photos)
    await message.answer(
        f"🏢 *{apt.title_uz}*\n\n"
        "Rasmlarni yuboring. /done tugatish yoki /cancel bekor qilish.",
        parse_mode="Markdown",
    )


@router.message(F.photo, StateFilter(AdminPhotoStates.uploading_photos))
async def admin_photos_upload(message: Message, state: FSMContext):
    data = await state.get_data()
    photos = data.get("photos", [])
    photo = message.photo[-1]
    photos.append({
        "file_id": photo.file_id,
        "file_unique_id": photo.file_unique_id,
        "file_size": photo.file_size,
        "width": photo.width,
        "height": photo.height,
    })
    await state.update_data(photos=photos)
    await message.answer(f"✅ Rasm qabul qilindi ({len(photos)} ta). /done yoki /cancel")


@router.message(F.text == "/done", StateFilter(AdminPhotoStates.uploading_photos))
async def admin_photos_done(message: Message, state: FSMContext, db_session: any):
    data = await state.get_data()
    apt_id = uuid.UUID(data["apartment_id"])
    photos = data.get("photos", [])
    service = ApartmentService(db_session)
    existing = await service.get_photos(apt_id)
    for i, photo_data in enumerate(photos):
        await service.add_photo(
            apartment_id=apt_id,
            telegram_file_id=photo_data["file_id"],
            telegram_file_unique_id=photo_data["file_unique_id"],
            file_size=photo_data.get("file_size"),
            width=photo_data.get("width"),
            height=photo_data.get("height"),
            sort_order=len(existing) + i,
        )
    await state.clear()
    await message.answer(f"✅ {len(photos)} ta rasm qo'shildi!", reply_markup=admin_menu_keyboard())


@router.message(F.text == "/cancel", StateFilter(AdminPhotoStates.uploading_photos))
async def admin_photos_cancel(message: Message, state: FSMContext):
    await state.clear()
    await message.answer("❌ Bekor qilindi", reply_markup=admin_menu_keyboard())


@router.callback_query(F.data == "admin:export")
async def admin_export(callback: CallbackQuery, db_session: any, get_text: any):
    from src.repositories.apartment_repo import ApartmentRepository
    repo = ApartmentRepository(db_session)
    all_apts = await repo.get_many(limit=10000)
    if not all_apts:
        await callback.message.edit_text(
            "📤 Hech qanday kvartira yo'q.",
            reply_markup=admin_menu_keyboard(get_text=get_text),
        )
        await callback.answer()
        return
    lines = ["id|title_uz|title_ru|title_en|price|city_id|district_id|rooms|area|status|owner_name|owner_phone"]
    for a in all_apts:
        lines.append(
            f"{a.id}|{a.title_uz}|{a.title_ru}|{a.title_en}|{a.price}|"
            f"{a.city_id}|{a.district_id}|{a.rooms}|{a.area or ''}|{a.status}|"
            f"{a.owner_name}|{a.owner_phone}"
        )
    csv_text = "\n".join(lines)
    file = BufferedInputFile(csv_text.encode("utf-8"), filename=f"apartments_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv")
    await callback.message.edit_text(
        f"📤 {len(all_apts)} ta kvartira eksport qilindi.",
        reply_markup=admin_menu_keyboard(get_text=get_text),
    )
    await callback.message.answer_document(file)
    await callback.answer()


@router.callback_query(F.data == "admin:import")
async def admin_import_start(callback: CallbackQuery, state: FSMContext):
    await state.set_state(AdminImportStates.waiting_json)
    await callback.message.edit_text(
        "📥 *Import qilish*\n\n"
        "JSON formatdagi ma'lumotlarni yuboring:\n"
        "```\n"
        '[\n'
        '  {\n'
        '    "title_uz": "...",\n'
        '    "title_ru": "...",\n'
        '    "title_en": "...",\n'
        '    "price": 8000000,\n'
        '    "city_id": 1,\n'
        '    "district_id": 1,\n'
        '    "rooms": 2,\n'
        '    "owner_name": "...",\n'
        '    "owner_phone": "+998..."\n'
        '  }\n'
        "]```\n"
        "Faqat `title_uz`, `title_ru`, `title_en`, `price`, `city_id`, `district_id`, "
        "`rooms`, `owner_name`, `owner_phone` majburiy.",
        parse_mode="Markdown",
    )
    await callback.answer()


@router.message(StateFilter(AdminImportStates.waiting_json))
async def admin_import_process(message: Message, state: FSMContext, db_session: any):
    try:
        items = json.loads(message.text.strip())
    except json.JSONDecodeError:
        await message.answer("❌ Noto'g'ri JSON format. Qayta urinib ko'ring:")
        return
    if not isinstance(items, list):
        items = [items]
    service = ApartmentService(db_session)
    success = 0
    errors = []
    for i, item in enumerate(items):
        required = ["title_uz", "title_ru", "title_en", "price", "city_id", "district_id", "rooms", "owner_name", "owner_phone"]
        missing = [k for k in required if k not in item]
        if missing:
            errors.append(f"#{i+1}: missing {missing}")
            continue
        item["status"] = item.get("status", "active")
        item["published_at"] = datetime.now(timezone.utc)
        try:
            await service.create_apartment(item)
            success += 1
        except Exception as e:
            errors.append(f"#{i+1}: {e}")
    await state.clear()
    text = f"✅ {success} ta kvartira import qilindi."
    if errors:
        text += f"\n❌ {len(errors)} ta xatolik:\n" + "\n".join(errors[:5])
    await message.answer(text, reply_markup=admin_menu_keyboard())


@router.callback_query(F.data == "admin:analytics")
async def admin_analytics(callback: CallbackQuery, db_session: any, get_text: any):
    service = AnalyticsService(db_session)
    stats = await service.get_dashboard_stats()
    daily = await service.get_daily_stats(7)
    text = (
        "📊 *Analitika*\n\n"
        f"👥 Jami foydalanuvchilar: {stats.get('total_users', 0)}\n"
        f"🏠 Jami kvartiralar: {stats.get('total', 0)}\n"
        f"✅ Faol: {stats.get('active', 0)}\n"
        f"🚫 Ijaraga berilgan: {stats.get('rented', 0)}\n"
        f"⏳ Band: {stats.get('reserved', 0)}\n"
        f"❌ Nofaol: {stats.get('inactive', 0)}\n"
        f"⭐ Premium: {stats.get('premium', 0)}\n"
        f"🟢 Tasdiqlangan: {stats.get('verified', 0)}\n\n"
        f"*Oxirgi 7 kun:*\n"
        f"🆕 Yangi foydalanuvchilar: {daily.get('new_users', 0)}\n"
        f"🔍 Qidiruvlar: {daily.get('searches', 0)}\n"
        f"👁 Ko'rishlar: {daily.get('views', 0)}"
    )
    await callback.message.edit_text(
        text,
        reply_markup=admin_menu_keyboard(get_text=get_text),
        parse_mode="Markdown",
    )
    await callback.answer()


@router.callback_query(F.data == "admin:backup")
async def admin_backup(callback: CallbackQuery, get_text: any):
    import os
    import shutil
    from pathlib import Path
    from aiogram.types import FSInputFile
    
    backup_dir = Path("backups")
    backup_dir.mkdir(exist_ok=True)
    db_path = Path("data/database.sqlite3")
    
    if not db_path.exists():
        await callback.answer("❌ Baza fayli topilmadi.", show_alert=True)
        return

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_file = backup_dir / f"database_{timestamp}.sqlite3"
    
    try:
        shutil.copy2(db_path, backup_file)
        file = FSInputFile(backup_file)
        await callback.message.answer_document(
            document=file,
            caption=f"📦 *Ma'lumotlar bazasi nusxasi (Backup)*\n🕒 Vaqt: {timestamp}\n💾 Hajmi: {os.path.getsize(backup_file) / 1024 / 1024:.2f} MB",
            parse_mode="Markdown"
        )
        await callback.answer("Backup yaratildi!")
    except Exception as e:
        await callback.answer(f"Xatolik: {str(e)}", show_alert=True)
