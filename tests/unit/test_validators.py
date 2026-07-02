import pytest
from src.utils.validators import (
    validate_phone,
    validate_price,
    validate_positive_int,
    sanitize_text,
)


class TestValidatePhone:
    def test_valid_uzbek_phone(self):
        assert validate_phone("+998901234567") is True

    def test_valid_with_whitespace(self):
        assert validate_phone("  +998901234567  ") is True

    def test_missing_plus(self):
        assert validate_phone("998901234567") is False

    def test_wrong_country_code(self):
        assert validate_phone("+99890123456") is False

    def test_invalid_length(self):
        assert validate_phone("+99890123456") is False

    def test_contains_letters(self):
        assert validate_phone("+99890abc5678") is False

    def test_empty_string(self):
        assert validate_phone("") is False


class TestValidatePrice:
    def test_valid_integer_price(self):
        assert validate_price("5000000") is True

    def test_valid_decimal_price(self):
        assert validate_price("5000000.00") is True

    def test_valid_small_price(self):
        assert validate_price("1") is True

    def test_invalid_negative(self):
        assert validate_price("-5000") is False

    def test_invalid_with_letters(self):
        assert validate_price("5000abc") is False

    def test_invalid_empty(self):
        assert validate_price("") is False

    def test_invalid_with_commas(self):
        assert validate_price("5,000,000") is False

    def test_whitespace_trimmed(self):
        assert validate_price("  5000000  ") is True


class TestValidatePositiveInt:
    def test_valid_positive(self):
        assert validate_positive_int("5") is True

    def test_valid_zero(self):
        assert validate_positive_int("0") is False

    def test_negative(self):
        assert validate_positive_int("-5") is False

    def test_non_numeric(self):
        assert validate_positive_int("abc") is False

    def test_float_string(self):
        assert validate_positive_int("5.5") is False

    def test_empty(self):
        assert validate_positive_int("") is False

    def test_whitespace(self):
        assert validate_positive_int("  10  ") is True

    def test_large_number(self):
        assert validate_positive_int("1000000") is True


class TestSanitizeText:
    def test_basic_escape(self):
        assert sanitize_text("<script>") == "&lt;script&gt;"

    def test_ampersand(self):
        assert sanitize_text("hello & world") == "hello &amp; world"

    def test_quotes(self):
        assert sanitize_text('say "hello"') == "say &quot;hello&quot;"

    def test_whitespace_stripped(self):
        assert sanitize_text("  hello  ") == "hello"

    def test_normal_text_unchanged(self):
        assert sanitize_text("hello world") == "hello world"

    def test_mixed_content(self):
        result = sanitize_text('<a href="x">click</a>')
        assert "<" not in result
        assert ">" not in result
        assert "&lt;" in result
        assert "&gt;" in result
