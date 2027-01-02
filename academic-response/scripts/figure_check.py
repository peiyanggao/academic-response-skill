"""Read-only checks at the placed width of a figure. / 按排版宽度只读核查图件。"""
import argparse
import json
import math
from pathlib import Path
import re
import sys
import unicodedata
import warnings


def require(ok, message):
    if not ok:
        raise ValueError(message)


def positive(value):
    try:
        number = float(value)
    except (ValueError, TypeError, OverflowError):
        number = 0
    require(math.isfinite(number) and 0.001 <= number <= 1_000_000,
            "Check width or threshold / 检查宽度或阈值")
    return number


def dimensions(width, height):
    require(all(type(v) is int and 0 < v <= 100_000_000 for v in (width, height)),
            "Invalid pixel dimensions / 像素尺寸无效")
    return width, height


def measurement(value, minimum):
    require(math.isfinite(value) and value > 0, "Invalid geometry / 尺寸无效")
    record = {"value": round(value, 4)}
    if minimum is not None:
        record.update(minimum=minimum, below_minimum=value < minimum and
                      not math.isclose(value, minimum, rel_tol=1e-10))
    return record


def raster(width, height, width_mm, min_ppi):
    dimensions(width, height)
    require(width_mm is not None, "Give the placed width in mm / 需提供排版宽度（毫米）")
    return {"pixels": [width, height], "width_mm": width_mm, "height_mm": round(height * width_mm / width, 4),
            "ppi": measurement(width * 25.4 / width_mm, min_ppi), "assumes_square_pixels": True,
            "text_check": "unavailable", "orientation": "displayed"}


def read_raster(path):
    try:
        from PIL import Image
    except ImportError:
        raise ValueError("Pillow unavailable. Use --pixels / 缺少 Pillow，可用 --pixels")
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        try:
            with Image.open(path, formats=["PNG", "JPEG", "TIFF"]) as image:
                require(getattr(image, "n_frames", 1) == 1,
                        "Select a single image / 请选择单帧图像")
                width, height = image.size
                # Some TIFF readers apply orientation while loading. Do not assume which.
                require(image.getexif().get(274, 1) == 1,
                        "Nonstandard orientation. Use displayed --pixels / 请用实际显示方向的像素尺寸")
                return dimensions(width, height)
        except (OSError, Warning, Image.DecompressionBombError, SyntaxError, TypeError, OverflowError):
            raise ValueError("Cannot read image dimensions / 无法读取图像尺寸")


def normalize(text):
    return " ".join(unicodedata.normalize("NFC", text).split())


def read_json(stream):
    raw = stream.read(65537)
    require(len(raw) <= 65536, "Checklist too large / 清单过大")
    return json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique_fields)


def labels_from(stream):
    return parse_labels(read_json(stream))


def parse_labels(labels):
    if type(labels) is dict:
        require(set(labels) and set(labels) <= {"expected", "retired"} and
                all(type(items) is list and items for items in labels.values()),
                "Use expected or retired lists / 使用 expected 或 retired 标签数组")
        groups = [kind for kind, items in labels.items() for _ in items]
        labels = [label for items in labels.values() for label in items]
    else:
        groups = None
    require(type(labels) is list and 1 <= len(labels) <= 100 and
            all(type(s) is str and s.isprintable() and 0 < len(normalize(s)) <= 180 for s in labels),
            "Give a JSON array of 1–100 single-line labels / 需提供 1 至 100 项单行标签组成的 JSON 数组")
    labels = list(map(normalize, labels))
    require(len(labels) == len(set(labels)), "Duplicate label / 标签重复")
    return list(zip(groups, labels)) if groups else labels


def unique_fields(pairs):
    fields = {}
    for key, value in pairs:
        require(key not in fields, "Duplicate field / 字段重复")
        fields[key] = value
    return fields


