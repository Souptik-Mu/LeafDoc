import pandas as pd
from pathlib import Path

root = Path(__file__).resolve().parents[1]
source = root / "evaluation" / "rose_confusion_source_audit.csv"
output = root / "evaluation" / "rose_manual_review.csv"

df = pd.read_csv(source)

review = df[["file", "actual", "predicted", "confidence"]].copy()
review["review_decision"] = "Pending"
review["review_notes"] = ""

review.to_csv(output, index=False)

print("Created:", output)
print("Images ready for review:", len(review))
print("\nReview decisions:")
print("Likely_Correct")
print("Questionable")
print("Possible_Mislabel")
