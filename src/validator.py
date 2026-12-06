def sanitize_suggestions(
    raw_output: object, input_clues, allowed_categories
) -> tuple[dict[str, str], list[dict]]:

    if not isinstance(input_clues, (list, tuple, set, frozenset)) or not all(
        isinstance(clue, str) for clue in input_clues
    ):
        raise TypeError("input_clues must be a collection of str")

    if not isinstance(allowed_categories, (list, tuple, set, frozenset)) or not all(
        isinstance(category, str) for category in allowed_categories
    ):
        raise TypeError("allowed_categories must be a collection of str")

    violations = []
    if not isinstance(raw_output, dict):
        violations.append(
            {"reason": "not_a_dict", "actual_type": type(raw_output).__name__}
        )
        return {}, violations

    clues_set = set(input_clues)
    allowed_categories_set = set(allowed_categories)

    clean_suggestions = {}

    for key, value in raw_output.items():
        if key not in clues_set:
            violations.append(
                {"reason": "key_not_in_input_clues", "key": key, "value": value}
            )
            continue
        
        if value is None:
            continue
        
        if not isinstance(value, str) or value not in allowed_categories_set:
            violations.append(
                {
                    "reason": "value_not_in_allowed_categories",
                    "key": key,
                    "value": value,
                }
            )
            continue

        clean_suggestions[key] = value

    return clean_suggestions, violations
