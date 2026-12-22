import sys
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "app"))

from app.ml.model_v5 import PlantDiseaseModelV5

path = Path(r"C:\minor_project\LeafDoc\dataset\plantvillage dataset\segmented\Tomato___Septoria_leaf_spot\22e12bfe-129c-4afe-bfd3-6cb467b1dd7f___Matt.S_CG 0794_final_masked.jpg")

model = PlantDiseaseModelV5()

with Image.open(path) as img:
    predictions = model.predict(img.convert("RGB"))

for i, p in enumerate(predictions[:3], 1):
    print(f"Top {i}: {p.class_label} ({p.score:.2%})")
