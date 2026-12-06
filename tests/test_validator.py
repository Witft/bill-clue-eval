import pytest
from src.validator import sanitize_suggestions

ALLOWED_CATEGORIES = ("餐饮美食", "交通出行", "医疗健康", "生活服务")


def test_valid_suggestions_pass():
    clean, violations = sanitize_suggestions(
        {"咖啡": "餐饮美食"}, ["咖啡"], ALLOWED_CATEGORIES
    )

    assert clean == {"咖啡": "餐饮美食"}
    assert violations == []


def test_width_key_violation():
    clean, violations = sanitize_suggestions(
        {"咖啡：1": "餐饮美食"}, ["咖啡:1"], ALLOWED_CATEGORIES
    )

    assert clean == {}
    assert violations == [
        {"reason": "key_not_in_input_clues", "key": "咖啡：1", "value": "餐饮美食"}
    ]


def test_unexisted_category_violation():
    clean, violations = sanitize_suggestions(
        {"咖啡": "金融服务"}, ["咖啡"], ALLOWED_CATEGORIES
    )

    assert clean == {}
    assert violations == [
        {
            "reason": "value_not_in_allowed_categories",
            "key": "咖啡",
            "value": "金融服务",
        }
    ]


def test_null_treated_as_abstain():
    clean, violations = sanitize_suggestions(
        {"咖啡": None}, ["咖啡"], ALLOWED_CATEGORIES
    )

    assert clean == {}
    assert violations == []


def test_bad_json_violation():
    clean, violations = sanitize_suggestions(
        ("咖啡", None), ["咖啡"], ALLOWED_CATEGORIES
    )

    assert clean == {}
    assert violations == [{"reason": "not_a_dict", "actual_type": "tuple"}]


def test_hash_violation():
    clean, violations = sanitize_suggestions(
        {"咖啡": ["餐饮美食"]}, ["咖啡"], ALLOWED_CATEGORIES
    )

    assert clean == {}
    assert violations == [
        {
            "reason": "value_not_in_allowed_categories",
            "key": "咖啡",
            "value": ["餐饮美食"],
        }
    ]


def test_partial_violation():
    clean, violation = sanitize_suggestions(
        {"咖啡": "餐饮美食", "黄瓜": ["餐饮美食"]}, ["咖啡", "黄瓜"], ALLOWED_CATEGORIES
    )

    assert clean == {"咖啡": "餐饮美食"}
    assert violation == [
        {
            "reason": "value_not_in_allowed_categories",
            "key": "黄瓜",
            "value": ["餐饮美食"],
        }
    ]


def test_type_error_violation():
    with pytest.raises(TypeError, match="input_clues must be a collection of str"):
        sanitize_suggestions({"咖啡": "金融服务"}, "咖啡", ALLOWED_CATEGORIES)
