import csv
from pathlib import Path
from PIL import Image, ImageTk
import tkinter as tk
from tkinter import messagebox

ROOT = Path(__file__).resolve().parents[1]
DATASET_ROOT = ROOT.parent / "dataset"

INPUT_CSV = ROOT / "reports" / "zero_distance_same_class.csv"
OUTPUT_CSV = ROOT / "reports" / "same_class_review_decisions.csv"

with INPUT_CSV.open("r", encoding="utf-8-sig", newline="") as f:
    pairs = list(csv.DictReader(f))

decisions = {}

if OUTPUT_CSV.exists():
    with OUTPUT_CSV.open("r", encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            decisions[int(row["pair_number"])] = row["decision"]


def save_decisions():
    with OUTPUT_CSV.open("w", encoding="utf-8", newline="") as f:
        fields = [
            "pair_number", "file_1", "class_1",
            "file_2", "class_2", "decision"
        ]
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()

        for i, pair in enumerate(pairs, start=1):
            writer.writerow({
                "pair_number": i,
                "file_1": pair["file_1"],
                "class_1": pair["class_1"],
                "file_2": pair["file_2"],
                "class_2": pair["class_2"],
                "decision": decisions.get(i, "Pending")
            })


class Reviewer:
    def __init__(self, root):
        self.root = root
        self.index = 0
        self.photos = []

        root.title("Indian Leaf Classifier - Pair Review")
        root.geometry("1050x700")

        self.heading = tk.Label(root, font=("Arial", 16, "bold"))
        self.heading.pack(pady=10)

        self.info = tk.Label(root, font=("Arial", 11))
        self.info.pack(pady=5)

        self.images_frame = tk.Frame(root)
        self.images_frame.pack(pady=10)

        self.left = tk.Label(self.images_frame)
        self.left.grid(row=0, column=0, padx=15)

        self.right = tk.Label(self.images_frame)
        self.right.grid(row=0, column=1, padx=15)

        self.labels = tk.Label(root, font=("Arial", 12))
        self.labels.pack(pady=10)

        self.status = tk.Label(root, font=("Arial", 11))
        self.status.pack(pady=5)

        buttons = tk.Frame(root)
        buttons.pack(pady=15)

        tk.Button(
            buttons, text="Same / Duplicate",
            width=18, command=lambda: self.record("Duplicate")
        ).grid(row=0, column=0, padx=5)

        tk.Button(
            buttons, text="Different Images",
            width=18, command=lambda: self.record("Different")
        ).grid(row=0, column=1, padx=5)

        tk.Button(
            buttons, text="Possible Label Issue",
            width=20, command=lambda: self.record("Label_Issue")
        ).grid(row=0, column=2, padx=5)

        tk.Button(
            buttons, text="Unsure / Skip",
            width=18, command=lambda: self.record("Unsure")
        ).grid(row=0, column=3, padx=5)

        nav = tk.Frame(root)
        nav.pack(pady=5)

        tk.Button(
            nav, text="Previous",
            width=15, command=self.previous
        ).grid(row=0, column=0, padx=10)

        tk.Button(
            nav, text="Next",
            width=15, command=self.next
        ).grid(row=0, column=1, padx=10)

        self.show_pair()

    def load_photo(self, path):
        with Image.open(path) as img:
            img = img.convert("RGB")
            img.thumbnail((460, 430))
            return ImageTk.PhotoImage(img.copy())

    def show_pair(self):
        if not pairs:
            messagebox.showinfo("Review", "No pairs found.")
            self.root.destroy()
            return

        pair = pairs[self.index]

        self.heading.config(
            text=f"PAIR {self.index + 1} / {len(pairs)}"
        )

        self.info.config(
            text=f"Hamming distance: {pair['hamming_distance']}"
        )

        path1 = DATASET_ROOT / pair["file_1"]
        path2 = DATASET_ROOT / pair["file_2"]

        try:
            self.photos = [
                self.load_photo(path1),
                self.load_photo(path2)
            ]
            self.left.config(image=self.photos[0], text="")
            self.right.config(image=self.photos[1], text="")
        except Exception as exc:
            self.left.config(image="", text=f"Image error:\n{exc}")
            self.right.config(image="")

        self.labels.config(
            text=(
                f"LEFT: {pair['class_1']} | {path1.name}\n"
                f"RIGHT: {pair['class_2']} | {path2.name}"
            )
        )

        current = decisions.get(self.index + 1, "Pending")
        self.status.config(text=f"Current decision: {current}")

    def record(self, decision):
        decisions[self.index + 1] = decision
        save_decisions()

        if self.index < len(pairs) - 1:
            self.index += 1
            self.show_pair()
        else:
            self.status.config(
                text="All pairs reviewed. Decisions saved."
            )

    def next(self):
        if self.index < len(pairs) - 1:
            self.index += 1
            self.show_pair()

    def previous(self):
        if self.index > 0:
            self.index -= 1
            self.show_pair()


if __name__ == "__main__":
    root = tk.Tk()
    Reviewer(root)
    root.mainloop()