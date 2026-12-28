import csv
from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
csv_path = ROOT / "models" / "early_blight_to_septoria_images_v5.csv"
output = ROOT / "models" / "early_blight_to_septoria_contact_sheet_v5.jpg"

with open(csv_path, newline="", encoding="utf-8-sig") as f:
    rows = list(csv.DictReader(f))

thumb_w, thumb_h = 300, 260
label_h = 48
columns = 2
rows_count = (len(rows) + columns - 1) // columns

sheet = Image.new(
    "RGB",
    (columns * thumb_w, rows_count * (thumb_h + label_h)),
    "white"
)
draw = ImageDraw.Draw(sheet)

for i, item in enumerate(rows):
    image_path = Path(item["image_path"])

    with Image.open(image_path) as img:
        img = img.convert("RGB")
        img.thumbnail((thumb_w - 12, thumb_h - 12))

    x = (i % columns) * thumb_w
    y = (i // columns) * (thumb_h + label_h)

    sheet.paste(img, (x + (thumb_w - img.width) // 2, y + 6))
    draw.text(
        (x + 8, y + thumb_h),
        f'{i+1}. Confidence: {float(item["confidence"]):.2%}',
        fill="black"
    )

sheet.save(output, quality=95)
print("Contact sheet saved:", output)
