
import csv
import hashlib
from pathlib import Path
from collections import Counter
from PIL import Image, UnidentifiedImageError

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT.parent / "dataset"
REPORTS = ROOT / "reports"

REPORTS.mkdir(parents=True, exist_ok=True)

VALID_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}

# Actual extracted dataset locations
HIBISCUS = SOURCE / "Hibiscus_Original_Extracted" / "Hibuscus dataset original"

ROSE_MARIGOLD = (
    SOURCE / "RoseMarigold_Extracted" / "Perfect Data Set"
)

MANGO_GUAVA = (
    SOURCE
    / "Multi-Fruit Leaf Image Dataset Guava, Jackfruit, M"
    / "Multi-Fruit Leaf Image Dataset Guava, Jackfruit, Mango, and Olive"
)

# (Species, clean class label, original source folder)
CLASS_SOURCES = [
    # Hibiscus
    ("Hibiscus", "Citruspot", HIBISCUS / "Hibiscus Citruspot"),
    ("Hibiscus", "Early_Mild_Spotting", HIBISCUS / "Hibiscus Early_Mild_Spotting"),
    ("Hibiscus", "Fungal_Infected", HIBISCUS / "Hibiscus Fungal_Infected"),
    ("Hibiscus", "Healthy", HIBISCUS / "Hibiscus Healthy"),
    ("Hibiscus", "Mild_Edge_Damage", HIBISCUS / "Hibiscus Mild_Edge_Damage"),
    ("Hibiscus", "Senescent", HIBISCUS / "HIbiscus Senescent"),
    ("Hibiscus", "Slightly_Diseased", HIBISCUS / "Hibiscus Slightly_Diseased"),
    ("Hibiscus", "Wrinkled_Leaf", HIBISCUS / "Hibiscus Wrinkled_Leaf"),

    # Marigold
    ("Marigold", "Alternaria_Leaf_Blight", ROSE_MARIGOLD / "marigold" / "Alternaria Leaf Blight"),
    ("Marigold", "Healthy", ROSE_MARIGOLD / "marigold" / "Helathy Leaves"),
    ("Marigold", "Pest_Damaged", ROSE_MARIGOLD / "marigold" / "Pest Damaged"),

    # Rose
    ("Rose", "Botrytis_Blight", ROSE_MARIGOLD / "rose" / "botrytis blight"),
    ("Rose", "Healthy", ROSE_MARIGOLD / "rose" / "Healthy"),
    ("Rose", "Pest_Damage", ROSE_MARIGOLD / "rose" / "Pest Damage"),
    ("Rose", "Rose_Mosaic_Virus", ROSE_MARIGOLD / "rose" / "Rose Mosaic Virus"),

    # Mango
    ("Mango", "Anthracnose", MANGO_GUAVA / "Mango_Anthracnose"),
    ("Mango", "Healthy", MANGO_GUAVA / "Mango_Healthy"),
    ("Mango", "Senescent", MANGO_GUAVA / "Mango_Senescent"),

    # Guava
    ("Guava", "Defective", MANGO_GUAVA / "Guava _Defective"),
    ("Guava", "Healthy", MANGO_GUAVA / "Guava _Healthy"),
    ("Guava", "Senescent", MANGO_GUAVA / "Guava _Senescent"),
]

# Check all expected folders before starting
missing = [
    str(folder)
    for _, _, folder in CLASS_SOURCES
    if not folder.is_dir()
]

if missing:
    print("\nERROR: These expected dataset folders were not found:")
    for folder in missing:
        print(" -", folder)
    raise SystemExit("Audit stopped. Check the source folder paths.")

records = []
corrupt = []
duplicates = []

hashes = {}
formats = Counter()
dimensions = Counter()
species_counts = Counter()
class_counts = Counter()
corrupt_class_counts = Counter()

def calculate_sha256(path):
    digest = hashlib.sha256()

    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(chunk)

    return digest.hexdigest()


print("\nStarting five-plant dataset audit...")

for species, class_label, class_folder in CLASS_SOURCES:

    print(f"\nScanning: {species} / {class_label}")

    for image_path in class_folder.rglob("*"):

        if not image_path.is_file():
            continue

        if image_path.suffix.lower() not in VALID_EXTENSIONS:
            continue

        try:
            digest = calculate_sha256(image_path)

            with Image.open(image_path) as image:
                image.verify()

            with Image.open(image_path) as image:
                width, height = image.size
                image_format = image.format or image_path.suffix.lower()

            relative = image_path.relative_to(SOURCE)

            duplicate_of = hashes.get(digest)

            if duplicate_of is None:
                hashes[digest] = str(relative)

            record = {
                "file": str(relative),
                "species": species,
                "class_label": class_label,
                "source_class": class_folder.name,
                "format": image_format,
                "width": width,
                "height": height,
                "pixels": width * height,
                "sha256": digest,
                "duplicate_of": duplicate_of or ""
            }

            records.append(record)

            if duplicate_of:
                duplicates.append({
                    "file": str(relative),
                    "duplicate_of": duplicate_of,
                    "sha256": digest
                })

            formats[image_format] += 1
            dimensions[(width, height)] += 1
            species_counts[species] += 1
            class_counts[(species, class_label)] += 1

        except (UnidentifiedImageError, OSError, ValueError) as error:

            corrupt.append({
                "file": str(image_path.relative_to(SOURCE)),
                "species": species,
                "class_label": class_label,
                "error": str(error)
            })

            corrupt_class_counts[(species, class_label)] += 1


def save_csv(filename, fieldnames, rows):
    path = REPORTS / filename

    with path.open("w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    return path


# Image details report
save_csv(
    "image_audit.csv",
    [
        "file", "species", "class_label", "source_class",
        "format", "width", "height", "pixels",
        "sha256", "duplicate_of"
    ],
    records
)

# Corrupt image report
save_csv(
    "corrupt_images.csv",
    ["file", "species", "class_label", "error"],
    corrupt
)

# Exact duplicate report
save_csv(
    "duplicate_images.csv",
    ["file", "duplicate_of", "sha256"],
    duplicates
)

# Class count report
class_rows = []

for (species, class_label), count in sorted(class_counts.items()):
    class_rows.append({
        "species": species,
        "class_label": class_label,
        "valid_images": count,
        "corrupt_images": corrupt_class_counts[(species, class_label)]
    })

save_csv(
    "class_counts.csv",
    ["species", "class_label", "valid_images", "corrupt_images"],
    class_rows
)

duplicate_count = len(duplicates)

print("\n========== FIVE-PLANT DATASET AUDIT ==========")
print("Valid images:", len(records))
print("Corrupt images:", len(corrupt))
print("Exact duplicate copies:", duplicate_count)
print("Species:", len(species_counts))
print("Classes:", len(class_counts))

print("\nImages by species:")
for name, count in sorted(species_counts.items()):
    print(f"{name}: {count}")

print("\nImages by class:")
for (species, class_label), count in sorted(class_counts.items()):
    print(f"{species} / {class_label}: {count}")

print("\nImage formats:")
for name, count in sorted(formats.items()):
    print(f"{name}: {count}")

print("\nMost common dimensions:")
for (width, height), count in dimensions.most_common(10):
    print(f"{width}x{height}: {count}")

print("\nReports saved in:", REPORTS)
print(" - image_audit.csv")
print(" - corrupt_images.csv")
print(" - duplicate_images.csv")
print(" - class_counts.csv")

print("\n========== AUDIT COMPLETE ==========")
