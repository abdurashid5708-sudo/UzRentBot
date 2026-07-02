import uuid
from datetime import datetime, timezone
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.filters import StateFilter
from src.bot.states.admin_apartment import AdminApartmentStates
from src.bot.keyboards.inline import admin_menu_keyboard, main_menu_keyboard
from src.services.apartment_service import ApartmentService
from src.models.city import City
from src.models.district import District
from sqlalchemy import select

router = Router()


@router.callback_query(F.data == "admin:add")
async def admin_add_start(callback: CallbackQuery, state: FSMContext, user: any, get_text: any):
    await state.set_state(AdminApartmentStates.waiting_title_uz)
    await callback.message.edit_text(
        "🏢 *Yangi kvartira qo'shish*\n\n"
        "1/13. Kvartira nomini kiriting:\n"
        "Misol: `2 xonali kvartira, Mirzo Ulug'bek`",
        parse_mode="Markdown",
    )
    await callback.answer()


@router.message(StateFilter(AdminApartmentStates.waiting_title_uz))
async def admin_title(message: Message, state: FSMContext):
    from src.utils.translator import translate_to_all
    titles = await translate_to_all(message.text)
    await state.update_data(title_uz=titles["uz"], title_ru=titles["ru"], title_en=titles["en"])
    await state.set_state(AdminApartmentStates.waiting_description_uz)
    await message.answer(
        "2/13. Tavsifni kiriting (ixtiyoriy):\n"
        "`-` (chiziqcha) kiriting yoki tavsif yozing"
    )


@router.message(StateFilter(AdminApartmentStates.waiting_description_uz))
async def admin_desc(message: Message, state: FSMContext):
    from src.utils.translator import translate_to_all
    if message.text.strip() == "-":
        descs = {"uz": "", "ru": "", "en": ""}
    else:
        descs = await translate_to_all(message.text)
    await state.update_data(description_uz=descs["uz"], description_ru=descs["ru"], description_en=descs["en"])
    await state.set_state(AdminApartmentStates.waiting_price)
    await message.answer("3/13. Narxni kiriting (USD):\nMisol: `500`")


@router.message(StateFilter(AdminApartmentStates.waiting_price))
async def admin_price(message: Message, state: FSMContext, db_session: any):
    from src.utils.validators import validate_price
    if not validate_price(message.text):
        await message.answer("❌ Noto'g'ri narx. Faqat raqam kiriting.\nMisol: `500`")
        return
    await state.update_data(price=float(message.text), currency="USD")
    query = select(City).where(City.is_active == True).order_by(City.sort_order).limit(1)
    city = (await db_session.execute(query)).scalar_one_or_none()
    if not city:
        await message.answer("❌ Shahar topilmadi. Avval shahar qo'shing.")
        return
    await state.update_data(city_id=city.id)
    await state.set_state(AdminApartmentStates.waiting_district)
    query = select(District).where(District.city_id == city.id, District.is_active == True).order_by(District.sort_order)
    result = await db_session.execute(query)
    districts = result.scalars().all()
    from aiogram.types import InlineKeyboardButton
    from aiogram.utils.keyboard import InlineKeyboardBuilder
    builder = InlineKeyboardBuilder()
    for d in districts:
        builder.row(InlineKeyboardButton(text=f"📍 {d.name_uz}", callback_data=f"admin_district:{d.id}"))
    await message.answer("4/13. Tumanni tanlang:", reply_markup=builder.as_markup())


@router.callback_query(F.data.startswith("admin_district:"), StateFilter(AdminApartmentStates.waiting_district))
async def admin_district(callback: CallbackQuery, state: FSMContext):
    district_id = int(callback.data.split(":")[1])
    await state.update_data(district_id=district_id)
    await state.set_state(AdminApartmentStates.waiting_address)
    await callback.message.edit_text(
        "5/13. Manzilni kiriting:\nMisol: `Chilonzor ko'chasi, 15-uy`"
    )
    await callback.answer()


@router.message(StateFilter(AdminApartmentStates.waiting_address))
async def admin_address(message: Message, state: FSMContext):
    await state.update_data(address=message.text)
    await state.set_state(AdminApartmentStates.waiting_rooms)
    await message.answer("6/13. Xonalar sonini kiriting:\nMisol: `2`")


@router.message(StateFilter(AdminApartmentStates.waiting_rooms))
async def admin_rooms(message: Message, state: FSMContext):
    from src.utils.validators import validate_positive_int
    if not validate_positive_int(message.text):
        await message.answer("❌ Noto'g'ri. Iltimos, son kiriting.")
        return
    await state.update_data(rooms=int(message.text))
    await state.set_state(AdminApartmentStates.waiting_area)
    await message.answer("7/13. Maydonni kiriting (m²):\nMisol: `45`")


