"""ArtifactAugment AI local Flask application."""
from __future__ import annotations

import csv
import hashlib
import io
import json
import mimetypes
import os
import random
import re
import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

import cv2
import numpy as np
from flask import Flask, abort, jsonify, render_template, request, send_file, send_from_directory
from werkzeug.utils import secure_filename

from augmentation.pipeline import generate_variation
from augmentation.validation import image_digest, inspect_image
from config import Config
from database import connect, initialize
from tensorflow_integration.dataset_split import create_grouped_split
from tensorflow_integration.dataset_loader import load_tf_dataset


PIPELINE_STAGES = ["image_upload", "image_validation", "preprocessing", "lighting_augmentation",
                   "geometric_augmentation", "dataset_generation", "quality_validation", "complete"]


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


def safe_category(value: str | None) -> str:
    value = re.sub(r"[^A-Za-z0-9 _-]", "", (value or "Uncategorized")).strip(" ._-")[:48]
    return value or "Uncategorized"


def safe_stem(filename: str) -> str:
    name = Path(filename).stem
    cleaned = secure_filename(name)[:50]
    return cleaned or "artifact"


def image_from_bytes(data: bytes) -> np.ndarray | None:
    if not data:
        return None
    return cv2.imdecode(np.frombuffer(data, dtype=np.uint8), cv2.IMREAD_COLOR)


def row_to_image(row, dataset_root: Path) -> dict:
    record = dict(row)
    record["source_filename"] = record.get("source_filename") or record["filename"]
    record["parameters"] = json.loads(record.pop("parameters_json", "{}"))
    record["quality"] = json.loads(record.pop("quality_json", "{}"))
    record["path"] = str((dataset_root / record.pop("relative_path")).resolve())
    record["preview_url"] = f"/api/images/{record['id']}/file"
    return record


