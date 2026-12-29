
import csv
from pathlib import Path
from itertools import combinations

import numpy as np
from PIL import Image, UnidentifiedImageError

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT.parent / "dataset"
MANIFEST = ROOT / "reports" / "clean_dataset_manifest.csv"
REPORT = ROOT / "reports" / "near_duplicate_candidates.csv"

HASH_SIZE = 8
HIGHFREQ_FACTOR = 4
HAMMING_THRESHOLD = 6

def create_dct_matrix(size):
    matrix = np.zeros((size, size), dtype=np.float64)

    for k in range(size):
        for n in range(size):
            scale = np.sqrt(1 / size) if k == 0 else np.sqrt(2 / size)
            matrix[k, n] = (
                scale * np.cos(np.pi * (2 * n + 1) * k / (2 * size))
            )

    return matrix

DCT_SIZE = HASH_SIZE * HIGHFREQ_FACTOR
DCT_MATRIX = create_dct_matrix(DCT_SIZE)

def perceptual_hash(path):
    with Image.open(path) as image:
        image = image.convert("L").resize(
            (DCT_SIZE, DCT_SIZE),
            Image.Resampling.LANCZOS
        )

        pixels = np.asarray(image, dtype=np.float64)

    dct = DCT_MATRIX @ pixels @ DCT_MATRIX.T
    low_frequency = dct[:HASH_SIZE, :HASH_SIZE]

    values = low_frequency.flatten()
    median = np.median(values[1:])

    bits = values > median

    result = 0
    for bit in bits:
        result = (result << 1) | int(bit)

    return result

def hamming_distance(hash1, hash2):
    return (hash1 ^ hash2).bit_count()

import csv

with MANIFEST.open("r", encoding="utf-8-sig", newline="") as file:
    reader = csv.DictReader(file)
    records = list(reader)

print("Images to process:", len(records))
print("Calculating perceptual hashes...")

hashed_records = []
failed = []

for index, record in enumerate(records, start=1):
    path = SOURCE / record["file"]

    try:
        image_hash = perceptual_hash(path)

        hashed_records.append({
            "file": record["file"],
            "species": record["species"],
            "class_label": record["class_label"],
            "hash": image_hash
        })

    except (OSError, ValueError, UnidentifiedImageError) as error:
        failed.append({
            "file": record["file"],
            "error": str(error)
        })

    if index % 500 == 0:
        print(f"Processed {index}/{len(records)}")

print("\nComparing image hashes...")

candidates = []
total = len(hashed_records)

for i in range(total):
    first = hashed_records[i]

    for j in range(i + 1, total):
        second = hashed_records[j]

        distance = hamming_distance(first["hash"], second["hash"])

        if distance <= HAMMING_THRESHOLD:
            candidates.append({
                "file_1": first["file"],
                "species_1": first["species"],
                "class_1": first["class_label"],
                "file_2": second["file"],
                "species_2": second["species"],
                "class_2": second["class_label"],
                "hamming_distance": distance
            })

    if (i + 1) % 500 == 0:
        print(f"Compared first {i + 1}/{total} images")

with REPORT.open("w", newline="", encoding="utf-8-sig") as file:
    fields = [
        "file_1", "species_1", "class_1",
        "file_2", "species_2", "class_2",
        "hamming_distance"
    ]

    writer = csv.DictWriter(file, fieldnames=fields)
    writer.writeheader()
    writer.writerows(
        sorted(candidates, key=lambda item: item["hamming_distance"])
    )

if failed:
    with (ROOT / "reports" / "near_duplicate_read_errors.csv").open(
        "w", newline="", encoding="utf-8-sig"
    ) as file:
        writer = csv.DictWriter(file, fieldnames=["file", "error"])
        writer.writeheader()
        writer.writerows(failed)

print("\n========== NEAR-DUPLICATE AUDIT ==========")
print("Images successfully hashed:", len(hashed_records))
print("Read failures:", len(failed))
print("Candidate pairs:", len(candidates))
print("Hamming threshold:", HAMMING_THRESHOLD)
print("Report:", REPORT)
print("\nNo images were deleted or modified.")
