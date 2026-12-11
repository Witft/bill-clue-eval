import pytest
from src.eval import load_cases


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
        '{"id": "1", "clue": "咖啡", "expected": "餐饮美食"}\n'
        '["咖啡"]\n',
        encoding="utf-8",
    )
    with pytest.raises(TypeError, match="case must can be converted to dict"):
        load_cases(file_path)

def test_    