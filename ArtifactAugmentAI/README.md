# ArtifactAugment AI

**Museum Artifact Image Augmenter** is a local Flask application for controlled photo variation, source tracking and TensorFlow dataset preparation. It preserves the uploaded source, stores unique image variations with their identity and transformation metadata, computes image-quality indicators and builds identity-grouped `tf.data` inputs. It does not train an artifact classifier or claim to add archaeological evidence.

The homepage uses the supplied marble bust cutout as labeled showcase artwork. It is not counted as a collection image; preview thumbnails and workspace statistics use stored dataset records.

## Project team

- Sai Subash Raja
- Khushwanth Medarametla
- Shreyank Gautam Madhyanapu
- Venu Madhav Kodipalli

## Requirements

- Python 3.11 (64-bit Windows, macOS or Linux)
- A modern browser
- Internet access to install Python packages and load Google Fonts; image processing runs locally
- Free disk space for the Python environment, TensorFlow CPU package and dataset

## Start on Windows

In PowerShell, open the existing `ArtifactAugmentAI` project folder and run. Keep the environment in a short path because this Windows system has long-path support disabled and TensorFlow contains deeply nested headers:

```powershell
$venvDir = Join-Path $env:USERPROFILE 'Documents\Codex\venvs\artifactaugment'
py -3.11 -m venv $venvDir
& (Join-Path $venvDir 'Scripts\python.exe') -m pip install --upgrade pip
& (Join-Path $venvDir 'Scripts\python.exe') -m pip install -r requirements.txt
& (Join-Path $venvDir 'Scripts\python.exe') app.py
```

If `pip` reports `[Errno 2] No such file or directory` while copying a header under `tensorflow\include\external\com_github_grpc_grpc`, the project-root environment path has exceeded the Windows path limit. Use the short `Documents\Codex\venvs\artifactaugment` path above. The Python 3.11 wheel itself is compatible; no Windows system setting needs to be changed.

Open [http://127.0.0.1:5001](http://127.0.0.1:5001). Flask listens only on the local machine by default. Stop it with `Ctrl+C` in the server terminal.

On Windows, double-click `Start ArtifactAugment AI.lnk` to open the running app or start it if it is not running. To keep the server console visible, use `start-local.bat` and leave that window open while using the app.

On macOS or Linux:

```bash
python3.11 -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python app.py
```

## Use the application

1. In **Studio**, select or drag JPG, JPEG, PNG or WebP artifact photographs into the source panel. Files are limited to 16 MB each; a batch accepts up to 24 files.
2. Set a collection category and tune brightness, contrast, gamma, directional illumination, rotation, horizontal or vertical flip, perspective, transform probability, seed and variation count.
3. Select **Generate variations**. The backend preserves each original, records each result and reports live job progress.
4. Compare generated images with their source. Review automated indicators and download individual files or a ZIP archive.
5. In **Dataset**, search, filter by category or transformation, switch grid/list layout and open the original-to-variation comparison and metadata view.
6. In **Pipeline**, inspect backend stage states, timestamps, duration, input outcomes, logs and generated file count.
7. In **TensorFlow**, configure source-identity-safe partitions, image size, batch size and random seed. The page reports the true split counts, sample tensor values and manifest download.

## TensorFlow preparation

`requirements.txt` pins TensorFlow 2.21.0, which has a compatible 64-bit Windows wheel for Python 3.11. This project uses CPU TensorFlow on native Windows. Preparation groups images by original artifact identity before copying any files, so variations cannot leak across partitions. The `tf.data` loader uses `tf.io.read_file`, `tf.image.decode_image`, `tf.image.resize`, normalization to `[0, 1]`, batching and prefetching.

With only one or two independent artifact identities, all three partitions cannot be populated without leakage. The app reports the actual identity count and empty partitions, while still preparing the available partitions. It never creates synthetic identities to fill a split.

## Data and storage

```text
dataset/
├── original/<category>/<unique-source-name>.<ext>
├── augmented/<category>/<source>_<transforms>_<unique-id>_vNN.png
├── prepared/<run-id>/
│   ├── train/<category>/
│   ├── validation/<category>/
│   ├── test/<category>/
│   ├── train.csv, validation.csv, test.csv
│   └── manifest.json
└── manifest.csv
artifactaugment.sqlite3
```

SQLite records filenames, source identity, category, transforms and sampled parameters, dimensions, file size, SHA-256, seed, quality report and creation time. Original uploads are never overwritten. Dataset ZIP exports contain files and a manifest; TensorFlow split archives contain their JSON manifest and split CSVs.

The project dataset currently contains **2 original artifact identities and 8 stored variations**. It is too small to support a reliable three-way identity-grouped evaluation split. Do not treat generated variations as additional independent artifacts.

## Image transformations and quality review

Lighting includes brightness/contrast, gamma correction and broad directional illumination. Geometry includes rotation, horizontal and vertical flips, affine scale/shear and a mild perspective warp. Transformations use seeded random settings. Images are checked for decodability, dimensions, luminance, clipped pixels, Laplacian sharpness, edge-density change and duplicate pixels. These are indicators only; a person must verify that important artifact details remain intact.

## Automated tests

Run from the project folder:

```powershell
$venvDir = Join-Path $env:USERPROFILE 'Documents\Codex\venvs\artifactaugment'
& (Join-Path $venvDir 'Scripts\python.exe') -m pytest -q
```

The suite exercises page/API routes, image validation, real output generation, source preservation, error isolation, metadata, ZIP export, vertical flipping, TensorFlow tensor preparation, identity-overlap prevention and unsafe-path rejection.

## Project documentation

- [Academic project report](docs/PROJECT_REPORT.md)
- [Evaluation mapping](EVALUATION_MAPPING.md)
- [Architecture notes](docs/ARCHITECTURE.md)
- [Demonstration guide](docs/DEMONSTRATION.md)
- [Verification report](reports/TEST_REPORT.md)
- Final browser screenshots: `reports/screenshots/`