@router.message(StateFilter(AdminApartmentStates.waiting_area))
async def admin_area(message: Message, state: FSMContext):
    from src.utils.validators import validate_positive_int
    if not validate_positive_int(message.text):
        await message.answer("❌ Noto'g'ri. Iltimos, son kiriting.")
        return
    await state.update_data(area=float(message.text))
    await state.set_state(AdminApartmentStates.waiting_floor)
    await message.answer("8/13. Qavatni kiriting:\nMisol: `5`")


@router.message(StateFilter(AdminApartmentStates.waiting_floor))
async def admin_floor(message: Message, state: FSMContext):
    from src.utils.validators import validate_positive_int
    if not validate_positive_int(message.text):
        await message.answer("❌ Noto'g'ri. Iltimos, son kiriting.")
        return
    await state.update_data(floor=int(message.text))
    await state.set_state(AdminApartmentStates.waiting_total_floors)
    await message.answer("9/13. Umumiy qavatlarni kiriting:\nMisol: `12`")


@router.message(StateFilter(AdminApartmentStates.waiting_total_floors))
async def admin_total_floors(message: Message, state: FSMContext):
    from src.utils.validators import validate_positive_int
    if not validate_positive_int(message.text):
        await message.answer("❌ Noto'g'ri. Iltimos, son kiriting.")
        return
    await state.update_data(total_floors=int(message.text))
    await state.set_state(AdminApartmentStates.waiting_tenant_type)
    from aiogram.types import InlineKeyboardButton
    from aiogram.utils.keyboard import InlineKeyboardBuilder
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="👨‍👩‍👧‍👧 Oila", callback_data="admin_tenant:family"))
    builder.row(InlineKeyboardButton(text="🎓 Talabalar", callback_data="admin_tenant:students"))
    builder.row(InlineKeyboardButton(text="👩 Qizlar", callback_data="admin_tenant:girls"))
    builder.row(InlineKeyboardButton(text="👨 Yigitlar", callback_data="admin_tenant:boys"))
    builder.row(InlineKeyboardButton(text="👥 Har kim", callback_data="admin_tenant:anyone"))
    await message.answer("10/13. Kim ijaraga olishi mumkin?", reply_markup=builder.as_markup())


@router.callback_query(F.data.startswith("admin_tenant:"), StateFilter(AdminApartmentStates.waiting_tenant_type))
async def admin_tenant_type(callback: CallbackQuery, state: FSMContext):
    tenant = callback.data.split(":")[1]
    await state.update_data(tenant_type=tenant)
    await state.set_state(AdminApartmentStates.waiting_owner_name)
    await callback.message.edit_text("11/13. Egasi ismini kiriting:")
    await callback.answer()


@router.message(StateFilter(AdminApartmentStates.waiting_owner_name))
async def admin_owner_name(message: Message, state: FSMContext):
    await state.update_data(owner_name=message.text)
    await state.set_state(AdminApartmentStates.waiting_owner_phone)
    await message.answer("12/13. Egasi telefon raqamini kiriting:\n+998XXXXXXXXX")


@router.message(StateFilter(AdminApartmentStates.waiting_owner_phone))
async def admin_owner_phone(message: Message, state: FSMContext):
    await state.update_data(owner_phone=message.text)
    await state.set_state(AdminApartmentStates.waiting_owner_telegram)
    await message.answer(
        "13/13. Egasi Telegram username (ixtiyoriy):\n"
        "@username yoki `-` (chiziqcha) kiriting"
    )


@router.message(StateFilter(AdminApartmentStates.waiting_owner_telegram))
async def admin_owner_telegram(message: Message, state: FSMContext):
    tg = message.text.strip()
    if tg == "-":
        tg = None
    await state.update_data(owner_telegram=tg)
    await state.set_state(AdminApartmentStates.waiting_photos)
    await message.answer(
        "Kvartira rasmlarini yuboring (1-20 dona).\n"
        "Rasmlarni yuborib bo'lgach /done yozing.\n"
        "yoki /skip — rasmsiz davom eting."
    )


@router.message(F.photo, StateFilter(AdminApartmentStates.waiting_photos))
async def admin_photos(message: Message, state: FSMContext):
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
    await message.answer(f"✅ Rasm qabul qilindi ({len(photos)} ta). Yana yuboring yoki /done bosing.")


@router.message(F.text == "/done", StateFilter(AdminApartmentStates.waiting_photos))
async def admin_photos_done(message: Message, state: FSMContext):
    await state.set_state(AdminApartmentStates.confirm)
    await show_admin_confirmation(message, state)


@router.message(F.text == "/skip", StateFilter(AdminApartmentStates.waiting_photos))
async def admin_photos_skip(message: Message, state: FSMContext):
    await state.set_state(AdminApartmentStates.confirm)
    await show_admin_confirmation(message, state)


