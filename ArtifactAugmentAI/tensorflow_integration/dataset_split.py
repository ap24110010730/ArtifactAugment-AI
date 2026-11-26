"""Partition all variations by original artifact identity before copying files."""
from __future__ import annotations
from collections import defaultdict
from pathlib import Path
import csv
import json
import math
import random
import re
import shutil
import uuid


def _safe_clear(path: Path, root: Path) -> None:
    resolved_root = root.resolve()
    resolved_path = path.resolve()
    if resolved_path == resolved_root or resolved_root not in resolved_path.parents:
        raise ValueError("Refusing to clear a directory outside the dataset root.")
    if resolved_path.exists():
        shutil.rmtree(resolved_path)


def create_grouped_split(records: list[dict], dataset_root: Path, ratios=(0.70, 0.15, 0.15), seed=42) -> dict:
    if not records:
        raise ValueError("There are no stored images to split.")
    ratios = tuple(float(value) for value in ratios)
    if len(ratios) != 3 or any(not math.isfinite(value) or value < 0 for value in ratios) or abs(sum(ratios) - 1.0) > 1e-6:
        raise ValueError("Split ratios must be non-negative and sum to 1.")
    seed = int(seed)
    if not 0 <= seed <= 4_294_967_295:
        raise ValueError("Random seed must be between 0 and 4,294,967,295.")
    root = Path(dataset_root).resolve()
    groups: dict[str, list[dict]] = defaultdict(list)
    for record in records:
        if not record.get("id") or not record.get("filename") or not record.get("path"):
            raise ValueError("Every image record must include an id, filename, and path.")
        identity = record.get("original_id") or record["id"]
        if not identity:
            raise ValueError("Every image must be linked to an original artifact identity.")
        source = Path(record["path"]).resolve()
        if root not in source.parents or not source.is_file():
            raise ValueError("An image path points outside the dataset root or does not exist.")
        groups[identity].append(record)
    for identity, items in groups.items():
        categories = {item.get("category") or "Uncategorized" for item in items}
        if len(categories) != 1:
            raise ValueError(f"Artifact identity {identity} has conflicting categories.")
    by_category: dict[str, list[str]] = defaultdict(list)
    for identity, items in groups.items():
        by_category[items[0].get("category") or "Uncategorized"].append(identity)
    rng = random.Random(seed)
    assignment: dict[str, str] = {}
    for category, identities in sorted(by_category.items()):
        rng.shuffle(identities)
        count = len(identities)
        if count == 1:
            train_count, val_count = 1, 0
        elif count == 2:
            train_count = 1
            val_count = 1 if ratios[1] >= ratios[2] and ratios[1] > 0 else 0
        else:
            train_count = max(1, round(count * ratios[0]))
            val_count = max(1, round(count * ratios[1]))
            if train_count + val_count >= count:
                val_count = max(1, count - train_count - 1)
            if train_count + val_count >= count:
                train_count = count - val_count - 1
        for index, identity in enumerate(identities):
            assignment[identity] = "train" if index < train_count else ("validation" if index < train_count + val_count else "test")
    result: dict[str, list[dict]] = {name: [] for name in ("train", "validation", "test")}
    materialized_root = root / "prepared"
    materialized_root.mkdir(parents=True, exist_ok=True)
    run_id = uuid.uuid4().hex[:10]
    output_root = materialized_root / run_id
    for split in result:
        (output_root / split).mkdir(parents=True, exist_ok=True)
    for identity, items in groups.items():
        split = assignment[identity]
        for item in items:
            source = Path(item["path"]).resolve()
            category = re.sub(r"[^A-Za-z0-9 _-]", "", item.get("category") or "Uncategorized").strip(" ._-") or "Uncategorized"
            destination_dir = output_root / split / category
            destination_dir.mkdir(parents=True, exist_ok=True)
            # Use a compact stored ID in the prepared copy. The manifest below
            # retains the uploaded/generated filename, while this avoids Windows
            # MAX_PATH failures for long project and temporary-directory roots.
            filename = f"{str(item['id'])[:12]}{source.suffix.lower()}"
            destination = destination_dir / filename
            if destination.exists():
                destination = destination_dir / f"{str(item['id'])[:20]}{source.suffix.lower()}"
            shutil.copy2(source, destination)
            result[split].append({"id": item["id"], "filename": item["filename"], "category": category,
                                  "original_id": identity, "path": str(destination)})
    for split, items in result.items():
        manifest = output_root / f"{split}.csv"
        with manifest.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=["id", "filename", "category", "original_id", "path"])
            writer.writeheader()
            writer.writerows(items)
    manifest_json = {"run_id": run_id, "seed": seed, "ratios": ratios,
                     "counts": {split: len(items) for split, items in result.items()},
                     "identity_counts": {split: len({item["original_id"] for item in items}) for split, items in result.items()},
                     "warnings": (["Fewer than three source artifact identities are available; one or more partitions will be empty."]
                                  if len(groups) < 3 else []),
                     "splits": result}
    (output_root / "manifest.json").write_text(json.dumps(manifest_json, indent=2), encoding="utf-8")
    return {"run_id": run_id, "output_root": str(output_root), "splits": result,
            "counts": manifest_json["counts"], "identity_counts": manifest_json["identity_counts"],
            "category_counts": {split: _category_counts(items) for split, items in result.items()},
            "warnings": manifest_json["warnings"]}


def _category_counts(items: list[dict]) -> dict[str, int]:
    result: dict[str, int] = defaultdict(int)
    for item in items:
        result[item["category"]] += 1
    return dict(result)
