import pytest
from src.eval import load_cases, score_predictions


def test_load_normal(tmp_path):
    file_path = tmp_path / "sample.jsonl"
    file_path.write_text(
        '{"id": "1", "clue": "咖啡", "expected": "餐饮美食"}\n'
        "\n"
        '{"id": "2", "clue": "明远商贸", "expected": null}\n',
        encoding="utf-8",
    )
    case_list = load_cases(file_path)

    assert len(case_list) == 2
    assert case_list[0]["id"] == "1"
    assert case_list[0]["clue"] == "咖啡"
    assert case_list[0]["expected"] == "餐饮美食"
    assert case_list[1]["id"] == "2"
    assert case_list[1]["clue"] == "明远商贸"
    assert case_list[1]["expected"] is None


def test_load_bad_json(tmp_path):
    file_path = tmp_path / "sample.jsonl"
    file_path.write_text(
        '{"id": "1", "clue": "咖啡", "expected": "餐饮美食"}\n'
        '{"id": "2", "clue": "明远商贸", "expected"}\n',
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="评测集第 2 行不是合法 JSON"):
        load_cases(file_path)


def test_load_json_not_dict(tmp_path):
    file_path = tmp_path / "sample.jsonl"
    file_path.write_text(
        '{"id": "1", "clue": "咖啡", "expected": "餐饮美食"}\n' '["咖啡"]\n',
        encoding="utf-8",
    )
    with pytest.raises(TypeError, match="case must can be converted to dict"):
        load_cases(file_path)


def test_score_predictions(tmp_path):
    file_path = tmp_path / "sample.jsonl"
    file_path.write_text(
        '{"id": "1", "clue": "咖啡", "expected": "餐饮美食"}\n'
        '{"id": "2", "clue": "水果", "expected": "餐饮美食"}\n'
        '{"id": "3", "clue": "帐篷", "expected": "运动户外"}\n'
        '{"id": "4", "clue": "微信转账", "expected": null}\n'
        '{"id": "5", "clue": "转账", "expected": null}\n',
        encoding="utf-8",
    )
    cases = load_cases(file_path)
    clean_predictions = {
        "咖啡": "餐饮美食",
        "水果": "交通出行",
        "转账": "生活服务",
    }
    violations = [
        {
            "reason": "value_not_in_allowed_categories",
            "key": "微信转账",
            "value": "人情往来",
        }
    ]
    score = score_predictions(cases, clean_predictions, violations)

    assert score["coverage"] == 2 / 3
    assert score["precision"] == 1 / 3
    assert score["guessing_rate"] == 1 / 2
    assert score["violation_count"] == 1
    assert len(score["bad_cases"]) == 3


def test_score_no_predictions(tmp_path):
    file_path = tmp_path / "sample.jsonl"
    file_path.write_text(
        '{"id": "1", "clue": "咖啡", "expected": "餐饮美食"}\n'
        '{"id": "2", "clue": "水果", "expected": "餐饮美食"}\n'
        '{"id": "3", "clue": "帐篷", "expected": "运动户外"}\n'
        '{"id": "4", "clue": "微信转账", "expected": null}\n'
        '{"id": "5", "clue": "转账", "expected": null}\n',
        encoding="utf-8",
    )
    cases = load_cases(file_path)
    predictions = {}
    violations = []
    score = score_predictions(cases, predictions, violations)

    assert score["precision"] is None
    assert score["coverage"] == 0.0
    assert score["guessing_rate"] == 0.0


def test_expect_null(tmp_path):
    file_path = tmp_path / "sample.jsonl"
    file_path.write_text(
        '{"id": "4", "clue": "微信转账", "expected": null}\n'
        '{"id": "5", "clue": "转账", "expected": null}\n',
        encoding="utf-8",
    )
    cases = load_cases(file_path)
    predictions = {}
    violations = []
    score = score_predictions(cases, predictions, violations)

    assert score["coverage"] is None


def test_expect_non_null(tmp_path):
    file_path = tmp_path / "sample.jsonl"
    file_path.write_text(
        '{"id": "1", "clue": "咖啡", "expected": "餐饮美食"}\n'
        '{"id": "2", "clue": "水果", "expected": "餐饮美食"}\n'
        '{"id": "3", "clue": "帐篷", "expected": "运动户外"}\n',
        encoding="utf-8",
    )
    cases = load_cases(file_path)
    predictions = {}
    violations = []
    score = score_predictions(cases, predictions, violations)

    assert score["guessing_rate"] is None