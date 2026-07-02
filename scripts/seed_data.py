"""Seed initial data: cities and districts for Uzbekistan."""
import asyncio
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from src.models.city import City
from src.models.district import District
from src.models.base import Base


UZBEKISTAN_DATA = {
    "Toshkent": {
        "en": "Tashkent",
        "ru": "Ташкент",
        "districts": {
            "Mirzo Ulug'bek": ("Mirzo Ulugbek", "Мирзо Улугбек"),
            "Chilonzor": ("Chilanzar", "Чиланзар"),
            "Yunusobod": ("Yunusabad", "Юнусабад"),
            "Sergeli": ("Sergeli", "Сергели"),
            "Uchtepa": ("Uchtepa", "Учтепа"),
            "Yakkasaroy": ("Yakkasaray", "Яккасарай"),
            "Shayhontohur": ("Shayhantohur", "Шайхантахур"),
            "Olmazor": ("Olmazar", "Алмазар"),
            "Bektemir": ("Bektemir", "Бектемир"),
            "Yangihayot": ("Yangihayat", "Янгихаёт"),
        }
    },
    "Samarqand": {
        "en": "Samarkand",
        "ru": "Самарканд",
        "districts": {
            "Temiryo'l": ("Temiryol", "Темирйул"),
            "Siab": ("Siab", "Сиаб"),
            "Bog'ishamol": ("Bagishamal", "Багишамал"),
        }
    },
    "Buxoro": {
        "en": "Bukhara",
        "ru": "Бухара",
        "districts": {
            "Kogon": ("Kagan", "Каган"),
            "G'ijduvon": ("Gijduvan", "Гиждуван"),
        }
    },
    "Farg'ona": {
        "en": "Fergana",
        "ru": "Фергана",
        "districts": {},
    },
    "Namangan": {
        "en": "Namangan",
        "ru": "Наманган",
        "districts": {},
    },
    "Andijon": {
        "en": "Andijan",
        "ru": "Андижан",
        "districts": {},
    },
    "Nukus": {
        "en": "Nukus",
        "ru": "Нукус",
        "districts": {},
    },
}


async def seed():
    from src.core.database import engine, async_session_factory
    engine = create_async_engine("postgresql+asyncpg://postgres:postgres@localhost:5432/telegram_rental")
    factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async with factory() as session:
        for city_uz, data in UZBEKISTAN_DATA.items():
            existing = await session.get(City, name_uz=city_uz)
            city = City(
                name_uz=city_uz,
                name_ru=data["ru"],
                name_en=data["en"],
                sort_order=list(UZBEKISTAN_DATA.keys()).index(city_uz),
            )
            session.add(city)
            await session.flush()

            for dist_uz, (dist_en, dist_ru) in data["districts"].items():
                district = District(
                    city_id=city.id,
                    name_uz=dist_uz,
                    name_ru=dist_ru,
                    name_en=dist_en,
                    sort_order=list(data["districts"].keys()).index(dist_uz),
                )
                session.add(district)

        await session.commit()
        print("✅ Seed data inserted successfully!")


if __name__ == "__main__":
    asyncio.run(seed())
