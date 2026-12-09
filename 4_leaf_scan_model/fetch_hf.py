"""Download PlantVillage (CC0) and iBean beans (MIT) from Hugging Face straight into class folders. Used by the Colab notebook."""
from pathlib import Path

PV_WANTED = ("Tomato___", "Potato___", "Pepper,_bell___", "Corn")
CAP = 1500


def save_by_label(ds, out_dir, wanted, cap=CAP):
    """ds: a Hugging Face dataset with an 'image' column and a ClassLabel 'label'. Saves up to `cap` images per wanted label."""
    col = "label" if "label" in ds.features else "labels"   # PlantVillage says label, beans says labels
    names = ds.features[col].names
    labels = ds[col]                       # reads only the label column (fast, no image decoding)
    taken: dict[int, int] = {}
    for index, label in enumerate(labels):
        name = names[label]
        if not wanted(name) or taken.get(label, 0) >= cap:
            continue
        folder = Path(out_dir) / name
        folder.mkdir(parents=True, exist_ok=True)
        ds[index]["image"].convert("RGB").save(folder / f"{taken.get(label, 0)}.jpg", quality=92)
        taken[label] = taken.get(label, 0) + 1
    return {names[k]: v for k, v in taken.items()}


def fetch_plantvillage(out_dir, cap=CAP):
    from datasets import load_dataset
    ds = load_dataset("DScomp380/plant_village", split="train")
    return save_by_label(ds, out_dir, lambda n: n.startswith(PV_WANTED), cap)


def fetch_beans(out_dir, cap=CAP):
    from datasets import concatenate_datasets, load_dataset
    parts = load_dataset("AI-Lab-Makerere/beans")
    ds = concatenate_datasets([parts[k] for k in parts])
    return save_by_label(ds, out_dir, lambda n: True, cap)
