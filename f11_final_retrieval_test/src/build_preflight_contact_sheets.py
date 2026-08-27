from __future__ import annotations

import json
import textwrap
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parents[1]
INPUT = ROOT / "outputs" / "f11_preflight_audit_check.json"
OUTPUT = ROOT / "audit" / "views"
WIDTH = 1400


def wrapped(draw: ImageDraw.ImageDraw, text: str, width: int = 130) -> list[str]:
    return textwrap.wrap(text, width=width) or [""]


def main() -> None:
    payload = json.loads(INPUT.read_text(encoding="utf-8"))
    OUTPUT.mkdir(parents=True, exist_ok=True)
    font = ImageFont.load_default(size=22)
    for record in payload["records"]:
        header_lines = []
        for value in (
            f"#{record['spotcheck_order']:02d} {record['sample_id']} | {record['audit_status']}",
            f"RAW {record['raw_evidence_pages']} -> AUDITED {record['audited_evidence_pages']}",
            f"Q: {record['question']}",
            f"A: {record['answer']}",
            f"RATIONALE: {record['audit_reason']}",
        ):
            header_lines.extend(wrapped(None, value))
        header_h = 34 * len(header_lines) + 24
        page_images = []
        for page_idx, image_path in zip(record["reviewed_page_indices"], record["rendered_images"]):
            image = Image.open(image_path).convert("RGB")
            target_w = WIDTH
            target_h = round(image.height * target_w / image.width)
            image = image.resize((target_w, target_h), Image.Resampling.LANCZOS)
            label = Image.new("RGB", (WIDTH, 42), "#1f2937")
            ImageDraw.Draw(label).text((12, 8), f"PDF page_idx={page_idx}", font=font, fill="white")
            page_images.append((label, image))
        total_h = header_h + sum(label.height + image.height for label, image in page_images)
        sheet = Image.new("RGB", (WIDTH, total_h), "white")
        draw = ImageDraw.Draw(sheet)
        y = 12
        for line in header_lines:
            draw.text((14, y), line, font=font, fill="black")
            y += 34
        y = header_h
        for label, image in page_images:
            sheet.paste(label, (0, y)); y += label.height
            sheet.paste(image, (0, y)); y += image.height
        target = OUTPUT / f"{record['spotcheck_order']:02d}_{record['sample_id']}.jpg"
        sheet.save(target, quality=88, optimize=True)
        print(target)


if __name__ == "__main__":
    main()
