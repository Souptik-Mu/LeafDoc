import csv
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
DATASET_ROOT = ROOT.parent / "dataset"

INPUT_CSV = ROOT / "reports" / "zero_distance_cross_class.csv"
OUTPUT_IMAGE = ROOT / "reports" / "zero_distance_review.jpg"

THUMB_W = 300
THUMB_H = 230
CELL_W = 640
CELL_H = 330
COLUMNS = 2


def load_font(size=15):
    try:
        return ImageFont.truetype("arial.ttf", size)
    except OSError:
        return ImageFont.load_default()


def draw_image(draw, path, x, y, label, filename):
    draw.text((x, y), label, fill="black", font=load_font(17))
    draw.text((x, y + 25), filename[:75], fill="black", font=load_font(12))

    try:
        with Image.open(path) as img:
            img = img.convert("RGB")
            img.thumbnail((THUMB_W, THUMB_H))

            px = x + (THUMB_W - img.width) // 2
            py = y + 50 + (THUMB_H - img.height) // 2

            sheet.paste(img, (px, py))
    except Exception as exc:
        draw.text((x, y + 80), f"Could not load: {exc}", fill="red")


with INPUT_CSV.open("r", encoding="utf-8-sig", newline="") as f:
    pairs = list(csv.DictReader(f))

if not pairs:
    raise SystemExit("No cross-class zero-distance pairs found.")

rows = math.ceil(len(pairs) / COLUMNS)

sheet = Image.new(
    "RGB",
    (COLUMNS * CELL_W, rows * CELL_H),
    "white"
)
draw = ImageDraw.Draw(sheet)

for index, pair in enumerate(pairs):
    col = index % COLUMNS
    row = index // COLUMNS

    x = col * CELL_W
    y = row * CELL_H

    draw.text(
        (x + 10, y + 5),
        f"PAIR {index + 1} | Hamming distance: 0",
        fill="blue",
        font=load_font(19)
    )

    file1 = DATASET_ROOT / pair["file_1"]
    file2 = DATASET_ROOT / pair["file_2"]

    draw_image(
        draw, file1,
        x + 10, y + 35,
        f"CLASS 1: {pair['class_1']}",
        file1.name
    )

    draw_image(
        draw, file2,
        x + 325, y + 35,
        f"CLASS 2: {pair['class_2']}",
        file2.name
    )

    draw.line(
        (x + 5, y + CELL_H - 5, x + CELL_W - 5, y + CELL_H - 5),
        fill="gray",
        width=1
    )

sheet.save(OUTPUT_IMAGE, quality=90)

print("========== VISUAL REVIEW SHEET ==========")
print("Pairs:", len(pairs))
print("Saved:", OUTPUT_IMAGE)
print("Original images were not modified.")