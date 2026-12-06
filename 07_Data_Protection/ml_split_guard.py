import math
import random
from numbers import Real


def assert_no_group_leakage(train_rows, test_rows, group_by):
    if not group_by:
        raise ValueError("group_by must be provided")
    try:
        train_groups = {row[group_by] for row in train_rows}
        test_groups = {row[group_by] for row in test_rows}
    except (KeyError, TypeError) as error:
        raise ValueError(f"missing or invalid grouping field: {group_by}") from error
    overlap = train_groups & test_groups
    if overlap:
        raise ValueError(f"group leakage detected for {group_by}")
    return True


def split_by_group(rows, *, group_by, test_fraction=0.2, seed=42):
    if not 0 < test_fraction < 1:
        raise ValueError("test_fraction must be between 0 and 1")
    groups = {}
    for row in rows:
        if group_by not in row:
            raise ValueError(f"missing grouping field: {group_by}")
        groups.setdefault(row[group_by], []).append(row)
    if len(groups) < 2:
        raise ValueError("at least two distinct groups are required")

    group_values = list(groups)
    random.Random(seed).shuffle(group_values)
    test_group_count = max(
        1, min(len(group_values) - 1, round(len(group_values) * test_fraction))
    )
    test_groups = set(group_values[:test_group_count])
    train_rows = [
        row for group, group_rows in groups.items() if group not in test_groups
        for row in group_rows
    ]
    test_rows = [
        row for group, group_rows in groups.items() if group in test_groups
        for row in group_rows
    ]
    assert_no_group_leakage(train_rows, test_rows, group_by)
    return train_rows, test_rows


def mean_absolute_error(actual, predicted):
    actual = list(actual)
    predicted = list(predicted)
    if not actual or len(actual) != len(predicted):
        raise ValueError("actual and predicted must have the same non-zero length")
    if any(
        not isinstance(value, Real)
        or isinstance(value, bool)
        or not math.isfinite(value)
        for value in actual + predicted
    ):
        raise ValueError("values must be finite numbers")
    return sum(abs(expected - estimate) for expected, estimate in zip(actual, predicted)) / len(actual)
