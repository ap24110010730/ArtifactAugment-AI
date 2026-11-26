# ArtifactAugment AI: Museum Artifact Image Augmenter

**University group project report**  
**Project type:** Image augmentation and dataset preparation  
**Date:** 22 November 2026

## Project team

- Sai Subash Raja
- Khushwanth Medarametla
- Shreyank Gautam Madhyanapu
- Venu Madhav Kodipalli

## Abstract

ArtifactAugment AI is a local web application that generates controlled lighting and viewing-angle variations from museum artifact photographs. A modular Python pipeline uses OpenCV and Albumentations to produce the transformations. Flask provides the browser interface and API; SQLite records image lineage, transformation parameters, processing jobs and automated image-quality indicators. A dataset-preparation module assigns each source artifact and all of its variations to one shared partition before images are copied to training, validation and test folders. TensorFlow 2.21.0 initializes genuine `tf.data` pipelines that read, decode, resize, normalize, batch and prefetch image tensors.

The project contains two original artifact photographs and eight generated variations. This collection demonstrates the software workflow but is too small for reliable three-way evaluation by artifact identity. This report does not claim classifier accuracy or restoration results.

## 1. Introduction

Museum artifact images are recorded in different lighting and viewing conditions. A small image collection may not represent the conditions encountered when a later system processes new photographs. Image augmentation offers a way to create controlled pixel-level variations from existing sources. It can broaden the image conditions available during dataset preparation, while retaining a traceable link to the original photograph.

ArtifactAugment AI provides a local interface for this process. It accepts JPG, JPEG, PNG and WebP files, applies repeatable transformation settings, stores each output with metadata, and helps prepare identity-grouped partitions for future machine-learning workflows.

## 2. Problem statement

Classification and restoration-planning models trained on limited artifact photographs may generalize poorly to other lighting conditions and camera viewpoints. Capturing new photographs for every possible condition requires time and resources. A controlled augmentation pipeline can create additional examples, but transformed images remain derived from the original photographs and cannot represent unseen surfaces or archaeological evidence.

## 3. Objectives

### Main objective

Develop a Python-based image augmentation pipeline that generates controlled lighting and viewing-angle variations while preserving the original files and their traceable identity.

### Specific objectives

1. Document dataset and photography requirements.
2. Implement brightness, contrast, gamma and directional-light variation.
3. Implement rotation, horizontal reflection, perspective and affine transforms.
4. Provide configurable single-image and batch processing.
5. Organize source and generated images with metadata and a manifest.
6. Calculate integrity and image-quality indicators.
7. Create leakage-safe grouped partitions for TensorFlow workflows.

## 4. Existing system

In a manual image-preparation workflow, a user may copy files, alter them with separate editing tools and name outputs without a consistent source relationship. Repeating the process across a batch can make transformation settings and failures harder to audit. This is a qualitative description of the workflow addressed by the project; no comparative study or measured baseline was supplied or performed.

## 5. Proposed system

The proposed system accepts images through a Flask application, validates each source, saves originals independently, and queues an asynchronous batch job. Each generated file is assigned a unique name and an SQLite row that records the source identity, category, transformation names, sampled values, dimensions, file size, digest, random seed, validation report and timestamp. The browser polls actual job status and displays outputs only after backend results are available.

## 6. Requirements

### Functional

- Accept JPG, JPEG, PNG and WebP images; support batch processing.
- Validate file type, byte size and decoded dimensions.
- Apply configurable lighting and geometric transforms.
- Store originals and generated images separately.
- Record unique image metadata, job state and processing logs.
- Search and filter dataset records and export images with a CSV manifest.
- Create partitions by source identity and report TensorFlow availability.

### Non-functional

- Run locally without paid APIs or cloud storage.
- Use safe generated storage paths, bounded uploads and ID-based file access.
- Preserve clear contrast, responsive layouts, keyboard labels and reduced-motion behavior.
- Report dependency, dataset-size and quality limitations rather than presenting absent functionality as successful.

## 7. Technology stack

