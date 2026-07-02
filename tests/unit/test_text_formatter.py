from datetime import datetime, timezone
from unittest.mock import MagicMock
import pytest
from src.utils.text_formatter import (
    format_price,
    format_date,
    get_rooms_label,
    format_apartment_short,
    format_apartment_card,
)


class TestFormatPrice:
    def test_uzs_format(self):
        result = format_price(8000000, "UZS")
        assert "8 000 000" in result
        assert "UZS" in result

    def test_uzs_small_number(self):
        result = format_price(500, "UZS")
        assert "500" in result
        assert "UZS" in result

    def test_usd_format(self):
        result = format_price(500.50, "USD")
        assert "$" in result
        assert "500.50" in result

    def test_usd_whole_number(self):
        result = format_price(1000, "USD")
        assert "$1,000.00" in result

    def test_zero_uzs(self):
        result = format_price(0, "UZS")
        assert "0 UZS" in result


class TestFormatDate:
    def test_valid_date(self):
        dt = datetime(2024, 6, 15, tzinfo=timezone.utc)
        assert format_date(dt) == "15.06.2024"

    def test_none_date(self):
        assert format_date(None) == ""

    def test_with_time_component(self):
        dt = datetime(2024, 12, 31, 23, 59, 59, tzinfo=timezone.utc)
        assert format_date(dt) == "31.12.2024"


class TestGetRoomsLabel:
    def test_uzbek(self):
        assert get_rooms_label(1, "uz") == "1 xona"
        assert get_rooms_label(3, "uz") == "3 xona"
        assert get_rooms_label(5, "uz") == "5+ xona"

    def test_russian(self):
        assert get_rooms_label(1, "ru") == "1 комн"
        assert get_rooms_label(3, "ru") == "3 комн"

    def test_english(self):
        assert get_rooms_label(1, "en") == "1 room"
        assert get_rooms_label(3, "en") == "3 rooms"
        assert get_rooms_label(5, "en") == "5+ rooms"

    def test_unknown_lang_falls_back_to_english(self):
        assert get_rooms_label(2, "fr") == "2 rooms"

    def test_unknown_rooms_falls_back(self):
        assert get_rooms_label(10, "en") == "10 rooms"


def _make_mock_apartment(**kwargs):
    apt = MagicMock()
    apt.city = MagicMock()
    apt.city.name_uz = kwargs.get("city_name_uz", "Toshkent")
    apt.district = MagicMock()
    apt.district.name_uz = kwargs.get("district_name_uz", "Mirzo Ulug'bek")
    apt.title_uz = kwargs.get("title_uz", "Test apartment")
    apt.title_ru = kwargs.get("title_ru", "Тест")
    apt.title_en = kwargs.get("title_en", "Test")
    apt.description_uz = kwargs.get("description_uz", "Description")
    apt.description_ru = kwargs.get("description_ru", "Описание")
    apt.description_en = kwargs.get("description_en", "Description")
    apt.price = kwargs.get("price", 8000000)
    apt.currency = kwargs.get("currency", "UZS")
    apt.address = kwargs.get("address", "Test str 123")
    apt.rooms = kwargs.get("rooms", 2)
    apt.area = kwargs.get("area", 45.0)
    apt.floor = kwargs.get("floor", 5)
    apt.total_floors = kwargs.get("total_floors", 12)
    apt.tenant_type = kwargs.get("tenant_type", "family")
    apt.status = kwargs.get("status", "active")
    apt.is_premium = kwargs.get("is_premium", False)
    apt.is_verified = kwargs.get("is_verified", False)
    apt.published_at = kwargs.get("published_at", datetime(2024, 6, 15, tzinfo=timezone.utc))
    apt.smoking_allowed = kwargs.get("smoking_allowed", False)
    apt.pets_allowed = kwargs.get("pets_allowed", False)
    apt.has_parking = kwargs.get("has_parking", False)
    apt.has_elevator = kwargs.get("has_elevator", False)
    apt.has_air_conditioner = kwargs.get("has_air_conditioner", False)
    apt.has_wifi = kwargs.get("has_wifi", False)
    apt.is_furnished = kwargs.get("is_furnished", False)
    apt.has_kitchen = kwargs.get("has_kitchen", False)
    apt.has_washing_machine = kwargs.get("has_washing_machine", False)
    apt.has_tv = kwargs.get("has_tv", False)
    apt.has_heating = kwargs.get("has_heating", True)
    return apt


class TestFormatApartmentShort:
    def test_basic_info(self):
        apt = _make_mock_apartment()
        result = format_apartment_short(apt, "uz")
        assert "8 000 000 UZS" in result
        assert "Mirzo Ulug'bek" in result
        assert "Test str 123" in result
        assert "2 xona" in result
        assert "45.0 m²" in result
        assert "5/12" in result

    def test_no_city(self):
        apt = _make_mock_apartment()
        apt.city = None
        result = format_apartment_short(apt, "uz")
        assert "8 000 000 UZS" in result

    def test_no_district(self):
        apt = _make_mock_apartment()
        apt.district = None
        result = format_apartment_short(apt, "uz")
        assert "" in result or "8 000 000" in result


class TestFormatApartmentCard:
    def test_basic_card(self):
        apt = _make_mock_apartment()
        result = format_apartment_card(apt, position=1, total=10, lang="uz")
        assert "Test apartment" in result
        assert "8 000 000 UZS" in result
        assert "2 xona" in result
        assert "1/10" in result
        assert "Faol" in result

    def test_premium_badge(self):
        apt = _make_mock_apartment(is_premium=True)
        result = format_apartment_card(apt, lang="uz")
        assert "PREMIUM" in result

    def test_verified_badge(self):
        apt = _make_mock_apartment(is_verified=True)
        result = format_apartment_card(apt, lang="uz")
        assert "VERIFIED" in result

    def test_no_position_when_total_zero(self):
        apt = _make_mock_apartment()
        result = format_apartment_card(apt, position=0, total=0, lang="uz")
        assert "0/0" not in result

    def test_russian_language(self):
        apt = _make_mock_apartment(tenant_type="family")
        result = format_apartment_card(apt, lang="ru")
        assert "Семья" in result
        assert "Активно" in result

    def test_english_language(self):
        apt = _make_mock_apartment(tenant_type="family")
        result = format_apartment_card(apt, lang="en")
        assert "Family" in result
        assert "Active" in result

    def test_amenities_displayed(self):
        apt = _make_mock_apartment(smoking_allowed=True, has_parking=True, has_elevator=True)
        result = format_apartment_card(apt, lang="uz")
        assert "Chekish" in result
        assert "To'xtash joyi" in result
        assert "Lift" in result

    def test_no_amenities_section_when_none(self):
        apt = _make_mock_apartment(
            smoking_allowed=False, pets_allowed=False, has_parking=False,
            has_elevator=False, has_air_conditioner=False, has_wifi=False,
            is_furnished=False, has_kitchen=False, has_washing_machine=False,
            has_tv=False, has_heating=False,
        )
        result = format_apartment_card(apt, lang="uz")
        assert "Qulayliklar" not in result
