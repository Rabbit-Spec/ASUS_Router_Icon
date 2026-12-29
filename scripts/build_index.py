#!/usr/bin/env python3
"""Build 128x128 transparent PNG thumbnails and dist/icons.json for ASUS_Router_Icon."""

import argparse
import hashlib
import json
import re
import sys
from datetime import datetime, timezone, timedelta
from pathlib import Path

# Allow '+' in filenames such as Synology-DS925+.jpg, Galaxy-S25+.jpg, ThinkBook14+.png
FORBIDDEN_CHARS_RE = re.compile(r'[#?&%"\'\\]')
IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".bmp"}
IGNORE_DIRS = {"dist", "scripts", "docs", "node_modules", "__pycache__"}
ASCII_TOKEN_RE = re.compile(r"[A-Za-z0-9]+")


def load_categories_meta(root: Path) -> dict:
    meta_file = root / "categories.json"
    if not meta_file.is_file():
        return {}
    try:
        data = json.loads(meta_file.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception as exc:
        print(f"WARNING: failed to parse categories.json: {exc}", file=sys.stderr)
        return {}


def get_meta(categories_meta: dict, *keys: str) -> dict:
    for k in keys:
        val = categories_meta.get(k)
        if isinstance(val, dict):
            return val
    return {}


def build_pinyin_tokens(text: str, lazy_pinyin, Style) -> str:
    """Generate searchable lowercase pinyin full + initials + ascii tokens."""
    ascii_tokens = [t.lower() for t in ASCII_TOKEN_RE.findall(text)]
    full_parts = lazy_pinyin(text, style=Style.NORMAL, errors="ignore")
    first_parts = lazy_pinyin(text, style=Style.FIRST_LETTER, errors="ignore")

    full_joined = "".join(p.strip().lower() for p in full_parts if p.strip())
    first_joined = "".join(p.strip().lower() for p in first_parts if p.strip())
    spaced = " ".join(p.strip().lower() for p in full_parts if p.strip())

    tokens = []
    for item in [full_joined, first_joined, spaced, *ascii_tokens]:
        if item and item not in tokens:
            tokens.append(item)
    return " ".join(tokens)


def validate_name(name: str, context: str, warnings: list) -> bool:
    if FORBIDDEN_CHARS_RE.search(name):
        msg = f"Forbidden character (# ? & % \" ' \\) in {context}: {name}"
        warnings.append(msg)
        print(f"WARNING: {msg}", file=sys.stderr)
        return False
    return True


def make_thumb(src_path: Path, dst_path: Path, size: int, Image) -> None:
    resampling = getattr(Image, "Resampling", Image).LANCZOS
    with Image.open(src_path) as im:
        rgba = im.convert("RGBA")
        rgba.thumbnail((size, size), resampling)
        canvas = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        offset_x = (size - rgba.width) // 2
        offset_y = (size - rgba.height) // 2
        canvas.paste(rgba, (offset_x, offset_y), rgba)
        canvas.save(dst_path, format="PNG", optimize=True)


def collect_category_targets(icon_root: Path, categories_meta: dict, warnings: list, strict: bool):
    """Return list of (cat_id, cat_dir, group_id, group_zh, cat_zh, cat_en, sort_key)."""
    targets = []
    has_fatal = False

    top_dirs = [
        p for p in icon_root.iterdir()
        if p.is_dir() and not p.name.startswith(".") and p.name not in IGNORE_DIRS
    ]

    for top_dir in top_dirs:
        top_name = top_dir.name
        if not validate_name(top_name, "category directory", warnings):
            if strict:
                has_fatal = True
            continue

        top_meta = get_meta(categories_meta, top_name)
        top_order = top_meta.get("order", 9999)
        sub_dirs = [
            s for s in top_dir.iterdir()
            if s.is_dir() and not s.name.startswith(".") and s.name not in IGNORE_DIRS
        ]
        # Auto-expand any top-level directory containing subdirectories unless explicitly disabled via is_group=false
        if "is_group" in top_meta:
            is_group = bool(top_meta["is_group"])
        else:
            is_group = bool(sub_dirs)

        if is_group:
            group_zh = top_meta.get("zh", top_name)
            for sub_dir in sub_dirs:
                sub_name = sub_dir.name
                cat_id = f"{top_name}/{sub_name}"
                if not validate_name(sub_name, f"sub-category ({cat_id})", warnings):
                    if strict:
                        has_fatal = True
                    continue
                sub_meta = get_meta(categories_meta, cat_id, sub_name)
                sub_order = sub_meta.get("order", 9999)
                targets.append((
                    cat_id,
                    sub_dir,
                    top_name,
                    group_zh,
                    sub_meta.get("zh", sub_name),
                    sub_meta.get("en", sub_name),
                    (top_order, sub_order, sub_name.lower()),
                ))
        else:
            group_id = str(top_meta.get("group") or "")
            group_zh = ""
            if group_id:
                g_meta = get_meta(categories_meta, group_id)
                group_zh = g_meta.get("zh", group_id)
                g_order = g_meta.get("order", 9999)
                sort_key = (g_order, top_order, top_name.lower())
            else:
                sort_key = (top_order, 0, top_name.lower())

            targets.append((
                top_name,
                top_dir,
                group_id,
                group_zh,
                top_meta.get("zh", top_name),
                top_meta.get("en", top_name),
                sort_key,
            ))

    targets.sort(key=lambda item: item[6])
    return targets, has_fatal


def main() -> int:
    parser = argparse.ArgumentParser(description="Build ASCII thumbs and icons.json")
    parser.add_argument("--root", default=".", help="Repository root directory")
    parser.add_argument("--icon-dir", default="ICON", help="Directory containing category folders relative to root")
    parser.add_argument("--out", default="dist", help="Output directory")
    parser.add_argument("--size", type=int, default=128, help="Square thumbnail size in px")
    parser.add_argument("--strict", action="store_true", help="Exit non-zero on invalid names")
    args = parser.parse_args()

    try:
        from PIL import Image
    except ImportError:
        print("ERROR: Pillow is required. Run: pip install pillow", file=sys.stderr)
        return 1

    try:
        from pypinyin import Style, lazy_pinyin
    except ImportError:
        print("ERROR: pypinyin is required. Run: pip install pypinyin", file=sys.stderr)
        return 1

    root = Path(args.root).resolve()
    icon_root = Path(args.icon_dir)
    if not icon_root.is_absolute():
        icon_root = (root / icon_root).resolve()
    if not icon_root.is_dir():
        print(f"ERROR: icon directory not found: {icon_root}", file=sys.stderr)
        return 1

    out_dir = Path(args.out)
    if not out_dir.is_absolute():
        out_dir = (root / out_dir).resolve()
    thumbs_dir = out_dir / "thumbs"
    thumbs_dir.mkdir(parents=True, exist_ok=True)

    categories_meta = load_categories_meta(root)
    warnings = []
    targets, has_fatal = collect_category_targets(icon_root, categories_meta, warnings, args.strict)

    categories = []
    icons = []
    expected_thumbs = set()
    used_ids = set()

    for cat_id, cat_dir, group_id, group_zh, cat_zh, cat_en, _ in targets:
        image_files = sorted(
            [
                f for f in cat_dir.rglob("*")
                if f.is_file() and not f.name.startswith(".") and f.suffix.lower() in IMAGE_EXTS
            ],
            key=lambda p: p.name.lower(),
        )
        if not image_files:
            continue

        cat_entry = {
            "id": cat_id,
            "zh": cat_zh,
            "en": cat_en,
            "group": group_id,
            "group_zh": group_zh,
            "count": 0,
        }
        categories.append(cat_entry)

        for img_path in image_files:
            rel_str = img_path.relative_to(root).as_posix()
            if not validate_name(img_path.name, f"icon file ({rel_str})", warnings):
                if args.strict:
                    has_fatal = True
                continue

            raw_bytes = img_path.read_bytes()
            digest = hashlib.md5(raw_bytes + rel_str.encode("utf-8")).hexdigest()
            icon_id = digest[:10]
            if icon_id in used_ids:
                icon_id = digest[:14]
            used_ids.add(icon_id)

            thumb_name = f"{icon_id}.png"
            thumb_path = thumbs_dir / thumb_name
            expected_thumbs.add(thumb_name)

            if not thumb_path.is_file():
                make_thumb(img_path, thumb_path, args.size, Image)

            stem = img_path.stem.strip()
            py = build_pinyin_tokens(f"{group_zh} {cat_zh} {cat_en} {stem}", lazy_pinyin, Style)

            icons.append({
                "id": icon_id,
                "cat": cat_id,
                "name": stem,
                "py": py,
                "thumb": f"dist/thumbs/{thumb_name}",
                "src": rel_str,
            })
            cat_entry["count"] += 1

    if has_fatal:
        print("Aborted due to --strict validation errors.", file=sys.stderr)
        return 1

    for existing in thumbs_dir.iterdir():
        if existing.is_file() and existing.name not in expected_thumbs:
            existing.unlink()

    index_path = out_dir / "icons.json"
    prev_payload = None
    if index_path.is_file():
        try:
            prev_payload = json.loads(index_path.read_text(encoding="utf-8"))
        except Exception:
            prev_payload = None

    same_content = (
        isinstance(prev_payload, dict)
        and prev_payload.get("categories") == categories
        and prev_payload.get("icons") == icons
    )

    if same_content:
        print(f"Unchanged: {len(icons)} icons across {len(categories)} categories.")
        return 0

    now_cst = datetime.now(timezone(timedelta(hours=8)))
    payload = {
        "version": now_cst.strftime("%Y%m%d.%H%M"),
        "generated_at": now_cst.isoformat(timespec="seconds"),
        "count": len(icons),
        "categories": categories,
        "icons": icons,
    }
    index_path.write_text(
        json.dumps(payload, ensure_ascii=False, separators=(",", ":")),
        encoding="utf-8",
    )
    print(f"Generated {len(icons)} icons across {len(categories)} categories -> {index_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
