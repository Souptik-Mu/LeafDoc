from pathlib import Path
import pandas as pd
from PIL import Image, ImageDraw

root = Path(__file__).resolve().parents[1]
data_root = root.parent / "dataset"
df = pd.read_csv(root / "evaluation" / "rose_confusion_source_audit.csv")

out = root / "evaluation" / "rose_full_review"
out.mkdir(exist_ok=True)

for page, start in enumerate(range(0, len(df), 9), 1):
    batch = df.iloc[start:start+9]
    sheet = Image.new("RGB", (900, 840), "white")
    draw = ImageDraw.Draw(sheet)

    for i, (_, row) in enumerate(batch.iterrows()):
        x, y = (i % 3) * 300, (i // 3) * 280
        path = data_root / row["file"]

        try:
            with Image.open(path) as im:
                im = im.convert("RGB")
                im.thumbnail((270, 195))
                sheet.paste(im, (x + (270-im.width)//2, y+5))

            draw.text((x+5,y+205), "Actual: "+row["actual"].split("___")[-1][:30], fill="black")
            draw.text((x+5,y+225), "Predicted: "+row["predicted"].split("___")[-1][:30], fill="black")
            draw.text((x+5,y+245), "Confidence: "+str(round(float(row["confidence"]),4)), fill="black")
        except Exception as e:
            draw.text((x+5,y+20), str(e)[:40], fill="red")

    file = out / f"rose_review_page_{page}.jpg"
    sheet.save(file, quality=90)
    print("Saved:", file)

print("All 45 images processed.")
