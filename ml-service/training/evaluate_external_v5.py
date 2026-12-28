
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "app"))

from PIL import Image
from app.ml.model_v5 import PlantDiseaseModelV5
from imageProcessor import ImageProcessor


# Filename prefixes mapped to the corresponding PlantVillage class labels.
LABELS = {
    "tomato_bacterial_spot": "Tomato___Bacterial_spot",
    "tomato_early_blight": "Tomato___Early_blight",
    "tomato_late_blight": "Tomato___Late_blight",
    "tomato_leaf_mold": "Tomato___Leaf_Mold",
    "tomato_septoria": "Tomato___Septoria_leaf_spot",
    "tomato_spider_mites": "Tomato___Spider_mites Two-spotted_spider_mite",
}

EXTERNAL_DIR = ROOT / "external_validation"
CSV_PATH = EXTERNAL_DIR / "external_v5_results.csv"
JSON_PATH = EXTERNAL_DIR / "external_v5_report.json"

model = PlantDiseaseModelV5()
processor = ImageProcessor()

results = []

for group in ["clear", "difficult"]:
    folder = EXTERNAL_DIR / group

    for path in sorted(folder.iterdir()):
        if not path.is_file():
            continue

        print(f"\nEvaluating: {group}/{path.name}")

        stem = path.stem.lower()
        expected_label = next(
            (
                label for prefix, label in LABELS.items()
                if stem.startswith(prefix)
            ),
            None,
        )

        if expected_label not in model.class_names:
            expected_label = None

        # Technical image validation.
        technical_status = "PASS"
        validation_error = ""

        try:
            image_bytes = path.read_bytes()
            processor.decode(image_bytes)
        except Exception as exc:
            technical_status = "REJECT"
            validation_error = str(exc)

        # Model inference is attempted separately.
        prediction_status = "SUCCESS"
        prediction_error = ""
        top_predictions = []

        width = None
        height = None

        try:
            with Image.open(path) as source:
                width, height = source.size
                image = source.convert("RGB")

            predictions = model.predict(image)

            top_predictions = [
                {
                    "class_label": item.class_label,
                    "confidence": item.score,
                }
                for item in predictions
            ]

        except Exception as exc:
            prediction_status = "FAILED"
            prediction_error = str(exc)

        predicted_label = (
            top_predictions[0]["class_label"]
            if top_predictions else ""
        )

        confidence = (
            top_predictions[0]["confidence"]
            if top_predictions else None
        )

        correct = (
            predicted_label == expected_label
            if expected_label and predicted_label
            else None
        )

        record = {
            "group": group,
            "filename": path.name,
            "width": width,
            "height": height,
            "file_size_bytes": path.stat().st_size,
            "expected_label": expected_label or "",
            "technical_validation": technical_status,
            "validation_error": validation_error,
            "prediction_status": prediction_status,
            "predicted_label": predicted_label,
            "confidence": confidence,
            "top1_correct": correct,
            "top3_predictions": json.dumps(top_predictions),
            "prediction_error": prediction_error,
        }

        results.append(record)

        print("  Technical validation:", technical_status)
        print("  Expected:", expected_label)
        print("  Predicted:", predicted_label)
        print("  Confidence:", confidence)
        print("  Correct:", correct)


# Save detailed CSV.
fieldnames = list(results[0].keys()) if results else []

with CSV_PATH.open("w", newline="", encoding="utf-8-sig") as file:
    writer = csv.DictWriter(file, fieldnames=fieldnames)
    writer.writeheader()
    writer.writerows(results)


# Calculate separate clear/difficult summaries.
summary = {}

for group in ["clear", "difficult"]:
    group_results = [
        row for row in results if row["group"] == group
    ]

    successful = [
        row for row in group_results
        if row["prediction_status"] == "SUCCESS"
        and row["top1_correct"] is not None
    ]

    # Include only images that passed technical validation
    # and also had a successful prediction with an assigned label.
    technically_accepted = [
        row for row in successful
        if row["technical_validation"] == "PASS"
    ]

    correct_count = sum(
        row["top1_correct"] is True for row in successful
    )

    accepted_correct_count = sum(
        row["top1_correct"] is True
        for row in technically_accepted
    )

    summary[group] = {
        "total_images": len(group_results),

        "technical_validation_passed": sum(
            row["technical_validation"] == "PASS"
            for row in group_results
        ),

        "prediction_successful": sum(
            row["prediction_status"] == "SUCCESS"
            for row in group_results
        ),

        "evaluated_against_assigned_label": len(successful),

        "top1_correct": correct_count,

        "top1_accuracy_percent": (
            round(100 * correct_count / len(successful), 2)
            if successful else None
        ),

        "technically_accepted_evaluated": len(technically_accepted),

        "technically_accepted_correct": accepted_correct_count,

        "technically_accepted_accuracy_percent": (
            round(
                100 * accepted_correct_count / len(technically_accepted),
                2
            )
            if technically_accepted else None
        ),
    }


report = {
    "model_name": model.MODEL_NAME,
    "model_version": model.MODEL_VERSION,
    "input_size": model.INPUT_SIZE,
    "top_k": model.TOP_K,
    "total_images": len(results),
    "groups": summary,
    "label_note": (
        "Expected labels are assigned from image filenames and source "
        "descriptions. They are not independently laboratory-confirmed "
        "diagnoses. Accuracy is therefore provisional."
    ),
    "validation_note": (
        "Technical validation uses the existing ImageProcessor.decode. "
        "Model inference is attempted separately, even if technical "
        "validation rejects an image. Technically accepted accuracy "
        "includes only images that pass technical validation and have "
        "a successful prediction with an assigned expected label."
    ),
    "results": results,
}

with JSON_PATH.open("w", encoding="utf-8") as file:
    json.dump(report, file, indent=4)

print("\n========== EXTERNAL V5 EVALUATION ==========")
print(json.dumps(summary, indent=4))
print("\nCSV saved:", CSV_PATH)
print("JSON saved:", JSON_PATH)
print("\nEXTERNAL EVALUATION COMPLETED")