| Layer | Technology |
|---|---|
| Backend and routes | Python 3, Flask |
| Image processing | OpenCV, Albumentations, NumPy |
| Image metadata | Pillow-compatible image formats, SQLite |
| Browser interface | HTML5, CSS3, JavaScript |
| ML data preparation | TensorFlow 2.21.0, `tf.data` |
| Automated checks | pytest, Flask test client |

## 8. Architecture

The browser submits files and parameters to Flask. Flask validates images, writes source files and stores metadata, then submits a job to a small worker pool. The worker applies seeded OpenCV/Albumentations operations and stores output images and quality indicators. SQLite supports the dataset explorer, pipeline monitor, downloads and manifest. TensorFlow preparation creates grouped partitions, initializes real `tf.data` pipelines, reads sample batches and returns a downloadable split manifest.

See [Architecture and implementation notes](ARCHITECTURE.md) for request flow, storage fields and safety rules.

## 9. Dataset analysis

### Dataset availability

The included manifest and database contain 10 images: two original artifact identities and eight linked variations, all in the `Uncategorized` category. Dashboard statistics are derived from SQLite. The available identities are insufficient for reliable training, validation and test partitions at the same time; the application reports empty partitions without fabricating sources.

### Dataset requirements

For a university evaluation collection, source files should have consistent category labels and sufficient resolution for the features being reviewed. JPEG, PNG and WebP formats are accepted. Category names are retained for metadata and folder organization. The application records dimensions and image-quality indicators, but users must assess focus, exposure, occlusion, surface condition and archaeological significance.

### Photography variation analysis

Relevant conditions include overall brightness, contrast, gamma/exposure and broad light direction, along with small rotations, horizontal or vertical reflection and mild perspective changes. Flips are configurable because they can invert directional details or inscriptions. Augmentation profiles should be selected for a specific collection and reviewed by a human; aggressive transformations may remove or distort identifying details.

### Development and pipeline specification

The implementation uses Python 3.11.1 and TensorFlow 2.21.0 with Flask, OpenCV, Albumentations, NumPy and pytest. The processing stages are upload, validation, preprocessing, lighting augmentation, geometric augmentation, dataset generation, quality validation and completion. Stage states, event logs, timestamps and durations are recorded in the job row. A per-image failure is logged while other valid sources continue.

## 10. Lighting augmentation

Brightness and contrast use OpenCV scaling with bounded alpha and beta values. Gamma correction uses an 8-bit lookup table. Directional illumination multiplies pixels by a broad Gaussian-like field oriented by a sampled angle. Each value is sampled from configured limits with a deterministic seed. The pipeline does not synthesize a new light source with a learned generative model.

## 11. Viewing-angle augmentation

Rotation uses an affine matrix and reflected image borders to preserve output dimensions. Perspective uses four source/destination points and OpenCV’s perspective warp; the corner movement is bounded and reflected borders avoid black wedges. A restrained scale/shear affine operation adds another pixel-grid variation. Horizontal flip uses Albumentations where available and OpenCV as a fallback; vertical flip uses OpenCV. These operations alter image pixels and cannot infer unseen surfaces. The implementation follows OpenCV’s documented affine and perspective transform model [1], [2].

## 12. Automated pipeline

The Flask API validates numeric settings and accepted formats, saves originals to category folders and creates a job record. A worker processes each valid source, saves PNG variations, and commits metadata and quality reports. Job polling returns persisted stage states, file counts, timestamps, duration, logs and per-image outcomes. Every variation uses a unique ID and a descriptive filename, and existing sources are never overwritten. Configuration includes lighting/geometry toggles, transform probability, per-operation strength controls, flip options, number of variations and seed.

## 13. Dataset management

The data layout separates `dataset/original/<category>/`, `dataset/augmented/<category>/` and per-run prepared partitions. SQLite stores original-to-variation relationships. A root `dataset/manifest.csv` is refreshed as images are stored. ZIP export includes the selected images and a CSV record of image relationships, settings, dimensions and timestamps. The Dataset Explorer supports type/category/transformation filters, text search, grid/list views and an original-to-variation comparison in its detail view.

## 14. TensorFlow integration

