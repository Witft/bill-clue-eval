import json
from src.classifier import classify_clues

ALLOWED_CATEGORIES = [
    "餐饮美食",
    "日用百货",
    "交通出行",
    "服饰装扮",
    "数码电器",
    "家居家装",
    "运动户外",
    "美容美妆",
    "文化休闲",
    "教育培训",
    "生活服务",
    "医疗健康",
    "宠物生活",
    "酒店旅游",
    "通信缴费",
    "生活缴费",
]


def load_cases(path) -> list[dict]:
    case_list = []
    with open(path, "r", encoding="utf-8") as f:
        for line_no, line in enumerate(f, start=1):
            if not line.strip():
                continue
            try:
                case = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"评测集第 {line_no} 行不是合法 JSON") from exc
            if isinstance(case, dict):
                case_list.append(case)
            else:
                raise TypeError("case must can be converted to dict")

    return case_list


def score_predictions(cases, predictions, violations) -> dict:
    cover_num = 0
    should_cover_num = 0

    precision_num = 0
    give_answer_num = 0

    guessing_num = 0
    expect_null_num = 0

    bad_cases = []
    for case in cases:
        expected = case["expected"]
        accepted = [expected] if isinstance(expected, str) else expected
        pred = predictions.get(case["clue"])

        if pred is not None:
            give_answer_num += 1
            if accepted is not None and pred in accepted:
                precision_num += 1

        if accepted is None:
            expect_null_num += 1
            if pred is not None:
                guessing_num += 1

        if accepted is not None:
            should_cover_num += 1
            if pred is not None:
                cover_num += 1

        if accepted is None:
            if pred is not None:
                bad_cases.append({**case, "predicted": pred})
        elif pred not in accepted:
            bad_cases.append({**case, "predicted": pred})

    violation_num = len(violations)
    return {
        "coverage": cover_num / should_cover_num if should_cover_num else None,
        "precision": precision_num / give_answer_num if give_answer_num else None,
        "guessing_rate": guessing_num / expect_null_num if expect_null_num else None,
        "violation_count": violation_num,
        "bad_cases": bad_cases
    }


if __name__ == "__main__":
    cases = load_cases("data/eval_cases.jsonl")
    clues = [case["clue"] for case in cases]
    classify_result = classify_clues(clues, ALLOWED_CATEGORIES)
    if classify_result.error:
        print(f"API错误：{classify_result.error}")
        raise SystemExit(1)
    predictions = classify_result.clean_suggestions
    result = score_predictions(cases, predictions, classify_result.violations)
    print(f"分类延迟：{classify_result.latency_ms} 毫秒")
    print("分数：")
    for key, value in result.items():
        print(f"{key}: {value}")
    print("分类结果：")
    for key, value in predictions.items():
        print(f"{key}: {value}")
    print("vilations:")
    print(classify_result.violations)