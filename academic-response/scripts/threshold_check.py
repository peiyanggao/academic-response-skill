"""Compare two inclusion rules or two reports of a bound. / 对照纳入规则或同一界限的两种写法。"""
import json
import operator
import re
import sys
from decimal import Decimal

OPS = {"<": operator.lt, "<=": operator.le, ">": operator.gt, ">=": operator.ge}
SIGNS = {"≤": "<=", "≥": ">="}
ERROR = "Use two inclusion rules for the same question and exact scale. / 请确认纳入规则用途、单位和精度相同。"
COUNTS = "Use distinct exact decimal strings and positive integer frequencies. / 请提供互异的精确十进制数值字符串和正整数频数。"


def check(ok, message=ERROR):
    if not ok:
        raise ValueError(message)


def unique_keys(pairs):
    result = {}
    for k, v in pairs:
        check(k not in result)
        result[k] = v
    return result


def number(value):
    # Keep decimal notation exact, including scientific notation. Never parse a binary float.
    # 只接受十进制字符串和科学记数法。避免先转浮点数再解释边界。
    check(isinstance(value, str) and len(value) <= 80 and
          re.fullmatch(r"[+-]?(?:[0-9]+(?:[.][0-9]+)?|[.][0-9]+)(?:[eE][+-]?[0-9]{1,3})?", value), COUNTS)
    return Decimal(value)


def pair(item, message=ERROR):
    check(isinstance(item, list) and len(item) == 2, message)
    return item


def rule(item):
    sign, threshold = pair(item)
    check(isinstance(sign, str))
    sign = SIGNS.get(sign, sign)
    check(sign in OPS)
    return OPS[sign], number(threshold)


def compare(data):
    """Input is an author's description. No attempt to read analysis code or files."""
    check(isinstance(data, dict) and set(data) - {"counts"} == {"comparable", "reported", "applied"})
    check(data["comparable"] is True)
    left, a = rule(data["reported"])
    right, b = rule(data["applied"])
    order = "same" if a == b else ("reported_lower" if a < b else "applied_lower")
    # Each integer position encodes an open interval or a boundary point.
    # 在整数位置上比较顺序，避免用浮点数模拟“稍大一点”。
    labels = (["below", "equal", "above"] if a == b else
              ["below_both", "at_lower", "between", "at_upper", "above_both"])
    rows = []
    for i, label in enumerate(labels):
        rows.append({"region": label, "reported_keep": left(i, 1 if a <= b else 3),
                     "applied_keep": right(i, 1 if b <= a else 3)})
    result = dict(cutoff_order=order,
                  same_definition=all(r["reported_keep"] == r["applied_keep"] for r in rows),
                  regions=rows, observed=None,
                  scope="Given rules and supplied counts only. Check the actual run, scope and downstream results. / "
                        "只核输入的规则和计数。另核实际执行、适用范围与后续结果。")
    if "counts" in data:
        entries = data["counts"]
        check(isinstance(entries, list) and 1 <= len(entries) <= 1000, COUNTS)
        records = []
        for item in entries:
            text, count = pair(item, COUNTS)
            check(type(count) is int and 0 < count <= 10**12, COUNTS)
            records.append((number(text), count))
        records.sort()
        check(all(x[0] != y[0] for x, y in zip(records, records[1:])), COUNTS)
        tally = {"both": 0, "reported_only": 0, "applied_only": 0, "neither": 0}
        for value, n in records:
            one, two = left(value, a), right(value, b)
            category = ("both" if two else "reported_only") if one else ("applied_only" if two else "neither")
            tally[category] += n
        result["observed"] = dict(tally, total=sum(tally.values()),
                                  changed=tally["reported_only"] + tally["applied_only"])
    return result


# Alternative transcriptions of one reported bound, never two endpoints of an interval.
# 比较同一条界限的两种写法，不用于比较区间的两个端点。
BOUND_LABELS = {
    "<": ("<", "less than", "below", "小于", "低于"),
    "<=": ("<=", "≤", "at most", "no more than", "less than or equal to", "至多", "不超过", "小于等于", "小于或等于"),
    ">": (">", "greater than", "above", "大于", "高于"),
    ">=": (">=", "≥", "at least", "no less than", "greater than or equal to", "至少", "不低于", "大于等于", "大于或等于"),
}
BOUND_SIGNS = {name: op for op, labels in BOUND_LABELS.items() for name in labels}
SCOPE = ("same_quantity", "same_purpose", "same_conditions", "same_scale", "same_precision")
BOUND_ERROR = "Check scope and the two exact bound statements. / 请核实所指范围和两处界限的精确写法。"


def bound(item):
    label, value = pair(item, BOUND_ERROR)
    check(isinstance(label, str) and len(label) <= 64, BOUND_ERROR)
    op = BOUND_SIGNS.get(" ".join(label.casefold().split()))
    check(op is not None, BOUND_ERROR)
    return op, number(value)


def compare_bounds(data):
    """Check whether the two reported inequalities agree, without deciding which is correct."""
    check(isinstance(data, dict) and set(data) == {"kind", "scope", "reply", "manuscript"}
          and data["kind"] == "bound", BOUND_ERROR)
    scope = data["scope"]
    check(isinstance(scope, dict) and set(scope) == set(SCOPE)
          and all(v is None or type(v) is bool for v in scope.values()), BOUND_ERROR)
    left, a = bound(data["reply"])
    right, b = bound(data["manuscript"])
    missing = [k for k in SCOPE if scope[k] is not True]
    if missing:
        return dict(compared=False, check_scope=missing, same_statement=None, differences=None,
                    common_values=None, review="check_context",
                    advice="Confirm the flagged context first. / 先核对尚未对齐的条件。")
    differences = [name for name, differs in (("direction", left[0] != right[0]),
                                                ("inclusive", ("=" in left) != ("=" in right)),
                                                ("value", a != b)) if differs]
    # Intersection on a continuous number line. A shared point cannot certify agreement.
    # 只求连续数轴上的交集。即使共享一个点也可能是两个不同的主张。
    common = "range"
    if left[0] != right[0]:
        lower, upper = (a, b) if left[0] == ">" else (b, a)
        if lower == upper and "=" in left and "=" in right:
            common = "boundary_only"
        elif lower >= upper:
            common = "none"
    return dict(compared=True, check_scope=[], same_statement=not differences, differences=differences,
                common_values=common, review="hold" if differences else "verify_source",
                advice=("Hold the disputed bound. Verify the analysis and both page versions. / "
                        "暂缓引用有分歧的界限，回查分析及两版页面。" if differences else
                        "The transcriptions agree. Verify them against the original result. / "
                        "两处转录一致，仍需与原始结果核对。"))


def main():
    try:
        raw = sys.stdin.read(100001)
        check(len(raw) <= 100000)
        data = json.loads(raw, object_pairs_hook=unique_keys)
        result = compare_bounds(data) if isinstance(data, dict) and data.get("kind") == "bound" else compare(data)
    except (ValueError, RecursionError, OSError, OverflowError):
        print("Check threshold input and comparable scope. / 请核对输入格式与可比范围。", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