The partitioner first groups all rows by `original_id` (or the source image’s own ID), then assigns each group to one partition. Variations inherit their source assignment. The manifest records image and identity counts by partition and reports when too few identities are available. The loader creates `tf.data.Dataset` objects, reads bytes with `tf.io.read_file`, decodes them with `tf.image.decode_image`, resizes and normalizes values, batches them and prefetches with `tf.data.AUTOTUNE`. Each partition shares one category-to-label mapping. A sample batch check reports shape and pixel range. No classifier is trained. The official TensorFlow data guide describes this input-pipeline approach [4].

## 15. Implementation

The main modules are `app.py`, `database.py`, `augmentation/lighting.py`, `augmentation/geometric.py`, `augmentation/pipeline.py`, `augmentation/validation.py`, `tensorflow_integration/dataset_split.py` and `tensorflow_integration/dataset_loader.py`. Templates share a dark navy/lavender design system; JavaScript controls uploads, live job polling, collection filters, metadata and split reports. The application includes the requested team names in About, footer, README and report without assigning unverified responsibilities.

## 16. Testing

The pytest suite uses generated fixtures rather than museum data. It checks route responses, upload validation, real OpenCV augmentation output, image dimensions, seeded repeatability, quality flags, source-byte preservation, per-source batch failure, metadata, ZIP contents, identity-grouped partitions and out-of-root path rejection. The result is recorded in [the test report](../reports/TEST_REPORT.md).

## 17. Results

The final automated test count and timing are recorded after the current implementation in [the test report](../reports/TEST_REPORT.md). Tests use generated fixtures and exercise augmentation, source preservation, batch error isolation, stage states, metadata, ZIP contents, TensorFlow input batches, source-identity grouping and path containment. They do not measure archaeological detail preservation, downstream model accuracy or real-world generalization.

Test fixtures use synthetic pixel patterns in temporary directories and are deleted after each test. The checked-in application data remains separate. TensorFlow runtime checks verify a real sample batch; the final browser pass and screenshots are recorded with the test evidence.

## 18. Limitations

- The included collection has two original artifact identities and is insufficient for a reliable three-way split or model evaluation.
- Quality metrics indicate exposure, clipping, blur or edge-density changes but do not recognize artifact semantics.
- Perspective and affine transforms are 2D approximations, not true viewpoints.
- No downstream classifier is trained, so there is no model accuracy result.
- Google Fonts are loaded from an external CDN and need an internet connection.
- Screenshots and browser-based responsive/interaction verification remain to be collected on a working browser.

## 19. Future enhancements

1. Analyze a labeled museum dataset and document its license, categories and photography conditions.
2. Add collection-specific transform presets reviewed by curators.
3. Add a human-review queue for flagged images and feature-preservation checks.
4. Evaluate grouped downstream models on a real dataset without identity leakage.

## 20. Conclusion

ArtifactAugment AI implements a local, traceable workflow for artifact-photo augmentation, dataset organization, image-quality indicators and identity-grouped TensorFlow preparation. Its modular pipeline, retained source images, per-output metadata, persisted stage states and tests make processing inspectable. TensorFlow 2.21.0 runs through the included CPU environment; the small sample collection remains the main limit on evaluation.

## 21. References

1. OpenCV. “Geometric Transformations of Images.” OpenCV Tutorials. [https://docs.opencv.org/4.x/da/d6e/tutorial_py_geometric_transformations.html](https://docs.opencv.org/4.x/da/d6e/tutorial_py_geometric_transformations.html)
2. OpenCV. “Geometric Image Transformations.” OpenCV API reference. [https://docs.opencv.org/4.x/da/d54/group__imgproc__transform.html](https://docs.opencv.org/4.x/da/d54/group__imgproc__transform.html)
3. Albumentations. “HorizontalFlip.” Transformation documentation. [https://albumentations.ai/explore/transform/HorizontalFlip/docs/](https://albumentations.ai/explore/transform/HorizontalFlip/docs/)
4. TensorFlow. “tf.data: Build TensorFlow input pipelines.” [https://www.tensorflow.org/guide/data](https://www.tensorflow.org/guide/data)
5. Pallets Projects. “Flask Quickstart.” [https://flask.palletsprojects.com/en/stable/quickstart/](https://flask.palletsprojects.com/en/stable/quickstart/)

