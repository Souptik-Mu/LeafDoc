from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
ERROR_FILE = ROOT / "evaluation" / "misclassified_images.csv"
OUTPUT_DIR = ROOT / "evaluation"

df = pd.read_csv(ERROR_FILE)

print("\n========== ERROR ANALYSIS ==========")
print("Total misclassified images:", len(df))

# Most frequent confusion pairs
print("\n========== TOP CONFUSION PAIRS ==========")
pairs = (
    df.groupby(["actual", "predicted"])
    .size()
    .reset_index(name="count")
    .sort_values("count", ascending=False)
)

print(pairs.head(20).to_string(index=False))
pairs.to_csv(OUTPUT_DIR / "confusion_pairs.csv", index=False)

# Errors by actual class
print("\n========== ERRORS BY ACTUAL CLASS ==========")
actual_errors = (
    df.groupby("actual")
    .size()
    .reset_index(name="error_count")
    .sort_values("error_count", ascending=False)
)

print(actual_errors.to_string(index=False))
actual_errors.to_csv(OUTPUT_DIR / "errors_by_actual_class.csv", index=False)

# Errors by predicted class
print("\n========== FALSE PREDICTIONS BY CLASS ==========")
predicted_errors = (
    df.groupby("predicted")
    .size()
    .reset_index(name="false_prediction_count")
    .sort_values("false_prediction_count", ascending=False)
)

print(predicted_errors.to_string(index=False))
predicted_errors.to_csv(
    OUTPUT_DIR / "false_predictions_by_class.csv",
    index=False
)

# Confidence analysis
df["confidence"] = pd.to_numeric(df["confidence"], errors="coerce")

print("\n========== INCORRECT PREDICTION CONFIDENCE ==========")
print(df["confidence"].describe().to_string())

df["confidence_band"] = pd.cut(
    df["confidence"],
    bins=[0, 0.50, 0.70, 0.85, 1.01],
    labels=["Below 50%", "50-70%", "70-85%", "Above 85%"],
    include_lowest=True
)

confidence_summary = (
    df.groupby("confidence_band", observed=False)
    .size()
    .reset_index(name="error_count")
)

print(confidence_summary.to_string(index=False))
confidence_summary.to_csv(
    OUTPUT_DIR / "error_confidence_summary.csv",
    index=False
)

# Species-level errors
df["actual_species"] = df["actual"].str.split("___").str[0]

species_errors = (
    df.groupby("actual_species")
    .size()
    .reset_index(name="error_count")
    .sort_values("error_count", ascending=False)
)

print("\n========== ERRORS BY SPECIES ==========")
print(species_errors.to_string(index=False))
species_errors.to_csv(
    OUTPUT_DIR / "errors_by_species.csv",
    index=False
)

print("\nAnalysis files saved in:", OUTPUT_DIR)
print("Error analysis complete.")