def label_hits(lines, labels, whole=False, crossing=(), transparent=(), elsewhere=()):
    """Report counts by index only. Never disclose manuscript strings."""
    out = []
    for index, query in enumerate(labels, 1):
        kind, label = query if isinstance(query, tuple) else (None, query)
        # Adjacent Chinese prose is common. Avoid matching Fig. 2 within Fig. 2a or 20.
        left = r"(?<![a-zA-Z0-9_])" if label[0].isascii() and label[0].isalnum() else ""
        right = r"(?![a-zA-Z0-9_])" if label[-1].isascii() and label[-1].isalnum() else ""
        pattern = re.compile(left + re.escape(label) + right)
        phrases = sum(bool(pattern.search(line)) for line in lines) if lines else None
        complete = lines.count(label) if lines else None
        outside = crossing.count(label) if whole else sum(bool(pattern.search(line)) for line in crossing)
        hidden = transparent.count(label) if whole else sum(bool(pattern.search(line)) for line in transparent)
        other = elsewhere.count(label) if whole else sum(bool(pattern.search(line)) for line in elsewhere)
        hits = complete if whole else phrases
        item = {"label": index, "matching_lines": hits, "whole_line_matches": complete,
                "inside_longer_lines": phrases - complete if lines else None,
                "excluded_matching_lines": outside, "transparent_matching_lines": hidden}
        if other:
            item["other_region_matches"] = other
            if kind == "expected" and not (hits or outside or hidden):
                item["check_requested_placement"] = True
        if kind:
            item["role"] = kind
            if hidden and not hits:
                item["finding"] = "check_text_visibility"
            elif outside and not hits:
                item["finding"] = "check_region_boundary"
            elif not lines:
                item["finding"] = "no_text"
            elif phrases and not complete and whole:
                item["finding"] = "fragment_only_check_visually"
            elif kind == "retired":
                item["finding"] = "old_wording_found" if hits else "no_extracted_match"
            else:
                item["finding"] = "expected_wording_found" if hits else "expected_wording_not_found"
        out.append(item)
    return out


def image_ppi(image, scale, minimum):
    # Each column of the PDF transform maps one full axis of the unit square.
    # Axis-aligned bounding boxes would overstate the size after rotation.
    width, height = dimensions(image["width"], image["height"])
    a, b, c, d, _, _ = image["transform"]
    x, y = math.hypot(a, b), math.hypot(c, d)
    if not (x > 0 and y > 0 and all(map(math.isfinite, (x, y)))) or abs(a*c + b*d) > 1e-5*x*y:
        return {"pixels": [width, height], "ppi_unavailable": True}
    return {"pixels": [width, height],
            "x_ppi": measurement(width * 72 / (x * scale), minimum),
            "y_ppi": measurement(height * 72 / (y * scale), minimum)}


def pdf_metrics(page_width, page_height, lines, sizes, images, *, width_mm, min_pt, min_ppi, labels,
                whole=False, crossing=(), transparent=(), elsewhere=()):
    require(all(math.isfinite(v) and v > 0 for v in (page_width, page_height)), "Invalid PDF page / 页面尺寸无效")
    native_mm = page_width * 25.4 / 72
    scale = width_mm / native_mm if width_mm is not None else 1.0
    require(all(math.isfinite(v) and v > 0 for v in sizes), "Invalid type size / 字号无效")
    return {"width_mm": round(native_mm * scale, 4), "height_mm": round(page_height * scale * 25.4 / 72, 4),
            "width_basis": "placed_page" if width_mm is not None else "native_page",
            "page_scale": round(scale, 6), "extracted_spans": len(sizes),
            "smallest_extracted_pt": measurement(min(sizes) * scale, min_pt) if sizes else None,
            "text_check": "extracted_lines_only" if lines else "unavailable",
            "label_mode": "whole_line" if whole else "phrase",
            "labels": label_hits(lines, labels, whole, crossing, transparent, elsewhere),
            "embedded_images": [image_ppi(img, scale, min_ppi) for img in images]}


def validate_region(region):
    require(len(region) == 4 and 0 <= region[0] < region[2] <= 1 and 0 <= region[1] < region[3] <= 1,
            "Use increasing fractions from 0 to 1 / 区域用 0 至 1 之间递增的坐标表示")
    return region


