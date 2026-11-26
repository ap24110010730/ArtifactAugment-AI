# Test and evidence report

**Run date:** 22 November 2026  
**Command:** `C:\Users\LENOVO\Documents\Codex\venvs\artifactaugment\Scripts\python.exe -m pytest -q`  
**Result:** 12 passed in 48.97 seconds.  
**Environment:** Python 3.11.1, Flask 3.1.3, OpenCV 5.1.0, Albumentations 2.0.8, NumPy 2.4.6, Pillow 12.3.0, pytest 9.2.0 and TensorFlow 2.21.0.

## Automated coverage

| Area | Verified behavior |
|---|---|
| Flask pages | All six application pages and health/status APIs return successfully; the removed `/explorer-3d` route returns 404. |
| Image upload | JPG, JPEG, PNG and WebP are accepted; corrupt files, unsupported extensions and oversized files are rejected. WebP serving uses the correct `image/webp` MIME type. |
| Augmentation | Real lighting and geometric variations are generated; horizontal/vertical flip and seeded repeatability are checked. Source images remain unchanged. |
| Jobs and pipeline | Batch completion, per-image error isolation, unique descriptive filenames, recorded stages and terminal job status are checked. |
| Dataset | Lineage, search metadata, comparison records, ZIP export and manifest behavior are checked. |
| TensorFlow | A genuine `tf.data` pipeline initializes; sample tensor shape and `[0, 1]` value range are checked. Grouped partitions keep source identities together and report empty partitions for small collections. |
| Homepage | Navigation contains the six retained sections, the supplied bust image is served, and statistics render from stored dataset values. |

Python compilation and `node --check` passed for the browser JavaScript files.

## Dataset and interpretation

The existing project database remains at 2 original images, 8 augmented variations and 2 source identities. With only two identities, the real collection cannot populate train, validation and test partitions without leakage. The application reports the resulting empty partition. No classifier training or accuracy claim is made.

The supplied marble bust is labeled showcase artwork and is not included in collection counts. Live preview thumbnails and statistics are based on stored image records.

## Browser review

Chrome showed that port 5000 was serving a stale copy (it still displayed 3D Explorer and amphora artwork). The current package is configured for port 5001. Port 5001 must be started from the VS Code terminal on the same Windows machine as the browser; this execution session could not verify that local browser connection. No developer-console capture was taken.
