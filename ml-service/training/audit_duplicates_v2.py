
import json
import csv
import hashlib
from pathlib import Path
from collections import defaultdict

import numpy as np
from PIL import Image
from scipy.fft import dctn


# ---------------- CONFIGURATION ----------------

BASE_DIR = Path(__file__).resolve().parent.parent
MODEL_DIR = BASE_DIR / "models"

SPLIT_FILE = MODEL_DIR / "split_indices_v2.json"
REPORT_FILE = MODEL_DIR / "duplicate_audit_v2.json"
CSV_FILE = MODEL_DIR / "duplicate_pairs_v2.csv"

PHASH_DISTANCE_THRESHOLD = 6


# ---------------- PERCEPTUAL HASH ----------------

def calculate_phash(image_path):
    with Image.open(image_path) as image:
        image = image.convert("L").resize((32, 32))
        pixels = np.asarray(image, dtype=np.float32)

    transformed = dctn(pixels, type=2, norm="ortho")
    low_frequency = transformed[:8, :8].flatten()

    values = low_frequency[1:]
    median = np.median(values)

    bits = values > median

    result = 0
    for bit in bits:
        result = (result << 1) | int(bit)

    return result


def hamming_distance(hash1, hash2):
    return (hash1 ^ hash2).bit_count()


# ---------------- BK TREE ----------------

class BKTree:

    def __init__(self):
        self.root = None

    def add(self, value, index):
        if self.root is None:
            self.root = [value, [index], {}]
            return

        node = self.root

        while True:
            distance = hamming_distance(value, node[0])

            if distance == 0:
                node[1].append(index)
                return

            if distance not in node[2]:
                node[2][distance] = [value, [index], {}]
                return

            node = node[2][distance]

    def search(self, value, maximum_distance):
        results = []

        if self.root is None:
            return results

        stack = [self.root]

        while stack:
            node = stack.pop()

            distance = hamming_distance(value, node[0])

            if distance <= maximum_distance:
                results.append((distance, node[1]))

            lower = distance - maximum_distance
            upper = distance + maximum_distance

            for edge, child in node[2].items():
                if lower <= edge <= upper:
                    stack.append(child)

        return results


# ---------------- MAIN AUDIT ----------------

def main():

    print("Loading saved V2 split...")

    with open(SPLIT_FILE, "r", encoding="utf-8") as file:
        data = json.load(file)

    paths = data["image_paths"]

    split_indices = {
        "train": set(data["train_indices"]),
        "validation": set(data["validation_indices"]),
        "test": set(data["test_indices"])
    }

    split_by_index = {}

    for split_name, indices in split_indices.items():
        for index in indices:
            if index in split_by_index:
                raise ValueError(f"Index appears in multiple splits: {index}")
            split_by_index[index] = split_name

    if len(split_by_index) != len(paths):
        raise ValueError("Split indices do not cover the dataset exactly.")

    print(f"Total images: {len(paths)}")
    print("Calculating exact and perceptual hashes...")

    exact_hashes = defaultdict(list)
    tree = BKTree()

    pairs = {}
    unreadable = []

    for index, image_path in enumerate(paths):

        if index % 2000 == 0:
            print(f"Processed {index}/{len(paths)} images")

        path = Path(image_path)
        split_name = split_by_index[index]

        try:
            if not path.is_file():
                raise FileNotFoundError(image_path)

            # Exact file hash
            sha = hashlib.sha256(path.read_bytes()).hexdigest()

            # Perceptual image hash
            phash = calculate_phash(path)

        except Exception as error:
            unreadable.append({
                "index": index,
                "path": str(path),
                "error": str(error)
            })
            continue

        # Check exact duplicates across different splits
        for previous_index in exact_hashes[sha]:

            previous_split = split_by_index[previous_index]

            if previous_split != split_name:
                key = (min(index, previous_index),
                       max(index, previous_index))

                pairs[key] = {
                    "index_1": key[0],
                    "index_2": key[1],
                    "split_1": split_by_index[key[0]],
                    "split_2": split_by_index[key[1]],
                    "type": "exact",
                    "phash_distance": 0
                }

        exact_hashes[sha].append(index)

        # Search perceptually similar images in previous entries
        matches = tree.search(
            phash,
            PHASH_DISTANCE_THRESHOLD
        )

        for distance, previous_indices in matches:

            for previous_index in previous_indices:

                previous_split = split_by_index[previous_index]

                if previous_split == split_name:
                    continue

                key = (min(index, previous_index),
                       max(index, previous_index))

                existing = pairs.get(key)

                if existing is None:
                    pairs[key] = {
                        "index_1": key[0],
                        "index_2": key[1],
                        "split_1": split_by_index[key[0]],
                        "split_2": split_by_index[key[1]],
                        "type": "near",
                        "phash_distance": distance
                    }

        tree.add(phash, index)

    # ---------------- SAVE CSV ----------------

    fields = [
        "index_1",
        "index_2",
        "split_1",
        "split_2",
        "type",
        "phash_distance",
        "path_1",
        "path_2"
    ]

    with open(CSV_FILE, "w", newline="", encoding="utf-8-sig") as file:

        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()

        for pair in pairs.values():

            row = pair.copy()
            row["path_1"] = paths[row["index_1"]]
            row["path_2"] = paths[row["index_2"]]

            writer.writerow(row)

    # ---------------- SUMMARY ----------------

    exact_count = sum(
        1 for pair in pairs.values()
        if pair["type"] == "exact"
    )

    near_count = sum(
        1 for pair in pairs.values()
        if pair["type"] == "near"
    )

    split_combinations = defaultdict(int)

    for pair in pairs.values():
        combination = (
            f'{pair["split_1"]} vs {pair["split_2"]}'
        )
        split_combinations[combination] += 1

    report = {
        "dataset_size": len(paths),
        "processed_images": len(paths) - len(unreadable),
        "unreadable_images": len(unreadable),
        "phash_distance_threshold": PHASH_DISTANCE_THRESHOLD,
        "cross_split_exact_pairs": exact_count,
        "cross_split_near_pairs": near_count,
        "cross_split_pairs_total": len(pairs),
        "split_combinations": dict(split_combinations),
        "unreadable_files": unreadable,
        "interpretation": (
            "Near-duplicate matches are candidates for manual review. "
            "They do not automatically prove data leakage."
        )
    }

    with open(REPORT_FILE, "w", encoding="utf-8") as file:
        json.dump(report, file, indent=4)

    print("\nDUPLICATE AUDIT COMPLETED")
    print("-------------------------")
    print("Processed images:", report["processed_images"])
    print("Unreadable images:", report["unreadable_images"])
    print("Exact cross-split pairs:", exact_count)
    print("Near-duplicate cross-split pairs:", near_count)

    print("\nSplit combinations:")
    for name, count in split_combinations.items():
        print(f"{name}: {count}")

    print("\nReports saved:")
    print(REPORT_FILE)
    print(CSV_FILE)


if __name__ == "__main__":
    main()