def panels_from(stream):
    """Read only normalized boxes and public role names. Never return manuscript strings."""
    jobs = read_json(stream)
    require(type(jobs) is list and 1 <= len(jobs) <= 64, "Use 1–64 panels / 需提供 1 至 64 个区域")
    panels, seen = [], set()
    for job in jobs:
        require(type(job) is dict and set(job) <= {"region", "expected", "retired"},
                "Use a region with expected or retired labels / 提供区域和待查标签")
        box = job.get("region")
        require(type(box) is list and len(box) == 4 and all(type(v) in (int, float) for v in box),
                "Each panel needs four numeric coordinates / 每个区域需四个数值坐标")
        validate_region(box)
        require(tuple(box) not in seen, "Duplicate region / 区域重复")
        seen.add(tuple(box))
        labels = parse_labels({k: v for k, v in job.items() if k != "region"})
        panels.append((box, labels))
    return panels


def overlap_hints(boxes, page_rect):
    """Find candidate collisions in displayed text bounds. No text or glyphs leave the tool."""
    # A pair may be printed twice by design. Never use this as a legibility verdict.
    result = {"eligible_boxes": len(boxes), "pairs": [], "truncated": False}
    ordered = sorted(enumerate(boxes, 1), key=lambda row: row[1].y0)
    comparisons = 0
    for i, (first, a) in enumerate(ordered):
        for j in range(i + 1, len(ordered)):
            second, b = ordered[j]
            if b.y0 >= a.y1:
                break
            if comparisons >= 50000 or len(result["pairs"]) >= 24:
                result["truncated"] = True
                return result
            comparisons += 1
            left, top = max(a.x0, b.x0), max(a.y0, b.y0)
            right, bottom = min(a.x1, b.x1), min(a.y1, b.y1)
            if right <= left or bottom <= top:
                continue
            small = min(a.width * a.height, b.width * b.height)
            area = (right - left) * (bottom - top)
            if small <= 0 or area < .35 * small:
                continue
            region = [(x - page_rect.x0) / page_rect.width if k % 2 == 0
                      else (x - page_rect.y0) / page_rect.height
                      for k, x in enumerate((left, top, right, bottom))]
            result["pairs"].append({"box_indices": sorted([first, second]),
                                    "page_region": [round(v, 6) for v in region],
                                    "smaller_box_fraction": round(area / small, 4)})
    return result


def painted_boxes(page):
    # Extraction can merge independent overlapping labels into a single line.
    try:
        import pymupdf
        trace = page.get_texttrace()
        return [pymupdf.Rect(run["bbox"]) * page.rotation_matrix for run in trace
                if run["type"] in (0, 1) and run["opacity"] > 0 and run.get("chars")]
    except (AttributeError, KeyError, RuntimeError, TypeError, ValueError):
        return None


