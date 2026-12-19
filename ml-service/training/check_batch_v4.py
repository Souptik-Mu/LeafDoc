import json
import sys
from pathlib import Path

from PIL import Image
from torchvision import datasets

sys.path.insert(0, "app")

from ml.model_v4 import PlantDiseaseModelV4

dataset_dir = (
    Path("..")
    / "dataset"
    / "plantvillage dataset"
    / "segmented"
)

dataset = datasets.ImageFolder(str(dataset_dir))

split = json.loads(
    Path("models/split_indices_v4.json").read_text(encoding="utf-8")
)

classes = json.loads(
    Path("models/class_names_v4.json").read_text(encoding="utf-8")
)

selected = [
    i for i, (_, label) in enumerate(dataset.samples)
    if dataset.classes[label] in classes
]

indices = [
    selected[i] for i in split["test_indices"]
]

model = PlantDiseaseModelV4()

print("Testing all 6247 images...")

for number, index in enumerate(indices, start=1):
    image_path, _ = dataset.samples[index]

    try:
        with Image.open(image_path) as image:
            model.predict(image)

    except Exception as error:
        print("\nFAILED IMAGE:", number)
        print("PATH:", image_path)
        print("ERROR:", repr(error))
        break

    if number % 100 == 0:
        print(f"Processed: {number}/510")

else:
    print("\nAll 510 images passed.")