async def show_admin_confirmation(message: Message, state: FSMContext):
    data = await state.get_data()
    text = (
        "📋 *Kvartira ma'lumotlari:*\n\n"
        f"🏢 *Nomi (UZ):* {data.get('title_uz', '')}\n"
        f"🏢 *Nomi (RU):* {data.get('title_ru', '')}\n"
        f"🏢 *Nomi (EN):* {data.get('title_en', '')}\n"
        f"💰 *Narx:* ${data.get('price', '')}\n"
        f"📍 *Tuman:* {data.get('district_id', '')}\n"
        f"📌 *Manzil:* {data.get('address', '')}\n"
        f"🛏 *Xonalar:* {data.get('rooms', '')}\n"
        f"📐 *Maydon:* {data.get('area', '')} m²\n"
        f"🏢 *Qavat:* {data.get('floor', '')}/{data.get('total_floors', '')}\n"
        f"👨 *Ijarachi:* {data.get('tenant_type', '')}\n"
        f"👤 *Egasi:* {data.get('owner_name', '')}\n"
        f"📞 *Tel:* {data.get('owner_phone', '')}\n"
        f"📸 *Rasmlar:* {len(data.get('photos', []))} ta\n\n"
        "✅ Saqlashni tasdiqlaysizmi?"
    )
    from aiogram.types import InlineKeyboardButton
    from aiogram.utils.keyboard import InlineKeyboardBuilder
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="✅ Saqlash", callback_data="admin_confirm:save"),
        InlineKeyboardButton(text="❌ Bekor qilish", callback_data="admin_confirm:cancel"),
    )
    builder.row(
        InlineKeyboardButton(text="✏️ Tahrirlash", callback_data="admin_confirm:edit"),
    )
    await message.answer(text, reply_markup=builder.as_markup(), parse_mode="Markdown")


@router.callback_query(F.data == "admin_confirm:save", StateFilter(AdminApartmentStates.confirm))
async def admin_save(callback: CallbackQuery, state: FSMContext, db_session: any):
    data = await state.get_data()
    service = ApartmentService(db_session)
    apartment_data = {
        "title_uz": data["title_uz"],
        "title_ru": data["title_ru"],
        "title_en": data["title_en"],
        "description_uz": data.get("description_uz", ""),
        "description_ru": data.get("description_ru", ""),
        "description_en": data.get("description_en", ""),
        "price": data["price"],
        "currency": "USD",
        "city_id": data["city_id"],
        "district_id": data["district_id"],
        "address": data.get("address", ""),
        "rooms": data["rooms"],
        "area": data["area"],
        "floor": data["floor"],
        "total_floors": data["total_floors"],
        "tenant_type": data["tenant_type"],
        "owner_name": data["owner_name"],
        "owner_phone": data["owner_phone"],
        "owner_telegram": data.get("owner_telegram"),
        "status": "active",
        "published_at": datetime.now(timezone.utc),
    }
    apartment = await service.create_apartment(apartment_data)
    photos = data.get("photos", [])
    for i, photo_data in enumerate(photos):
        await service.add_photo(
            apartment_id=apartment.id,
            telegram_file_id=photo_data["file_id"],
            telegram_file_unique_id=photo_data["file_unique_id"],
            file_size=photo_data.get("file_size"),
            width=photo_data.get("width"),
            height=photo_data.get("height"),
            sort_order=i,
        )
    
    # Trigger asyncio task for notifications natively
    try:
        from src.tasks.notifications import check_saved_searches_async
        import asyncio
        asyncio.create_task(check_saved_searches_async(str(apartment.id)))
    except Exception as e:
        pass # Ignore errors


    await state.clear()
    from src.bot.keyboards.inline import admin_menu_keyboard
    t = lambda x: x
    await callback.message.edit_text(
        f"✅ Kvartira muvaffaqiyatli qo'shildi!\n🆔 ID: {apartment.id}",
        reply_markup=admin_menu_keyboard(),
    )
    await callback.answer()


@router.callback_query(F.data == "admin_confirm:cancel", StateFilter(AdminApartmentStates.confirm))
async def admin_cancel(callback: CallbackQuery, state: FSMContext, user: any):
    await state.clear()
    await callback.message.edit_text(
        "❌ Bekor qilindi",
        reply_markup=admin_menu_keyboard(),
    )
    await callback.answer()


@router.callback_query(F.data == "admin:stats")
async def admin_stats(callback: CallbackQuery, db_session: any, get_text: any):
    service = ApartmentService(db_session)
    stats = await service.get_stats()
    text = (
        f"📊 *Statistika*\n\n"
        f"Jami: {stats['total']}\n"
        f"Faol: {stats['active']}\n"
        f"Ijaraga berilgan: {stats['rented']}\n"
        f"Band: {stats['reserved']}\n"
        f"⭐ Premium: {stats['premium']}\n"
        f"🟢 Tasdiqlangan: {stats['verified']}"
    )
    await callback.message.edit_text(
        text,
        reply_markup=admin_menu_keyboard(get_text=get_text),
        parse_mode="Markdown",
    )
    await callback.answer()