def inspect_region(page, data, image_info, region, *, paint=None, **options):
    import pymupdf
    sizes, lines, images, crossing, transparent = [], [], [], [], []
    opacity_unknown = 0
    elsewhere = []
    text_boxes = []
    excluded = {"text_lines": 0, "images": 0}
    bounds = page.rect
    if region is not None:
        left, top, right, bottom = validate_region(region)
        bounds = pymupdf.Rect(left * bounds.width, top * bounds.height,
                              right * bounds.width, bottom * bounds.height)
    rotation = page.rotation_matrix

    def in_region(item, kind):
        # PDF extraction is unrotated, but the caller identifies the displayed panel.
        box = pymupdf.Rect(item["bbox"]) * rotation
        if bounds.contains(box):
            return True
        if bounds.intersects(box):
            excluded[kind] += 1
            if kind == "text_lines":
                crossing.append(normalize("".join(s["text"] for s in item["spans"])))
        elif (region is not None and kind == "text_lines" and options["labels"]
              and page.rect.contains(box) and not box.is_empty
              and not any(s.get("alpha")==0 for s in item["spans"] if s["text"].strip())):
            elsewhere.append(normalize("".join(s["text"] for s in item["spans"])))
        return False

    for block in data["blocks"]:
        for line in block.get("lines", []):
            if not in_region(line, "text_lines"):
                continue
            spans = line["spans"]
            text = normalize("".join(s["text"] for s in spans))
            if text:
                ink = [s for s in spans if s["text"].strip()]
                # Dropping only the invisible fragment could manufacture a new label.
                # Keep the entire uncertain line out of the normal match and size counts.
                if any(s.get("alpha") == 0 for s in ink):
                    transparent.append(text)
                    continue
                if any(s.get("alpha") is None for s in ink):
                    opacity_unknown += 1
                lines.append(text)
                text_boxes.append(pymupdf.Rect(line["bbox"]) * rotation)
                sizes.extend(s["size"] for s in ink)
    for image in image_info:
        if in_region(image, "images"):
            images.append(image)
    result = pdf_metrics(page.rect.width, page.rect.height, lines, sizes, images, crossing=crossing,
                         transparent=transparent, elsewhere=elsewhere, **options)
    result["check_requested_placement"] = [row["label"] for row in result["labels"]
                                             if row.get("check_requested_placement")]
    result["transparent_lines_excluded"] = len(transparent)
    result["unknown_opacity_lines"] = opacity_unknown
    # Prefer separate paint operations for merged labels. Retain extraction as a fallback.
    visible = [b for b in paint or [] if bounds.contains(b) and not b.is_empty]
    result["text_overlap_screen"] = dict(basis="painted_runs" if visible else "extracted_lines",
                                         **overlap_hints(visible or text_boxes, page.rect))
    reasons = []
    if result["text_overlap_screen"]["pairs"]:
        reasons.append("possible_text_overlap")
    if result["text_overlap_screen"]["truncated"]:
        reasons.append("overlap_scan_incomplete")
    if transparent:
        reasons.append("check_text_visibility")
    if opacity_unknown and options["labels"]:
        reasons.append("opacity_metadata_unavailable")
    if not lines and not transparent and (options["labels"] or options["min_pt"] is not None):
        reasons.append("no_extractable_text")
    if any(excluded.values()):
        reasons.append("crossing_boundary")
    if any(x["excluded_matching_lines"] for x in result["labels"]):
        reasons.append("check_region_boundary")
    if images and options["labels"]:
        reasons.append("image_labels_not_read")
    if result["label_mode"] == "phrase" and any(x["inside_longer_lines"] for x in result["labels"]):
        reasons.append("match_inside_longer_line")
    if any((x["matching_lines"] or 0) > 1 for x in result["labels"]):
        reasons.append("multiple_matching_lines")
    for row in result["labels"]:
        finding = row.get("finding")
        if finding in ("expected_wording_not_found", "old_wording_found",
                       "fragment_only_check_visually") and finding not in reasons:
            reasons.append(finding)
    if (result["smallest_extracted_pt"] or {}).get("below_minimum"):
        reasons.append("small_type")
    if any(i.get("ppi_unavailable") for i in result["embedded_images"]):
        reasons.append("ppi_unavailable")
    if any(i.get(axis, {}).get("below_minimum") for i in result["embedded_images"]
           for axis in ("x_ppi", "y_ppi")):
        reasons.append("low_density")
    return dict(region=region, crossing_boundary_excluded=excluded, review_reasons=reasons, **result)


