from pathlib import Path
from collections import defaultdict
import pandas as pd
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
DATA_ROOT = ROOT.parent / "dataset"
ERROR_FILE = ROOT / "evaluation" / "misclassified_images.csv"
OUTPUT_DIR = ROOT / "evaluation" / "error_contact_sheets"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

df = pd.read_csv(ERROR_FILE)
df = df[df["actual"].str.split("___").str[0].isin(["Hibiscus", "Rose"])]

pairs = (
    df.groupby(["actual", "predicted"])
    .size()
    .reset_index(name="count")
    .sort_values("count", ascending=False)
    .head(10)
)

WIDTH = 900
CELL_W = 300
CELL_H = 280
IMAGES_PER_SHEET = 9

for _, pair in pairs.iterrows():
    actual = pair["actual"]
    predicted = pair["predicted"]

    selected = df[
        (df["actual"] == actual) &
        (df["predicted"] == predicted)
    ]

    safe_name = f"{actual.split('___')[0]}_{actual.split('___')[1]}_TO_{predicted.split('___')[1]}"
    safe_name = "".join(c if c.isalnum() or c in "_-" else "_" for c in safe_name)

    for page, start in enumerate(range(0, len(selected), IMAGES_PER_SHEET), 1):
        batch = selected.iloc[start:start + IMAGES_PER_SHEET]
        rows = (len(batch) + 2) // 3

        sheet = Image.new(
            "RGB",
            (WIDTH, rows * CELL_H),
            "white"
        )
        draw = ImageDraw.Draw(sheet)

        for i, (_, item) in enumerate(batch.iterrows()):
            x = (i % 3) * CELL_W
            y = (i // 3) * CELL_H

            path = DATA_ROOT / item["file"]

            try:
                image = Image.open(path).convert("RGB")
                image.thumbnail((CELL_W - 20, 195))

                px = x + (CELL_W - image.width) // 2
                sheet.paste(image, (px, y + 5))

                confidence = float(item["confidence"])

                draw.text(
                    (x + 8, y + 205),
                    f"Actual: {actual.split('___')[-1][:32]}",
                    fill="black"
                )
                draw.text(
                    (x + 8, y + 225),
                    f"Predicted: {predicted.split('___')[-1][:30]}",
                    fill="black"
                )
                draw.text(
                    (x + 8, y + 245),
                    f"Confidence: {confidence:.4f}",
                    fill="black"
                )

            except Exception as exc:
                draw.text(
                    (x + 8, y + 20),
                    f"Could not load: {exc}",
                    fill="red"
                )

        output = OUTPUT_DIR / f"{safe_name}_page_{page}.jpg"
        sheet.save(output, quality=90)
        print("Saved:", output)

print("\nTop confusion pairs:")
print(pairs.to_string(index=False))
print("\nContact sheets created:", OUTPUT_DIR)
