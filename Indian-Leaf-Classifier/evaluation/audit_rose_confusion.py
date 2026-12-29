from pathlib import Path
import pandas as pd
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
DATA_ROOT = ROOT.parent / "dataset"

df = pd.read_csv(ROOT / "evaluation" / "misclassified_images.csv")

pairs = [
    ("Rose___Healthy", "Rose___Botrytis_Blight"),
    ("Rose___Botrytis_Blight", "Rose___Healthy"),
]

selected = pd.concat([
    df[(df.actual == actual) & (df.predicted == predicted)]
    for actual, predicted in pairs
])

records = []

for _, row in selected.iterrows():
    path = DATA_ROOT / row["file"]
    record = row.to_dict()
    record["source_path"] = str(path)
    record["source_exists"] = path.is_file()
    record["source_folder"] = str(Path(row["file"]).parent)

    if path.is_file():
        try:
            with Image.open(path) as img:
                record["width"] = img.width
                record["height"] = img.height
                record["format"] = img.format
        except Exception:
            record["width"] = None
            record["height"] = None
            record["format"] = "Unreadable"

    records.append(record)

output = ROOT / "evaluation" / "rose_confusion_source_audit.csv"
result = pd.DataFrame(records)
result.to_csv(output, index=False)

print("Total images:", len(result))
print("Source files found:", result["source_exists"].sum())
print("\nConfusion groups:")
print(result.groupby(["actual", "predicted"]).size())
print("\nOriginal folders:")
print(result["source_folder"].value_counts().to_string())
print("\nSaved:", output)
