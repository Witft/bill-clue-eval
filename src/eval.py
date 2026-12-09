import json
from src.classifier import classify_clues

ALLOWED_CATEGORIES = ("餐饮美食", "交通出行", "医疗健康", "生活服务")

def load_cases(path) -> list[dict]:
    case_list = []
    with open(path, "r", encoding="utf-8") as f:
        for line_no, line in enumerate(f, start=1):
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
        pred = predictions.get(case["clue"])

        if pred is not None:
            give_answer_num += 1
            if expected == pred:
                precision_num += 1

        if expected is None:
            expect_null_num += 1
            if pred is not None:
                guessing_num += 1

        if expected is not None:
            should_cover_num += 1
            if pred is not None:
                cover_num += 1

        if pred != expected:
            bad_cases.append(case)

    violation_num = len(violations)
    return {
        "coverage": cover_num / should_cover_num,
        "precision": precision_num / give_answer_num,
        "guessing_rate": guessing_num / expect_null_num,
        "violation_count": violation_num,
    }
    
if __name__ == "__main__":
    cases = load_cases()
    clues = [case["clue"] for case in cases]
    classify_result = classify_clues(clues, ALLOWED_CATEGORIES)
    predictions = classify_result.clean_suggestions
    score_
    result = score_predictions(cases, predictions, classify_result.violations)
    print(score_result)