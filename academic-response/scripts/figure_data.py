"""Trace numeric points from results to plot inputs. / 核对结果表与实际绘图输入的点和区间。"""
import argparse
import csv
from decimal import Decimal
from fractions import Fraction
import io
import json
from pathlib import Path
import re
import sys


KEY = ("panel", "series", "point")
AXES = ("x", "y")
REQUIRED = set(KEY + AXES)
ALLOWED = REQUIRED | {"n"} | {a + suffix for a in AXES for suffix in ("_low", "_high", "_unit", "_interval")}
LIMIT = 8 * 1024 * 1024
MAX_ROWS = 50000
NUMBER = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]{1,3})?")


class InvalidInput(ValueError):
    """Only fixed descriptions and record numbers may reach the terminal."""


def require(ok, message):
    if not ok:
        raise InvalidInput(message)


def label(value):
    return (isinstance(value, str) and 0 < len(value) <= 256 and value.isprintable()
            and value == value.strip())


def number(value, where):
    # Exact decimal input, including scientific notation. No tolerance or float rounding.
    require(isinstance(value, str) and len(value) <= 64 and NUMBER.fullmatch(value),
            where + "expected a finite decimal / 需要有限十进制数")
    return Fraction(Decimal(value))


def unique_fields(items):
    obj = {}
    for key, value in items:
        require(key not in obj, "Duplicate setting / 设置字段重复")
        obj[key] = value
    return obj


def settings(raw):
    bad = "Check axis settings / 请核对坐标轴设置"
    require(0 < len(raw) <= 8192, bad)
    # Preserve number literals as decimal strings but keep JSON numbers out of unit names.
    obj = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique_fields,
                     parse_float=Decimal, parse_int=Decimal, parse_constant=lambda _: None)
    require(type(obj) is dict and obj and set(obj) <= set(AXES), bad)
    for spec in obj.values():
        require(type(spec) is dict and spec and set(spec) <= {"from", "to", "factor", "offset", "limits", "log"}, bad)
        require(type(spec.get("log", False)) is bool, bad)
        if set(spec) & {"from", "to", "factor", "offset"}:
            require(label(spec.get("from")) and label(spec.get("to")) and spec["from"] != spec["to"]
                    and "factor" in spec, bad)
            spec["factor"] = number(str(spec["factor"]), "")
            spec["offset"] = number(str(spec.get("offset", 0)), "")
            require(spec["factor"] > 0, bad)
        if "limits" in spec:
            bounds = spec["limits"]
            require(type(bounds) is list and len(bounds) == 2, bad)
            low, high = (number(str(v), "") for v in bounds)
            require(low < high and (not spec.get("log") or low > 0), bad)
            spec["limits"] = (low, high)
    return obj


def load_table(path, side):
    require(path.is_file() and not path.is_symlink(), "Use regular CSV files / 请提供常规 CSV 文件")
    with path.open("rb") as stream:
        raw = stream.read(LIMIT + 1)
    require(0 < len(raw) <= LIMIT, "Check CSV size / 检查 CSV 大小")
    reader = csv.reader(io.StringIO(raw.decode("utf-8-sig"), newline=""), strict=True)
    header = next(reader, [])
    fields = set(header)
    require(len(header) == len(fields) and REQUIRED <= fields <= ALLOWED,
            f"{side} check CSV columns / 检查表头")
    numeric = set(AXES)
    for axis in AXES:
        pair = {axis + "_low", axis + "_high"}
        if fields & pair or axis + "_interval" in fields:
            require(pair <= fields, f"{side} supply both interval endpoints / 请提供成对的区间端点")
            numeric.update(pair)
    rows = {}
    for index, cells in enumerate(reader, 1):
        where = f"{side} #{index} "
        require(index <= MAX_ROWS, "Too many rows / 数据行过多")
        require(len(cells) == len(header) and all(label(s) for s in cells),
                where + "missing or invalid cell / 单元格缺失或格式不符")
        row = dict(zip(header, cells))
        key = tuple(row[k] for k in KEY)
        require(key not in rows, where + "duplicate point key / 点标识重复")
        for field in numeric:
            row[field] = number(row[field], where)
        if "n" in fields:
            require(re.fullmatch(r"[1-9][0-9]{0,14}", row["n"]), where + "check n / 核对样本量")
        rows[key] = (index, row)
    require(rows, f"{side} no observations / 无数据行")
    return fields - set(KEY), rows


def reordered_points(source, plotted):
    """Compare the relative order of shared points within each line, ignoring interleaving."""
    def sequences(rows, other):
        groups = {}
        for key in rows:
            if key in other:
                groups.setdefault(key[:2], []).append(key)
        return groups
    before, after = sequences(source, plotted), sequences(plotted, source)
    return {a for group in before for a, b in zip(before[group], after[group]) if a != b}


