"""Minimize worst-case cost over explicit archive states. / 在已列尽的档案版本中使最坏核查成本最低。"""
import argparse
from functools import lru_cache
import json
from pathlib import Path
import sys

MAX_BYTES = 256 * 1024
MAX_STATES = 64
MAX_CHECKS = 12


def require(ok, message):
    if not ok:
        raise ValueError(message)


def unique_keys(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, "Duplicate JSON key / JSON 键重复")
        result[key] = value
    return result


def label(value):
    return (isinstance(value, str) and value and value.strip() == value
            and value.isprintable() and len(value) <= 120)


def validate(data):
    require(type(data) is dict and set(data) == {"costs", "states"},
            "Supply costs and states / 需提供 costs 和 states")
    costs, rows = data["costs"], data["states"]
    require(type(costs) is dict and len(costs) <= MAX_CHECKS,
            f"At most {MAX_CHECKS} checks / 最多 {MAX_CHECKS} 项核查")
    require(all(label(k) and type(v) is int and v >= 0 for k, v in costs.items()),
            "Use named checks with nonnegative integer costs / 成本须为非负整数，核查须有名称")
    require(type(rows) is list and 1 <= len(rows) <= MAX_STATES,
            f"Supply 1 to {MAX_STATES} states / 需提供 1 至 {MAX_STATES} 个版本")
    seen, types = set(), {}
    for row in rows:
        require(type(row) is dict and set(row) == {"id", "action", "readings"},
                "Each state needs id, action and readings / 各版本需有 id、action 和 readings")
        require(label(row["id"]) and row["id"] not in seen and label(row["action"]),
                "Use unique IDs and clear action labels / 版本代号须唯一，行动名称须明确")
        seen.add(row["id"])
        values = row["readings"]
        require(type(values) is dict and set(values) == set(costs),
                "Give every reading exactly once / 各版本须逐项给出确定读数")
        for key, value in values.items():
            require((type(value) is int or label(value)) and types.setdefault(key, type(value)) is type(value),
                    "Use consistent strings or integers per column / 每列统一使用字符串或整数")
    return costs, rows


def plan(data, budget=None):
    """Every possible state has a fixed response to every check. / 各版本的每项读数均须确定。"""
    costs, rows = validate(data)
    require(budget is None or (type(budget) is int and budget >= 0),
            "Use a nonnegative integer budget / 预算须为非负整数")
    summary = {"conditional_on_supplied_states": True}
    # Identical observations cannot separate different actions. / 排除所有读数均相同但行动不同的情形。
    signatures = {}
    for row in rows:
        signature = tuple(row["readings"][k] for k in costs)
        other = signatures.setdefault(signature, row)
        if other["action"] != row["action"]:
            return dict(summary, status="indistinguishable", worst_cost=None,
                        conflict=[{"id": r["id"], "action": r["action"]} for r in (other, row)])

    def split(group, key):
        branches = {}
        for i in group:
            branches.setdefault(rows[i]["readings"][key], []).append(i)
        return {value: tuple(part) for value, part in branches.items()}

    @lru_cache(maxsize=None)
    def solve(group):
        if len({rows[i]["action"] for i in group}) == 1:
            return 0, (), {}
        options = {}
        for key, cost in costs.items():
            parts = split(group, key)
            if len(parts) > 1:
                # Every step eliminates at least one state. / 每步至少排除一个版本。
                options[key] = cost + max(solve(sub)[0] for sub in parts.values())
        best = min(options.values())
        return best, tuple(sorted(k for k, v in options.items() if v == best)), options

    def policy(group):
        cost, choices, _ = solve(group)
        if not choices:
            return {"action": rows[group[0]]["action"], "ids": [rows[i]["id"] for i in group]}
        key = choices[0]
        return {"check": key, "worst_cost": cost,
                "branches": [{"reading": reading, "then": policy(part)}
                             for reading, part in split(group, key).items()]}

    group = tuple(range(len(rows)))
    try:
        cost, choices, options = solve(group)
        result = dict(summary, status="check" if choices else "settled", worst_cost=cost,
                      best_first=list(choices), cost_by_informative_first=options, tree=policy(group))
        if budget is not None:
            result["guaranteed_within_budget"] = cost <= budget
        return result
    finally:
        solve.cache_clear()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", help="Local JSON file or - for stdin / 本机 JSON 文件，- 表示标准输入")
    parser.add_argument("--budget", type=int, help="Total available cost units / 可用总预算")
    args = parser.parse_args(argv)
    try:
        if args.input == "-":
            raw = sys.stdin.buffer.read(MAX_BYTES + 1)
        else:
            with Path(args.input).open("rb") as stream:
                raw = stream.read(MAX_BYTES + 1)
        require(len(raw) <= MAX_BYTES, "Limit input to 256 KiB / 输入上限为 256 KiB")
        result = plan(json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique_keys), args.budget)
    except (OSError, UnicodeError, ValueError, RecursionError) as error:
        if isinstance(error, (OSError, UnicodeError, json.JSONDecodeError, RecursionError)):
            parser.error("Cannot read complete UTF-8 JSON / 无法读取完整的 UTF-8 JSON")
        parser.error(str(error))
    print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
