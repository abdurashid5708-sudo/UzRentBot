from deep_translator import GoogleTranslator


async def translate_text(text: str, target_lang: str, source_lang: str = "auto") -> str:
    try:
        result = GoogleTranslator(source=source_lang, target=target_lang).translate(text)
        return result or text
    except Exception:
        return text


async def translate_to_all(text: str, source_lang: str = "auto") -> dict[str, str]:
    return {
        "uz": text,
        "ru": await translate_text(text, "ru", source_lang),
        "en": await translate_text(text, "en", source_lang),
    }