def create_app(test_config: dict | None = None) -> Flask:
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(Config)
    if test_config:
        app.config.update(test_config)
    app.config["DATA_ROOT"] = Path(app.config["DATA_ROOT"]).resolve()
    app.config["DATASET_ROOT"] = Path(app.config["DATASET_ROOT"]).resolve()
    app.config["ORIGINAL_ROOT"] = Path(app.config["ORIGINAL_ROOT"]).resolve()
    app.config["AUGMENTED_ROOT"] = Path(app.config["AUGMENTED_ROOT"]).resolve()
    app.config["DATABASE"] = Path(app.config["DATABASE"]).resolve()
    for key in ("DATA_ROOT", "DATASET_ROOT", "ORIGINAL_ROOT", "AUGMENTED_ROOT"):
        Path(app.config[key]).mkdir(parents=True, exist_ok=True)
    initialize(app.config["DATABASE"])
    executor = ThreadPoolExecutor(max_workers=2, thread_name_prefix="artifactaugment")
    app.extensions["augmentation_executor"] = executor
    manifest_lock = threading.Lock()

    def db():
        return connect(app.config["DATABASE"])

    def all_image_rows(where: str = "", params: tuple = ()) -> list[dict]:
        with db() as connection:
            rows = connection.execute("SELECT * FROM images " + where + " ORDER BY created_at DESC", params).fetchall()
        return [row_to_image(row, app.config["DATASET_ROOT"]) for row in rows]

    def initial_stage_states() -> dict:
        now = utc_now()
        states = {name: {"status": "pending", "started_at": None, "finished_at": None,
                         "duration_seconds": None, "message": "Waiting"}
                  for name in PIPELINE_STAGES}
        states["image_upload"] = {"status": "completed", "started_at": now, "finished_at": now,
                                  "duration_seconds": 0, "message": "Image upload and source storage completed"}
        return states

    def append_log(job_id: str, stage: str, message: str, level: str = "info") -> None:
        with db() as connection:
            row = connection.execute("SELECT logs_json, stages_json, current_stage, config_json FROM jobs WHERE id=?", (job_id,)).fetchone()
            if not row:
                return
            events = json.loads(row["logs_json"])
            now = utc_now()
            events.append({"time": now, "stage": stage, "message": message, "level": level})
            states = json.loads(row["stages_json"] or "{}")
            for name in PIPELINE_STAGES:
                states.setdefault(name, {"status": "pending", "started_at": None, "finished_at": None,
                                         "duration_seconds": None, "message": "Waiting"})
            if stage in PIPELINE_STAGES:
                previous = states.get(row["current_stage"])
                if previous and previous["status"] == "running" and row["current_stage"] != stage:
                    previous["status"] = "completed"
                    previous["finished_at"] = now
                    previous["duration_seconds"] = round(max(0, time.perf_counter() - previous.get("_started_epoch", time.perf_counter())), 3)
                state = states[stage]
                if stage == "complete":
                    for name in PIPELINE_STAGES[:-1]:
                        if states[name]["status"] == "running":
                            states[name]["status"] = "completed"
                            states[name]["finished_at"] = now
                            states[name]["duration_seconds"] = round(max(0, time.perf_counter() - states[name].get("_started_epoch", time.perf_counter())), 3)
                        elif states[name]["status"] == "pending":
                            config = json.loads(row["config_json"] or "{}")
                            disabled = ((name == "lighting_augmentation" and not config.get("lighting", True))
                                        or (name == "geometric_augmentation" and not config.get("geometry", True)))
                            final_state = "completed" if disabled else "failed"
                            pending_message = "Disabled in this job configuration" if disabled else "Not reached because a preceding stage failed"
                            states[name].update(status=final_state, message=pending_message)
                    state.update(status="completed", started_at=now, finished_at=now,
                                 duration_seconds=0, message=message)
                elif level == "error":
                    state.update(status="failed", started_at=state.get("started_at") or now,
                                 finished_at=now, duration_seconds=0, message=message)
                elif state["status"] != "failed":
                    if state["status"] in ("pending", "completed"):
                        state.update(status="running", started_at=state.get("started_at") or now,
                                     finished_at=None, duration_seconds=None,
                                     _started_epoch=state.get("_started_epoch", time.perf_counter()))
                    state["message"] = message
            current_stage = stage if stage in PIPELINE_STAGES else row["current_stage"]
            connection.execute("UPDATE jobs SET current_stage=?, logs_json=?, stages_json=? WHERE id=?",
                               (current_stage, json.dumps(events[-250:]), json.dumps(states), job_id))

    def set_job(job_id: str, **values) -> None:
        if not values:
            return
        fields = ", ".join(f"{key}=?" for key in values)
        with db() as connection:
            connection.execute(f"UPDATE jobs SET {fields} WHERE id=?", (*values.values(), job_id))

    def refresh_manifest() -> None:
        fields = ["id", "filename", "source_filename", "kind", "original_id", "category", "transformation",
                  "parameters_json", "width", "height", "size_bytes", "sha256", "seed", "created_at"]
        manifest = app.config["DATASET_ROOT"] / "manifest.csv"
        temporary = app.config["DATASET_ROOT"] / f".manifest-{uuid.uuid4().hex}.tmp"
        with manifest_lock:
            with db() as connection:
                rows = connection.execute("SELECT " + ", ".join(fields) + " FROM images ORDER BY created_at").fetchall()
            try:
                with temporary.open("w", newline="", encoding="utf-8") as handle:
                    writer = csv.writer(handle)
                    writer.writerow(fields)
                    for row in rows:
                        writer.writerow([row[field] for field in fields])
                os.replace(temporary, manifest)
            finally:
                if temporary.exists():
                    temporary.unlink()

    def add_image(record: dict) -> None:
        with db() as connection:
            connection.execute("""INSERT INTO images
            (id, filename, source_filename, relative_path, kind, original_id, category, transformation, parameters_json,
                 width, height, size_bytes, sha256, seed, quality_json, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (record["id"], record["filename"], record.get("source_filename", record["filename"]), record["relative_path"], record["kind"], record.get("original_id"),
                 record["category"], record.get("transformation", "original"), json.dumps(record.get("parameters", {})),
                 record["width"], record["height"], record["size_bytes"], record["sha256"], record.get("seed"),
                 json.dumps(record.get("quality", {})), record["created_at"]))
        refresh_manifest()

    refresh_manifest()

    def save_original(data: bytes, filename: str, category: str) -> dict:
        ext = Path(filename).suffix.lower().lstrip(".")
        if ext not in app.config["ALLOWED_IMAGE_EXTENSIONS"]:
            raise ValueError("Use a JPG, JPEG, PNG, or WebP image.")
        if len(data) > app.config["MAX_IMAGE_BYTES"]:
            raise ValueError("Each image must be 16 MB or smaller.")
        image = image_from_bytes(data)
        if image is None:
            raise ValueError("The file is not a readable image. Use JPG, JPEG, PNG, or WebP.")
        height, width = image.shape[:2]
        if width < 32 or height < 32 or width > 12000 or height > 12000:
            raise ValueError("Image dimensions must be between 32 and 12,000 pixels per side.")
        category = safe_category(category)
        image_id = uuid.uuid4().hex
        stored_name = f"{image_id[:16]}.{ext}"
        category_dir = app.config["ORIGINAL_ROOT"] / category
        category_dir.mkdir(parents=True, exist_ok=True)
        target = category_dir / stored_name
        while target.exists():
            image_id = uuid.uuid4().hex
            stored_name = f"{image_id[:16]}.{ext}"
            target = category_dir / stored_name
        target.write_bytes(data)
        relative = target.relative_to(app.config["DATASET_ROOT"]).as_posix()
        record = {"id": image_id, "filename": stored_name, "source_filename": Path(filename.replace("\\", "/")).name[:180], "relative_path": relative, "kind": "original",
                  "category": category, "transformation": "original", "parameters": {}, "width": width,
                  "height": height, "size_bytes": len(data), "sha256": hashlib.sha256(data).hexdigest(),
                  "quality": inspect_image(image), "created_at": utc_now()}
        add_image(record)
        return record

    def run_job(job_id: str, sources: list[dict], config: dict, rejected: list[dict]) -> None:
        started = time.perf_counter()
        set_job(job_id, status="running", current_stage="image_validation")
        generated: list[dict] = []
        item_results: list[dict] = [{"filename": item["filename"], "status": "failed", "error": item["error"], "generated": 0}
                                    for item in rejected]
        append_log(job_id, "image_validation", f"Validated {len(sources)} image(s); {len(rejected)} file(s) rejected.")
        for rejected_item in rejected:
            append_log(job_id, "image_validation", f"Rejected {rejected_item['filename']}: {rejected_item['error']}", "error")
        processed = len(rejected)
        if processed:
            set_job(job_id, completed=processed)
        digest_seen: set[str] = set()
        for source_record in sources:
            entry = {"source_id": source_record["id"], "filename": source_record["filename"], "status": "running", "generated": 0}
            item_results.append(entry)
            active_source_stage = "preprocessing"
            try:
                append_log(job_id, "preprocessing", f"Reading {source_record['filename']}.")
                source = image_from_bytes(Path(source_record["path"]).read_bytes())
                if source is None:
                    raise ValueError("Stored source image failed integrity decoding.")
                if config["lighting"]:
                    active_source_stage = "lighting_augmentation"
                    append_log(job_id, "lighting_augmentation", f"Applying controlled lighting transforms to {source_record['filename']}.")
                if config["geometry"]:
                    active_source_stage = "geometric_augmentation"
                    append_log(job_id, "geometric_augmentation", f"Applying controlled viewing-angle transforms to {source_record['filename']}.")
                category_dir = app.config["AUGMENTED_ROOT"] / source_record["category"]
                category_dir.mkdir(parents=True, exist_ok=True)
                source_digests = {image_digest(source)}
                for index in range(config["variations"]):
                    active_source_stage = "dataset_generation"
                    append_log(job_id, "dataset_generation", f"Generating variation {index + 1} of {config['variations']} for {source_record['filename']}.")
                    seed = int(config["seed"] + index + int(source_record["id"][:8], 16))
                    output, names, params, _ = generate_variation(source, config, seed, validate=False)
                    digest = image_digest(output)
                    out_id = uuid.uuid4().hex
                    transform_slug = re.sub(r"[^A-Za-z0-9]+", "_", "_".join(names)).strip("_")[:52] or "variation"
                    out_name = f"{safe_stem(source_record.get('source_filename', source_record['filename']))}_{transform_slug}_{out_id[:8]}_v{index + 1:02d}.png"
                    target = category_dir / out_name
                    while target.exists():
                        out_id = uuid.uuid4().hex
                        out_name = f"{out_id[:16]}_v{index + 1:02d}.png"
                        target = category_dir / out_name
                    ok, encoded = cv2.imencode(".png", output)
                    if not ok:
                        raise ValueError("OpenCV could not encode a generated image.")
                    encoded.tofile(str(target))
                    active_source_stage = "quality_validation"
                    append_log(job_id, "quality_validation", f"Checking generated image quality for {out_name}.")
                    quality = inspect_image(output, source)
                    if not quality["valid"]:
                        target.unlink(missing_ok=True)
                        raise ValueError("Generated image failed integrity validation: " + "; ".join(quality["issues"]))
                    if digest in source_digests or digest in digest_seen:
                        quality["metrics"]["duplicate_output"] = True
                        quality["issues"].append("Pixel-identical output detected in this batch.")
                    else:
                        quality["metrics"]["duplicate_output"] = False
                    digest_seen.add(digest)
                    relative = target.relative_to(app.config["DATASET_ROOT"]).as_posix()
                    record = {"id": out_id, "filename": out_name, "relative_path": relative, "kind": "augmented",
                              "source_filename": source_record.get("source_filename", source_record["filename"]),
                              "original_id": source_record["id"], "category": source_record["category"],
                              "transformation": ", ".join(names), "parameters": params, "width": output.shape[1],
                              "height": output.shape[0], "size_bytes": target.stat().st_size,
                              "sha256": hashlib.sha256(target.read_bytes()).hexdigest(), "seed": seed,
                              "quality": quality, "created_at": utc_now()}
                    add_image(record)
                    record["preview_url"] = f"/api/images/{out_id}/file"
                    generated.append(record)
                    entry["generated"] += 1
                    entry.setdefault("outputs", []).append(out_id)
                entry["status"] = "completed"
                entry["quality_summary"] = "review" if any(g["quality"]["issues"] for g in generated if g.get("original_id") == source_record["id"]) else "passed_indicators"
                append_log(job_id, "quality_validation", f"Generated and checked {entry['generated']} variation(s) for {source_record['filename']}.")
            except Exception as exc:  # keep each bad source isolated from its batch peers.
                entry["status"] = "failed"
                entry["error"] = str(exc)
                append_log(job_id, active_source_stage, f"{source_record['filename']}: {exc}", "error")
            processed += 1
            set_job(job_id, completed=processed)
            with db() as connection:
                connection.execute("UPDATE jobs SET result_json=? WHERE id=?",
                                   (json.dumps({"items": item_results, "generated": generated}, default=str), job_id))
        failed = sum(item["status"] == "failed" for item in item_results)
        status = "completed_with_errors" if failed else "completed"
        duration = round(time.perf_counter() - started, 3)
        append_log(job_id, "complete", f"Finished with {len(generated)} variation(s) and {failed} failed input(s).")
        set_job(job_id, status=status, current_stage="complete", finished_at=utc_now(), duration_seconds=duration,
                result_json=json.dumps({"items": item_results, "generated": generated}, default=str))

    @app.get("/")
    def home():
        originals = all_image_rows("WHERE kind='original'")
        source = originals[0] if originals else None
        variation = None
        if source:
            linked = all_image_rows("WHERE kind='augmented' AND original_id=?", (source["id"],))
            variation = linked[0] if linked else None
        stats_data = stats_snapshot()
        return render_template("index.html", home_source=source, home_variation=variation, home_stats=stats_data)

    @app.get("/studio")
    def studio():
        return render_template("augment.html")

    @app.get("/dataset")
    def dataset_page():
        return render_template("dataset.html")

    @app.get("/pipeline")
    def pipeline_page():
        return render_template("pipeline.html")

    @app.get("/tensorflow")
    def tensorflow_page():
        return render_template("tensorflow.html")

    @app.get("/about")
    def about():
        return render_template("about.html")

    @app.get("/api/health")
    def health():
        return jsonify({"status": "ok", "application": "ArtifactAugment AI", "time": utc_now()})

    @app.get("/api/stats")
    def stats():
        return jsonify(stats_snapshot())

    def stats_snapshot() -> dict:
        with db() as connection:
            originals = connection.execute("SELECT COUNT(*) n FROM images WHERE kind='original'").fetchone()["n"]
            augmented = connection.execute("SELECT COUNT(*) n FROM images WHERE kind='augmented'").fetchone()["n"]
            transform_rows = connection.execute("SELECT transformation FROM images WHERE kind='augmented'").fetchall()
            transformations = len({name.strip() for row in transform_rows for name in row["transformation"].split(",") if name.strip()})
            categories = connection.execute("SELECT COUNT(DISTINCT category) n FROM images").fetchone()["n"]
        return {"original_artifacts": originals, "augmented_variations": augmented,
                "transformations_applied": transformations, "artifact_categories": categories,
                "is_empty": originals == 0}

    @app.post("/api/upload")
    def upload_originals():
        files = request.files.getlist("images") or request.files.getlist("image")
        if not files:
            return jsonify({"error": "Choose one or more JPG, JPEG, PNG, or WebP images."}), 400
        if len(files) > app.config["MAX_BATCH_FILES"]:
            return jsonify({"error": f"Upload up to {app.config['MAX_BATCH_FILES']} images at a time."}), 400
        category = request.form.get("category", "Uncategorized")
        stored, rejected = [], []
        for file in files:
            name = file.filename or "unnamed"
            try:
                record = save_original(file.read(), name, request.form.get(f"category_{name}", category))
                stored.append({"id": record["id"], "filename": name, "category": record["category"],
                               "preview_url": f"/api/images/{record['id']}/file"})
            except (ValueError, OSError) as exc:
                rejected.append({"filename": name, "error": str(exc)})
        status = 200 if stored else 400
        return jsonify({"stored": stored, "rejected": rejected, "message": f"Stored {len(stored)} source image(s)."}), status

    def parse_config(data: dict) -> dict:
        def number(key, default, low, high):
            value = float(data.get(key, default))
            if not np.isfinite(value) or not low <= value <= high:
                raise ValueError(f"{key.replace('_', ' ').capitalize()} must be from {low} to {high}.")
            return value
        variations = int(data.get("variations", 4))
        if variations < 1 or variations > 16:
            raise ValueError("Variations must be between 1 and 16 per image.")
        lighting = str(data.get("lighting", "true")).lower() in ("true", "1", "yes", "on")
        geometry = str(data.get("geometry", "true")).lower() in ("true", "1", "yes", "on")
        if not lighting and not geometry:
            raise ValueError("Enable lighting or viewing-angle transformations.")
        seed = int(data.get("seed", 42))
        if seed < 0 or seed > 4_294_967_295:
            raise ValueError("Random seed must be between 0 and 4,294,967,295.")
        return {"lighting": lighting, "geometry": geometry, "brightness": number("brightness", .18, 0, .45),
                "contrast": number("contrast", .22, 0, .4), "gamma_min": number("gamma_min", .78, .4, 1.0),
                "gamma_max": number("gamma_max", 1.28, 1.0, 2.0), "illumination": number("illumination", .12, 0, .3),
                "rotation": number("rotation", 12, 0, 35), "perspective": number("perspective", .06, 0, .14),
                "flip_probability": number("flip_probability", .25, 0, 1),
                "vertical_flip_probability": number("vertical_flip_probability", .25, 0, 1),
                "probability": number("probability", .85, .1, 1), "variations": variations,
                "seed": seed}

    @app.post("/api/jobs")
    def create_job():
        files = request.files.getlist("images")
        if not files:
            return jsonify({"error": "Choose at least one image to process."}), 400
        if len(files) > app.config["MAX_BATCH_FILES"]:
            return jsonify({"error": f"A batch can contain up to {app.config['MAX_BATCH_FILES']} images."}), 400
        try:
            config = parse_config(request.form)
        except (ValueError, TypeError) as exc:
            return jsonify({"error": str(exc)}), 400
        category = safe_category(request.form.get("category", "Uncategorized"))
        sources, rejected = [], []
        for file in files:
            name = file.filename or "unnamed"
            try:
                record = save_original(file.read(), name, category)
                record["path"] = str((app.config["DATASET_ROOT"] / record["relative_path"]).resolve())
                sources.append(record)
            except (ValueError, OSError) as exc:
                rejected.append({"filename": name, "error": str(exc)})
        if not sources:
            return jsonify({"error": "No valid image could be added to the batch.", "rejected": rejected}), 400
        job_id = uuid.uuid4().hex
        total = len(sources) + len(rejected)
        with db() as connection:
            connection.execute("INSERT INTO jobs (id,status,current_stage,completed,total,started_at,logs_json,result_json,config_json,stages_json) VALUES (?,?,?,?,?,?,?,?,?,?)",
                               (job_id, "queued", "image_upload", 0, total, utc_now(), "[]", json.dumps({"items": [], "generated": []}), json.dumps(config), json.dumps(initial_stage_states())))
        executor.submit(run_job, job_id, sources, config, rejected)
        return jsonify({"job_id": job_id, "status": "queued", "total": total, "accepted": len(sources),
                        "rejected": rejected, "poll_url": f"/api/jobs/{job_id}"}), 202

    @app.get("/api/jobs")
    def list_jobs():
        with db() as connection:
            rows = connection.execute("SELECT * FROM jobs ORDER BY started_at DESC LIMIT 30").fetchall()
        return jsonify([job_to_dict(row) for row in rows])

    def job_to_dict(row) -> dict:
        result = dict(row)
        result["logs"] = json.loads(result.pop("logs_json"))
        result["result"] = json.loads(result.pop("result_json"))
        result["config"] = json.loads(result.pop("config_json"))
        stages_json = result.pop("stages_json", "{}")
        result["stages"] = json.loads(stages_json or "{}")
        if not result["stages"]:
            # Existing jobs predate persisted stage states. Reconstruct only
            # what their recorded logs and terminal status support.
            events_by_stage = {name: [event for event in result["logs"] if event.get("stage") == name]
                               for name in PIPELINE_STAGES}
            terminal_job = result["status"] in ("completed", "completed_with_errors", "failed")
            for name in PIPELINE_STAGES:
                events = events_by_stage[name]
                errors = [event for event in events if event.get("level") == "error"]
                if errors:
                    status, message = "failed", errors[-1].get("message", "Recorded stage error")
                elif name == "image_upload":
                    status, message = "completed", "Source images were stored before the job was queued"
                elif name == "complete" and terminal_job:
                    status, message = "completed", "Job reached a recorded terminal state"
                elif events:
                    status = "completed" if terminal_job or name != result["current_stage"] else "running"
                    message = events[-1].get("message", "Recorded in the earlier job log")
                elif terminal_job and ((name == "lighting_augmentation" and not result["config"].get("lighting", True))
                                      or (name == "geometric_augmentation" and not result["config"].get("geometry", True))):
                    status, message = "completed", "Disabled in this job configuration"
                elif terminal_job:
                    status, message = ("failed", "Not reached because a preceding stage failed") if result["status"] != "completed" else ("completed", "Timing unavailable for this earlier job")
                else:
                    status, message = "pending", "Waiting"
                result["stages"][name] = {"status": status,
                                          "started_at": events[0].get("time") if events else None,
                                          "finished_at": events[-1].get("time") if events and status in ("completed", "failed") else None,
                                          "duration_seconds": None, "message": message}
        for name in PIPELINE_STAGES:
            result["stages"].setdefault(name, {"status": "pending", "started_at": None,
                                               "finished_at": None, "duration_seconds": None,
                                               "message": "No stage details recorded"})
            result["stages"][name].pop("_started_epoch", None)
        result["progress_percent"] = round(result["completed"] / max(1, result["total"]) * 100, 1)
        return result

    @app.get("/api/jobs/<job_id>")
    def get_job(job_id):
        with db() as connection:
            row = connection.execute("SELECT * FROM jobs WHERE id=?", (job_id,)).fetchone()
        if not row:
            return jsonify({"error": "Processing job not found."}), 404
        return jsonify(job_to_dict(row))

    @app.get("/api/dataset")
    def dataset_records():
        clauses, params = [], []
        for field in ("kind", "category"):
            value = request.args.get(field)
            if value and value != "all":
                clauses.append(f"{field}=?")
                params.append(value)
        transform = request.args.get("transformation")
        if transform:
            clauses.append("transformation LIKE ?")
            params.append(f"%{transform}%")
        search = request.args.get("search")
        if search:
            clauses.append("(filename LIKE ? OR source_filename LIKE ? OR category LIKE ? OR transformation LIKE ? OR id LIKE ? OR original_id LIKE ?)")
            params.extend([f"%{search}%"] * 6)
        where = "WHERE " + " AND ".join(clauses) if clauses else ""
        records = all_image_rows(where, tuple(params))
        categories = sorted({record["category"] for record in all_image_rows()})
        transforms = sorted({transform for record in all_image_rows() if record["kind"] == "augmented" for transform in record["transformation"].split(", ")})
        return jsonify({"items": records[:1000], "total": len(records), "categories": categories, "transformations": transforms})

    @app.get("/api/images/<image_id>")
    def image_detail(image_id):
        records = all_image_rows("WHERE id=?", (image_id,))
        if not records:
            return jsonify({"error": "Image not found."}), 404
        record = records[0]
        if record["original_id"]:
            parent = all_image_rows("WHERE id=?", (record["original_id"],))
            record["original"] = parent[0] if parent else None
        else:
            record["variations"] = all_image_rows("WHERE original_id=?", (record["id"],))
        return jsonify(record)

    @app.get("/api/images/<image_id>/file")
    def image_file(image_id):
        with db() as connection:
            row = connection.execute("SELECT relative_path, filename FROM images WHERE id=?", (image_id,)).fetchone()
        if not row:
            abort(404)
        target = (app.config["DATASET_ROOT"] / row["relative_path"]).resolve()
        if app.config["DATASET_ROOT"] not in target.parents or not target.is_file():
            abort(404)
        extension = Path(row["filename"]).suffix.lower()
        mimetype = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png", ".webp": "image/webp"}.get(extension)
        return send_file(target, mimetype=mimetype or mimetypes.guess_type(row["filename"])[0] or "application/octet-stream", conditional=True)

    @app.get("/api/export.zip")
    def export_dataset():
        kind = request.args.get("kind", "all")
        if kind not in ("all", "original", "augmented"):
            return jsonify({"error": "Unknown image type filter."}), 400
        records = all_image_rows("WHERE kind=?" if kind != "all" else "", (kind,) if kind != "all" else ())
        buffer = io.BytesIO()
        with zipfile_open(buffer) as archive:
            manifest_rows = []
            for record in records:
                source_path = Path(record["path"])
                if not source_path.is_file() or app.config["DATASET_ROOT"] not in source_path.resolve().parents:
                    continue
                arcname = f"{record['kind']}/{record['category']}/{record['filename']}"
                archive.write(source_path, arcname)
                manifest_rows.append({"id": record["id"], "filename": record["filename"], "kind": record["kind"],
                                     "original_id": record["original_id"] or "", "category": record["category"],
                                     "transformation": record["transformation"], "parameters": json.dumps(record["parameters"]),
                                     "width": record["width"], "height": record["height"], "created_at": record["created_at"]})
            manifest = io.StringIO()
            if manifest_rows:
                writer = csv.DictWriter(manifest, fieldnames=manifest_rows[0].keys())
                writer.writeheader()
                writer.writerows(manifest_rows)
            archive.writestr("manifest.csv", manifest.getvalue())
        buffer.seek(0)
        return send_file(buffer, mimetype="application/zip", as_attachment=True, download_name="artifactaugment-dataset.zip")

    @app.get("/api/tensorflow/status")
    def tensorflow_status():
        try:
            import tensorflow as tf
            available, version, error = True, tf.__version__, None
        except Exception as exc:
            available, version, error = False, None, str(exc)
        records = all_image_rows()
        with db() as connection:
            original_count = connection.execute("SELECT COUNT(*) n FROM images WHERE kind='original'").fetchone()["n"]
            augmented_count = connection.execute("SELECT COUNT(*) n FROM images WHERE kind='augmented'").fetchone()["n"]
        return jsonify({"available": available, "version": version, "dependency_error": error,
                        "original_count": original_count, "augmented_count": augmented_count,
                        "image_count": len(records), "identity_count": len({r["original_id"] or r["id"] for r in records}),
                        "categories": sorted({r["category"] for r in records})})

    @app.post("/api/tensorflow/prepare")
    def prepare_tensorflow():
        try:
            data = request.get_json(silent=True) or {}
            records = all_image_rows()
            if not records:
                return jsonify({"error": "Add artifact images before preparing a TensorFlow dataset."}), 400
            ratios = (float(data.get("train", .70)), float(data.get("validation", .15)), float(data.get("test", .15)))
            seed = int(data.get("seed", 42))
            batch_size = int(data.get("batch_size", 32))
            size = int(data.get("image_size", 224))
            if not 1 <= batch_size <= 512:
                raise ValueError("Batch size must be between 1 and 512.")
            if not 32 <= size <= 2048:
                raise ValueError("Image size must be between 32 and 2,048 pixels.")
            split = create_grouped_split(records, app.config["DATASET_ROOT"], ratios=ratios, seed=seed)
            output_root = Path(split["output_root"])
            result_base = {"split_created": True, "run_id": split["run_id"],
                           "output_root": str(output_root.relative_to(app.config["DATA_ROOT"])),
                           "manifest_download_url": f"/api/tensorflow/runs/{split['run_id']}/manifest.zip",
                           "counts": split["counts"], "identity_counts": split["identity_counts"],
                           "category_counts": split["category_counts"], "warnings": list(split["warnings"]),
                           "leakage_free": True, "image_size": [size, size], "batch_size": batch_size,
                           "seed": seed}
            if split["counts"]["test"] == 0:
                result_base["warnings"].append("The test partition is empty; more independent source artifact identities are needed for a three-way evaluation split.")
            try:
                import tensorflow as tf
            except Exception as exc:
                return jsonify({**result_base, "tensorflow_available": False, "tf_data_initialized": False,
                                "dependency_error": str(exc),
                                "message": "Identity-safe partitions were created, but TensorFlow could not be loaded."})
            datasets, classes, sample_batches = {}, {}, {}
            category_names = sorted({record["category"] for record in records})
            try:
                for name in ("train", "validation", "test"):
                    split_dir = output_root / name
                    if split["counts"][name] == 0:
                        datasets[name] = 0
                        continue
                    dataset, labels = load_tf_dataset(split_dir, image_size=(size, size), batch_size=batch_size,
                                                      seed=seed, shuffle=name == "train", class_names=category_names)
                    datasets[name] = sum(1 for _ in dataset)
                    classes[name] = labels
                    for images, label_values in dataset.take(1):
                        sample_batches[name] = {"shape": [int(value) for value in images.shape],
                                                "value_min": float(tf.reduce_min(images).numpy()),
                                                "value_max": float(tf.reduce_max(images).numpy()),
                                                "labels": [int(value) for value in label_values.numpy()]}
                        break
            except Exception as exc:
                return jsonify({**result_base, "tensorflow_available": True, "tensorflow_version": tf.__version__,
                                "tf_data_initialized": False, "initialization_error": str(exc),
                                "message": "Grouped partitions were created, but tf.data initialization failed."})
            return jsonify({**result_base, "tensorflow_available": True, "tensorflow_version": tf.__version__,
                            "tf_data_initialized": True, "classes": classes, "batches": datasets,
                            "sample_batches": sample_batches,
                            "message": "Grouped partitions were created by source artifact identity and tf.data pipelines decoded, resized, normalized, batched and prefetched images."})
        except (ValueError, TypeError, OSError) as exc:
            return jsonify({"error": str(exc)}), 400

    @app.get("/api/tensorflow/runs/<run_id>/manifest.zip")
    def download_tensorflow_manifest(run_id):
        if not re.fullmatch(r"[a-f0-9]{10}", run_id):
            abort(404)
        prepared_root = (app.config["DATASET_ROOT"] / "prepared").resolve()
        run_root = (prepared_root / run_id).resolve()
        if prepared_root not in run_root.parents or not run_root.is_dir():
            abort(404)
        buffer = io.BytesIO()
        with zipfile_open(buffer) as archive:
            for name in ("manifest.json", "train.csv", "validation.csv", "test.csv"):
                path = run_root / name
                if path.is_file() and run_root in path.resolve().parents:
                    archive.write(path, arcname=name)
        buffer.seek(0)
        return send_file(buffer, mimetype="application/zip", as_attachment=True,
                         download_name=f"artifactaugment-split-{run_id}.zip")

    @app.errorhandler(413)
    def too_large(_error):
        return jsonify({"error": "The request exceeds the 64 MB upload limit."}), 413

    @app.errorhandler(404)
    def not_found(_error):
        if request.path.startswith("/api/"):
            return jsonify({"error": "Resource not found."}), 404
        return "Page not found", 404

    return app


def zipfile_open(buffer):
    import zipfile
    return zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_DEFLATED)


app = create_app()

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.environ.get("PORT", 5001)), debug=False, threaded=True)

