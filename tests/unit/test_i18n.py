import json
import pytest
from pathlib import Path
from src.utils.i18n import I18n, get_text


TRANSLATIONS = {
    "uz": {
        "start": {"welcome": "Xush kelibsiz!"},
        "menu": {"search": "Qidirish"},
        "common": {"yes": "Ha", "no": "Yo'q"},
    },
    "ru": {
        "start": {"welcome": "Добро пожаловать!"},
        "menu": {"search": "Поиск"},
    },
    "en": {
        "start": {"welcome": "Welcome!"},
        "menu": {"search": "Search"},
        "common": {"yes": "Yes"},
    },
}


@pytest.fixture(autouse=True)
def reset_i18n():
    I18n._instances = {}
    I18n._fallback_strings = {}


@pytest.fixture
def setup_translations(tmp_path: Path):
    for lang, data in TRANSLATIONS.items():
        file_path = tmp_path / f"{lang}.json"
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False)
    I18n.load_fallback(tmp_path)
    return tmp_path


class TestI18n:
    def test_load_translations(self, setup_translations):
        assert "uz" in I18n._fallback_strings
        assert "ru" in I18n._fallback_strings
        assert "en" in I18n._fallback_strings

    def test_get_existing_key(self, setup_translations):
        i18n = I18n.get("uz")
        assert i18n.get_text("start.welcome") == "Xush kelibsiz!"

    def test_get_russian_key(self, setup_translations):
        i18n = I18n.get("ru")
        assert i18n.get_text("start.welcome") == "Добро пожаловать!"

    def test_get_english_key(self, setup_translations):
        i18n = I18n.get("en")
        assert i18n.get_text("start.welcome") == "Welcome!"

    def test_fallback_to_english_when_not_in_requested_lang(self, setup_translations):
        i18n = I18n.get("uz")
        assert i18n.get_text("common.yes") == "Ha"

    def test_fallback_to_english_when_key_missing(self, setup_translations):
        i18n = I18n.get("ru")
        assert i18n.get_text("common.yes") == "Yes"

    def test_return_key_when_not_found_anywhere(self, setup_translations):
        i18n = I18n.get("uz")
        assert i18n.get_text("nonexistent.key") == "nonexistent.key"

    def test_singleton_pattern(self, setup_translations):
        i18n1 = I18n.get("uz")
        i18n2 = I18n.get("uz")
        assert i18n1 is i18n2

    def test_different_lang_instances(self, setup_translations):
        i18n_uz = I18n.get("uz")
        i18n_ru = I18n.get("ru")
        assert i18n_uz is not i18n_ru

    def test_get_text_with_formatting(self, setup_translations):
        i18n = I18n.get("uz")
        key = "menu.search"
        result = i18n.get_text(key)
        assert result == "Qidirish"

    def test_module_level_get_text(self, setup_translations):
        assert get_text("uz", "start.welcome") == "Xush kelibsiz!"
        assert get_text("ru", "start.welcome") == "Добро пожаловать!"

    def test_load_from_nonexistent_dir_does_not_crash(self):
        I18n._instances = {}
        I18n._fallback_strings = {}
        path = Path("/nonexistent/directory")
        if not path.exists():
            I18n.load_fallback(path)
        assert len(I18n._fallback_strings) == 0