def scale_risks(field, value, spec):
    if spec.get("log") and value <= 0:
        yield field + "_nonpositive_log"
    bounds = spec.get("limits")
    if bounds and not bounds[0] <= value <= bounds[1]:
        yield field + "_outside_limits"


def geometry(row, spec, axis, side):
    fields = [axis]
    if axis + "_low" in row:
        low, high = axis + "_low", axis + "_high"
        if row[low] > row[high]:
            yield side + "_" + axis + "_reversed_interval"
        fields.extend((low, high))
    # Limits and log scales apply to displayed coordinates, including interval ends.
    if side == "plotted":
        for field in fields:
            yield from scale_risks(field, row[field], spec)


def compare(source_path, plotted_path, axes, lines=False):
    require(not source_path.samefile(plotted_path),
            "Provide separate results and plot inputs / 结果与绘图输入请分别提供")
    left, source = load_table(source_path, "source")
    right, plotted = load_table(plotted_path, "plotted")
    common = left & right
    for a, spec in axes.items():
        if "factor" in spec:
            require(a + "_unit" in common, "A conversion needs both unit columns / 换算需两表均提供单位列")
    out_of_order = reordered_points(source, plotted) if lines else set()
    issues, counts = [], {}
    matched = 0
    for key in list(source) + [item for item in plotted if item not in source]:
        i, old = source.get(key, (None, None))
        j, new = plotted.get(key, (None, None))
        reasons = []
        if old is None:
            reasons.append("extra_point")
        elif new is None:
            reasons.append("missing_point")
        else:
            matched += 1
            if key in out_of_order:
                reasons.append("line_order")
            if "n" in common and old["n"] != new["n"]:
                reasons.append("n")
        for a in AXES:
            spec = axes.get(a, {})
            if old:
                reasons.extend(geometry(old, spec, a, "source"))
            if new:
                reasons.extend(geometry(new, spec, a, "plotted"))
            unit = a + "_unit"
            # An unconverted or absent endpoint can hide clipping after correction.
            # Project only from a declared, matching source unit. Keep forecasts
            # distinct from actual plotted coordinates and avoid double counting.
            if old and "factor" in spec and old[unit] == spec["from"] and (spec.get("log") or "limits" in spec):
                for field in (a, a + "_low", a + "_high"):
                    if field in old:
                        target = old[field] * spec["factor"] + spec["offset"]
                        for risk in scale_risks(field, target, spec):
                            if risk not in reasons:
                                reasons.append("converted_" + risk)
            if not (old and new):
                continue
            if unit in common:
                if "factor" in spec:
                    if (old[unit], new[unit]) != (spec["from"], spec["to"]):
                        reasons.append(unit)
                elif old[unit] != new[unit]:
                    reasons.append(unit)
            kind = a + "_interval"
            if kind in common and old[kind] != new[kind]:
                reasons.append(kind)
            for field in (a, a + "_low", a + "_high"):
                if field in common and old[field] * spec.get("factor", 1) + spec.get("offset", 0) != new[field]:
                    reasons.append(field)
        if reasons:
            issues.append({"source": i, "plotted": j, "reasons": reasons})
            for reason in reasons:
                counts[reason] = counts.get(reason, 0) + 1
    return {
        "source_rows": len(source), "plotted_rows": len(plotted), "matched_rows": matched,
        "compared_fields": sorted(common), "source_only_fields": sorted(left - right),
        "plotted_only_fields": sorted(right - left), "line_order_checked": lines,
        "conversion_axes": sorted(a for a, s in axes.items() if "factor" in s),
        "limits_axes": sorted(a for a, s in axes.items() if "limits" in s),
        "log_axes": sorted(a for a, s in axes.items() if s.get("log")),
        "flagged": bool(issues or left != right), "issue_counts": counts, "issues": issues,
        "export_checked": False, "scientific_content_verified": False, "visual_inspection_required": True,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("source", type=Path, help="Verified results CSV / 经核对的结果表")
    parser.add_argument("plotted", type=Path, help="Actual plotted data CSV / 实际绘图输入")
    parser.add_argument("--settings", action="store_true", help="Read axis settings as JSON on stdin / 从标准输入读取轴设置")
    parser.add_argument("--lines", action="store_true", help="Check order per line / 逐线核对连点顺序")
    args = parser.parse_args()
    try:
        axes = settings(sys.stdin.buffer.read(8193)) if args.settings else {}
        report = compare(args.source, args.plotted, axes, args.lines)
    except InvalidInput as exc:
        parser.error(str(exc))
    except (ValueError, UnicodeError, RecursionError, OSError, csv.Error, ArithmeticError):
        parser.error("Check local UTF-8 CSV and JSON settings / 检查本地 UTF-8 表格和 JSON 设置")
    print(json.dumps(report))


if __name__ == "__main__":
    main()