def read_pdf(path, page_number, region, *, panels=None, **options):
    try:
        import pymupdf
    except ImportError:
        raise ValueError("PDF inspection requires PyMuPDF / 检查 PDF 需要 PyMuPDF")
    pymupdf.TOOLS.mupdf_display_errors(False)
    pymupdf.TOOLS.mupdf_display_warnings(False)
    try:
        with pymupdf.open(path) as doc:
            require(doc.is_pdf and not doc.needs_pass and doc.page_count,
                    "Supply an accessible PDF / 请提供可读取的 PDF")
            require(doc.page_count == 1 or page_number is not None, "Specify --page for a multi-page PDF / 多页 PDF 请指定页码")
            number = 1 if page_number is None else page_number
            require(1 <= number <= doc.page_count, "Check --page / 页码超出范围")
            page = doc[number - 1]
            data = page.get_text("dict", flags=pymupdf.TEXTFLAGS_DICT & ~pymupdf.TEXT_PRESERVE_IMAGES)
            images = page.get_image_info()
            paint = painted_boxes(page)
            if panels is not None:
                results = [dict(panel=i, **inspect_region(page, data, images, box, paint=paint, labels=labels,
                                                         whole=True, **options))
                           for i, (box, labels) in enumerate(panels, 1)]
                return dict(page=number, panels=results,
                            flagged_panels=[p["panel"] for p in results if p["review_reasons"]])
            return dict(page=number, **inspect_region(page, data, images, region, paint=paint, **options))
    except Exception:
        raise ValueError("Check PDF, access and --page (required for multiple pages) / 核对 PDF 及页码，多页须指定 --page")


def inspect(args, stream):
    minimum, font, width = [positive(x) if x is not None else None for x in
                            (args.min_ppi, args.min_pt, args.width_mm)]
    path = args.figure
    require((path is None) != (args.pixels is None),
            "Use one figure file or --pixels / 请选择一个图件或提供像素尺寸")
    if path is not None:
        require(not path.is_symlink() and path.is_file() and 0 < path.stat().st_size <= 256 * 1024 * 1024,
                "Expected a regular file at most 256 MiB / 需提供不超过 256 MiB 的普通文件")
    require(not args.whole_line or args.labels, "Use --whole-line with --labels / 整行核对需配合 --labels")
    if path and path.suffix.lower() == ".pdf":
        region = validate_region(args.region) if args.region is not None else None
        if args.panels:
            require(region is None, "Supply panel regions only in the list / 在清单内分别指定区域")
            queries = dict(panels=panels_from(stream))
        else:
            queries = dict(labels=labels_from(stream) if args.labels else [], whole=args.whole_line)
        result = read_pdf(path, args.page, region, width_mm=width, min_pt=font, min_ppi=minimum, **queries)
        source = "pdf"
    else:
        require(not args.panels and not args.labels and font is None and args.page is None and args.region is None,
                "Labels, type size, pages and regions require PDF / 仅 PDF 支持检查标签、字号、页码和区域")
        px = read_raster(path) if path else args.pixels
        result = raster(*px, width, minimum)
        source = "raster_header" if path else "supplied_pixels"
    return dict(source=source, visual_inspection_required=True, scientific_content_verified=False, **result)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("figure", type=Path, nargs="?", help="Single PNG, JPEG or TIFF with Pillow, or PDF with PyMuPDF")
    parser.add_argument("--pixels", nargs=2, type=int, metavar=("WIDTH", "HEIGHT"), help="Use known pixel dimensions instead of a file")
    parser.add_argument("--width-mm", type=float, help="Placed width of the entire image or PDF page (optional for PDF)")
    parser.add_argument("--min-ppi", type=float, help="Optional minimum pixel density for raster images")
    parser.add_argument("--min-pt", type=float, help="Optional minimum PDF text size in points")
    parser.add_argument("--page", type=int, help="1-based PDF page number")
    parser.add_argument("--region", type=float, nargs=4, metavar=("LEFT", "TOP", "RIGHT", "BOTTOM"),
                        help="PDF panel fractions (0 to 1) measured from the displayed top-left")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--panels", action="store_true", help="Read an ordered list of PDF regions with whole-line labels from stdin")
    parser.add_argument("--whole-line", action="store_true", help="Match complete lines only with --labels")
    mode.add_argument("--labels", action="store_true", help="Read a label list or JSON object of expected and retired lists from stdin")
    args = parser.parse_args()
    try:
        result = inspect(args, sys.stdin.buffer)
    except (OSError, UnicodeError, RecursionError, json.JSONDecodeError):
        parser.error("Check input and label list / 请核对图件和标签清单")
    except ValueError as exc:
        parser.error(str(exc))
    print(json.dumps(result, allow_nan=False, indent=2))


if __name__ == "__main__":
    main()
