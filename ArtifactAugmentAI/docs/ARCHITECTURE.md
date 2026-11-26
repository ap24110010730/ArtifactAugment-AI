# Architecture and implementation notes

## Runtime architecture

```mermaid
flowchart LR
  Browser[HTML / CSS / JavaScript] -->|HTTP and JSON| Flask[Flask application]
  Flask --> Jobs[Background augmentation worker]
  Jobs --> CV[OpenCV and Albumentations]
  CV --> Validate[Image validation indicators]
  Jobs --> Files[dataset/original and dataset/augmented]
  Flask --> DB[(SQLite image and job records)]
  Browser -->|poll job status| Flask
  Flask --> Split[Identity-grouped dataset partitioner]
  Split --> Prepared[dataset/prepared/run-id]
  Prepared --> TF[TensorFlow tf.data input pipeline]
```

## Request lifecycle

1. The browser posts image files and numeric settings to `/api/jobs`.
2. Flask validates file extension, size, decoded dimensions and image integrity. Each accepted original is stored below `dataset/original/<category>/`; its original upload name and source identity are stored in SQLite.
3. Flask creates a queued job with an initial upload stage record and submits it to a worker. The client receives the job ID and polls `/api/jobs/<id>`.
4. The worker applies seeded lighting and geometric transforms, saves unique PNG variations below `dataset/augmented/<category>/`, computes SHA-256 and quality indicators, and commits each output record.
5. Each source is handled independently. Invalid inputs and processing errors are recorded against the job without cancelling successful peers.
6. Each stage stores its current status, actual start/end timestamps, duration and last execution message. Job logs contain events written by the worker. Terminal jobs have no pending or running stage.
7. `/api/dataset` serves filtered metadata; `/api/images/<id>/file` resolves IDs through SQLite and serves files inside the configured dataset root. `/api/export.zip` writes image files and a CSV manifest into an in-memory archive.
8. TensorFlow preparation groups all records by source identity, copies whole groups into prepared partitions, and builds a `tf.data.Dataset` for each nonempty partition. The JSON and CSV split manifests can be downloaded as a ZIP.

## Storage model

Image rows record ID, stored filename, source filename, relative path, original or augmented type, parent source ID, category, transformation names and parameters, dimensions, byte count, SHA-256, random seed, quality report and creation timestamp. Job rows store current state, counts, timestamps, duration, event logs, results, configuration and persisted stage states. A schema migration adds stage records to existing databases without removing image data.

Generated IDs are random UUID hex values. New output filenames combine a sanitized source name, transformation names and a unique ID. Source uploads are never edited in place.

## Transformation behavior

Lighting parameters sample from configured ranges with a seeded NumPy generator. Geometry includes rotation, horizontal and vertical reflection, affine scale/shear and bounded perspective warping with reflected borders. Every output keeps the source dimensions. These operations alter image pixels; they do not represent evidence for details that were not photographed.

## Quality indicators

The validator computes dimensions, mean grayscale luminance, clipped pixel percentage, Laplacian variance and Canny edge density. It compares edge density with the source when available and flags pixel-identical output. Thresholds guide review; they do not assess artifact semantics or replace human inspection.

## Dataset split behavior

All original images and their variations are grouped by original ID before splitting. The partitioner assigns each group once, checks that source paths remain under the dataset root, and writes image and identity counts to a JSON manifest. If fewer than three independent source identities are available, one or more partitions remain empty and a warning explains the limitation. The current included collection has two original identities, so a populated independent test split is not possible.

## TensorFlow data flow

The loader enumerates image files under category folders, creates `tf.data.Dataset.from_tensor_slices`, reads bytes with `tf.io.read_file`, decodes with `tf.image.decode_image`, resizes and normalizes pixels to `[0, 1]`, batches, and prefetches with `tf.data.AUTOTUNE`. A common category map is used for all partitions. The application prepares data; it does not train a classifier.
