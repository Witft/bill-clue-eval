import json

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
    precision_num = 0
    for case in cases:
        expected = case["expected"]
        pred = predictions.get(case["clue"])
        if pred is not None:
            cover_num += 1
        if expected == pred:
            
            
        
            
            