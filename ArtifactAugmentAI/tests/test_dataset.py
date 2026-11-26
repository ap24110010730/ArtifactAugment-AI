from collections import defaultdict
from pathlib import Path

from tensorflow_integration.dataset_split import create_grouped_split


def test_source_identity_groups_never_cross_partitions(tmp_path):
    dataset_root = tmp_path / "collection"
    records = []
    for group_index in range(8):
        identity = f"artifact-{group_index}"
        for variation_index in range(3):
            image_id = f"image-{group_index}-{variation_index}"
            path = dataset_root / "augmented" / f"{image_id}.png"
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b"fixture bytes")
            records.append({"id": image_id, "original_id": None if variation_index == 0 else identity,
                            "filename": path.name, "category": "Vessels", "path": str(path)})
            if variation_index == 0:
                records[-1]["id"] = identity
    result = create_grouped_split(records, dataset_root, ratios=(.6,.2,.2), seed=123)
    group_splits = defaultdict(set)
    for split, items in result["splits"].items():
        for item in items:
            group_splits[item["original_id"]].add(split)
    assert len(group_splits) == 8
    assert all(len(splits) == 1 for splits in group_splits.values())
    assert sum(result["counts"].values()) == len(records)


def test_grouped_split_refuses_paths_outside_dataset(tmp_path):
    dataset_root = tmp_path / "collection"
    outside = tmp_path / "outside.png"
    outside.write_bytes(b"fixture")
    records = [{"id":"source","original_id":None,"filename":"outside.png","category":"Vessels","path":str(outside)}]
    try:
        create_grouped_split(records,dataset_root)
    except ValueError as error:
        assert "outside the dataset root" in str(error)
    else:
        raise AssertionError("Expected an out-of-dataset path to be rejected")
