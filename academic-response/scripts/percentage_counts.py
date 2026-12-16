"""Check rounded percentages from unweighted counts. / 检查由未加权计数得到的舍入百分比。"""
import argparse
import json
import re

RULES = ("unknown", "half-up", "half-even")
MEANING = {
    "incompatible": "At least one report cannot come from these counts under the stated assumptions. / 至少一项与计数或舍入假设不相容。",
    "different": "No common integer numerator fits. / 没有同时符合两次报告的整数分子。",
    "same": "Both reports force the same count under the assumptions. / 在给定假设下两次计数只能是同一个数。",
    "unresolved": "The ranges overlap and different counts also fit. / 范围重叠，也允许分子不同。",
}


def bounds(percent, n, ties="unknown", count=None):
    """Return inclusive integer limits, or None for no compatible count. / 返回整数闭区间，无解时返回 None。"""
    match = re.fullmatch(r"([0-9]+)(?:\.([0-9]+))?%?", percent.strip())
    if not match or n < 1 or ties not in RULES:
        raise ValueError("Use a displayed percentage and positive denominator. / 请保留百分比小数位并输入正分母。")
    frac = match[2] or ""
    scale = 10 ** len(frac)
    shown = int(match[1] + frac)
    if shown > 100 * scale or (count is not None and not 0 <= count <= n):
        raise ValueError("Expect 0–100 percent and a count from 0 to N. / 百分比限 0–100，计数限 0 至 N。")

    # Compare 200 * scale * k with n * (2 * shown ± 1) exactly.
    # 把左右端点化为整数比较，避免浮点误差。
    step = 200 * scale
    left, right = n * (2 * shown - 1), n * (2 * shown + 1)
    lower_open = ties == "half-even" and shown % 2 == 1
    upper_open = ties == "half-up" or lower_open
    lo = max(0, (left + lower_open + step - 1) // step)
    hi = min(n, (right - upper_open) // step)
    if count is not None:
        return [count, count] if lo <= count <= hi else None
    return [lo, hi] if lo <= hi else None


def compare(old, new):
    if old is None or new is None:
        return "incompatible", None
    lo, hi = max(old[0], new[0]), min(old[1], new[1])
    if lo > hi:
        return "different", None
    if old == new and lo == hi:
        return "same", [lo, hi]
    return "unresolved", [lo, hi]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for label in ("old", "new"):
        parser.add_argument(label + "_percent", help="Displayed percent, e.g. 3.20 / 显示的百分数，如 3.20")
        parser.add_argument(label + "_n", type=int, help="Denominator / 分母")
        parser.add_argument("--" + label + "-count", type=int, help="Known numerator / 已知的分子")
    parser.add_argument("--ties", choices=RULES, default="unknown",
                        help="Nearest rounding. Unknown includes both ties. / 就近舍入，规则未知时保留两端中点。")
    args = parser.parse_args()
    try:
        old = bounds(args.old_percent, args.old_n, args.ties, args.old_count)
        new = bounds(args.new_percent, args.new_n, args.ties, args.new_count)
    except ValueError as exc:
        parser.error(str(exc))
    status, shared = compare(old, new)
    print(json.dumps({
        "ties": args.ties, "old_range": old, "new_range": new, "shared_range": shared,
        "status": status, "interpretation": MEANING[status],
        "scope": "Unweighted counts with nearest rounding. Arithmetic alone cannot establish membership or cause. / 未加权计数且就近舍入。仅凭算术不能确定成员或成因。",
    }, ensure_ascii=False))


if __name__ == "__main__":
    main()
