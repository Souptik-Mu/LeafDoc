from pathlib import Path
import pandas as pd

root = Path(__file__).resolve().parents[1]
data_root = root.parent / "dataset"

df = pd.read_csv(root / "evaluation" / "rose_confusion_source_audit.csv")

for _, row in df.iterrows():
    filename = Path(row["file"]).name
    original_name = filename.removeprefix("no_bg_")

    matches = list(data_root.rglob(original_name))

    print("\nSegmented:", filename)
    print("Original matches:", len(matches))

    for match in matches[:3]:
        print(" ", match)
