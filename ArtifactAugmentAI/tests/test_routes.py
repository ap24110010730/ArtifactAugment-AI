import io
from pathlib import Path
import re
import time
import zipfile

import cv2


def _job(client, valid_bytes, include_corrupt=False):
    files = [(io.BytesIO(valid_bytes), "vessel.png", "image/png")]
    if include_corrupt:
        files.append((io.BytesIO(b"not an image"), "broken.png", "image/png"))
    response = client.post("/api/jobs", data={
        "images": files, "category": "Ceramic vessels", "variations": "2", "seed": "17",
        "lighting": "true", "geometry": "true", "brightness": ".15", "contrast": ".18",
        "gamma_min": ".8", "gamma_max": "1.2", "illumination": ".1", "rotation": "8",
        "perspective": ".04", "flip_probability": ".2",
    }, content_type="multipart/form-data")
    assert response.status_code == 202, response.get_json()
    job_id = response.get_json()["job_id"]
    for _ in range(100):
        result = client.get(f"/api/jobs/{job_id}").get_json()
        if result["status"] in ("completed", "completed_with_errors", "failed"):
            return result
        time.sleep(.05)
    raise AssertionError("Job did not finish in time")


def test_all_main_routes_and_health(client):
    for path in ("/", "/studio", "/dataset", "/pipeline", "/tensorflow", "/about"):
        response = client.get(path)
        assert response.status_code == 200, path
        assert b"ArtifactAugment" in response.data
    overview = client.get("/").data.decode("utf-8")
    assert re.findall(r'data-nav="([^"]+)"', overview) == ["home", "studio", "dataset", "pipeline", "tensorflow", "about"]
    assert "3D Explorer" not in overview
    assert client.get("/explorer-3d").status_code == 404
    assert "museum_bust_full_cutout_optimized.png" in overview
    assert client.get("/static/images/museum_bust_full_cutout_optimized.png").status_code == 200
    assert b"verticalFlipToggle" in client.get("/studio").data
    overview = client.get("/").data.decode("utf-8")
    assert re.findall(r'data-nav="([^"]+)"', overview) == ["home", "studio", "dataset", "pipeline", "tensorflow", "about"]
    assert b"verticalFlipToggle" in client.get("/studio").data
    assert client.get("/api/health").get_json()["status"] == "ok"
    assert client.get("/no-such-route").status_code == 404


def test_upload_valid_invalid_and_oversized(client, app, encoded_image):
    image, data = encoded_image
    valid = client.post("/api/upload", data={"images": (io.BytesIO(data), "vase.png"), "category": "Ceramics"}, content_type="multipart/form-data")
    assert valid.status_code == 200, (valid.get_json(), app.config["DATASET_ROOT"], app.config["ORIGINAL_ROOT"].exists())
    assert len(valid.get_json()["stored"]) == 1
    for extension in ("jpg", "jpeg", "webp"):
        ok, encoded = cv2.imencode(f".{extension if extension != 'jpeg' else 'jpg'}", image)
        assert ok
        response = client.post("/api/upload", data={"images": (io.BytesIO(encoded.tobytes()), f"vase.{extension}")}, content_type="multipart/form-data")
        assert response.status_code == 200, (extension, response.get_json())
        stored_id = response.get_json()["stored"][0]["id"]
        if extension == "webp":
            assert client.get(f"/api/images/{stored_id}/file").mimetype == "image/webp"
    bad_extension = client.post("/api/upload", data={"images": (io.BytesIO(data), "vase.gif")}, content_type="multipart/form-data")
    assert bad_extension.status_code == 400
    corrupt = client.post("/api/upload", data={"images": (io.BytesIO(b"broken"), "broken.png")}, content_type="multipart/form-data")
    assert corrupt.status_code == 400
    app.config["MAX_IMAGE_BYTES"] = 16
    oversized = client.post("/api/upload", data={"images": (io.BytesIO(data), "large.png")}, content_type="multipart/form-data")
    assert oversized.status_code == 400


def test_real_batch_generation_preserves_source_and_exports_zip(client, encoded_image):
    _, data = encoded_image
    job = _job(client, data)
    assert job["status"] == "completed", job
    assert job["duration_seconds"] >= 0
    assert job["completed"] == 1
    assert len(job["result"]["generated"]) == 2
    generated_names = [record["filename"] for record in job["result"]["generated"]]
    assert len(set(generated_names)) == 2
    assert all(name.startswith("vessel_") for name in generated_names)
    assert all(job["stages"][name]["status"] in ("completed", "failed") for name in (
        "image_upload", "image_validation", "preprocessing", "lighting_augmentation",
        "geometric_augmentation", "dataset_generation", "quality_validation", "complete"))
    assert all(job["stages"][name]["status"] != "pending" for name in job["stages"])
    assert job["stages"]["complete"]["finished_at"]
    manifest = Path(client.application.config["DATASET_ROOT"]) / "manifest.csv"
    assert manifest.exists()
    assert "source_filename" in manifest.read_text(encoding="utf-8")
    source_id = job["result"]["items"][0]["source_id"]
    source = client.get(f"/api/images/{source_id}/file")
    assert source.status_code == 200 and source.data == data
    dataset = client.get("/api/dataset").get_json()
    assert len(dataset["items"]) == 3
    outputs = [item for item in dataset["items"] if item["kind"] == "augmented"]
    assert all(item["original_id"] == source_id for item in outputs)
    assert all(client.get(item["preview_url"]).status_code == 200 for item in outputs)
    archive_response = client.get("/api/export.zip")
    assert archive_response.status_code == 200
    with zipfile.ZipFile(io.BytesIO(archive_response.data)) as archive:
        assert len([name for name in archive.namelist() if name.endswith(".png")]) == 3
        assert "manifest.csv" in archive.namelist()


def test_batch_isolates_corrupt_file_failure(client, encoded_image):
    _, data = encoded_image
    job = _job(client, data, include_corrupt=True)
    assert job["status"] == "completed_with_errors"
    assert job["total"] == job["completed"] == 2
    assert sum(item["status"] == "failed" for item in job["result"]["items"]) == 1
    assert len(job["result"]["generated"]) == 2


def test_tensorflow_status_and_grouped_prepare(client, encoded_image):
    _, data = encoded_image
    _job(client, data)
    response = client.post("/api/tensorflow/prepare", json={"train": .7, "validation": .15, "test": .15, "seed": 42})
    assert response.status_code == 200, response.get_json()
    result = response.get_json()
    assert result["leakage_free"] is True
    assert result["identity_counts"]["train"] == 1
    assert sum(result["counts"].values()) == 3
    assert result["counts"]["test"] == 0
    assert any("test partition is empty" in warning for warning in result["warnings"])
    assert result["tf_data_initialized"] is True, result
    assert result["batches"]["train"] == 1
    assert result["sample_batches"]["train"]["shape"] == [3, 224, 224, 3]
    assert 0 <= result["sample_batches"]["train"]["value_min"] <= result["sample_batches"]["train"]["value_max"] <= 1
    manifest_zip = client.get(result["manifest_download_url"])
    assert manifest_zip.status_code == 200
    with zipfile.ZipFile(io.BytesIO(manifest_zip.data)) as archive:
        assert {"manifest.json", "train.csv", "validation.csv", "test.csv"}.issubset(archive.namelist())
    status = client.get("/api/tensorflow/status").get_json()
    assert status["image_count"] == 3
    assert status["original_count"] == 1 and status["augmented_count"] == 2
    assert status["original_count"] == 1 and status["augmented_count"] == 2
    assert "available" in status
