# Demonstration guide

## Start the local application

From the existing project folder in PowerShell:

```powershell
.\.venv\Scripts\python.exe app.py
```

Open [http://127.0.0.1:5001](http://127.0.0.1:5001). The project already contains two artifact photographs and eight linked variations for demonstration. Confirm that you have permission to show any additional photographs you upload.

## Suggested six-minute walkthrough

1. **Overview (30 sec):** Explain the image-condition generalization problem, show the live statistics and compare an original artifact photograph with its real stored variation.
2. **Studio (2 min):** Load an authorized JPG, JPEG, PNG or WebP, show its preview and dimensions, adjust lighting and geometric settings including vertical flip, generate a batch, and inspect actual output and quality indicators.
3. **Dataset (1 min):** Search or filter the records, switch grid/list views, open a detail modal, compare original and augmented pixels, inspect the source identity and parameters, then download the ZIP archive.
4. **Pipeline (45 sec):** Open the generated job and show the actual recorded stage states, timestamps, duration, input outcomes and generated variation count.
5. **TensorFlow (1 min):** Show the TensorFlow version and stored identity count, prepare the grouped split, verify the sample tensor shape and normalized range, and download the split metadata. Explain that two independent identities cannot populate three leakage-safe partitions.
6. **About (45 sec):** Review the project objectives, architecture, team names, evaluation criteria, expected outcomes and limitations.

## Evidence to collect

- Overview showing live counts and an original-to-variation photo comparison.
- Studio controls and a completed backend job with generated outputs.
- Dataset detail modal showing source identity, parameters and quality indicators.
- Pipeline Monitor showing actual states and job logs.
- TensorFlow Preparation showing split counts, a verified sample batch and the small-dataset warning.
- About page and `EVALUATION_MAPPING.md` showing the eight assessment categories.
- Terminal output from `.venv\\Scripts\\python.exe -m pytest -q`.

The supplied two-identity collection is a functional demonstration dataset, not a statistically sufficient collection for model evaluation. Do not describe generated variations as independent artifacts.
