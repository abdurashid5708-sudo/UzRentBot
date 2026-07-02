import json
from pathlib import Path
from typing import Any


class I18n:
    _instances: dict[str, "I18n"] = {}
    _fallback_strings: dict[str, dict[str, str]] = {}

    def __init__(self, lang: str = "uz"):
        self.lang = lang

    @classmethod
    def load_fallback(cls, translations_dir: str | Path) -> None:
        base = Path(translations_dir)
        for lang_file in base.glob("*.json"):
            lang_code = lang_file.stem
            with open(lang_file, "r", encoding="utf-8") as f:
                cls._fallback_strings[lang_code] = json.load(f)

    @classmethod
    def get(cls, lang: str = "uz") -> "I18n":
        if lang not in cls._instances:
            cls._instances[lang] = cls(lang)
        return cls._instances[lang]

    def get_text(self, key: str, **kwargs: Any) -> str:
        fallback = self._fallback_strings.get(self.lang, {})
        parts = key.split(".")
        value: Any = fallback
        for part in parts:
            if isinstance(value, dict):
                value = value.get(part)
            else:
                value = None
                break
        if value is None:
            fallback_en = self._fallback_strings.get("en", {})
            value = fallback_en
            for part in parts:
                if isinstance(value, dict):
                    value = value.get(part)
                else:
                    return key
            if value is None:
                return key
        if kwargs:
            try:
                return value.format(**kwargs)
            except KeyError:
                return value
        return value


def get_text(lang: str, key: str, **kwargs: Any) -> str:
    return I18n.get(lang).get_text(key, **kwargs)
