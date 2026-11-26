# 🏛️ ArtifactAugment AI – Museum Artifact Image Augmenter

**Preserving Heritage Through AI-Powered Image Augmentation**

ArtifactAugment AI is an AI-powered Museum Artifact Image Augmentation System developed using Python, Flask, OpenCV, Albumentations, and TensorFlow. The platform helps museums, researchers, and developers generate diverse artifact image datasets through controlled lighting adjustments, geometric transformations, and structured dataset preparation.

---

## 📌 1. Project Overview

ArtifactAugment AI is designed to improve the quality, diversity, and usability of museum artifact image datasets.

The system provides a web-based interface where users can upload original artifact images, apply different augmentation techniques, validate generated images, manage datasets, and prepare data for machine learning workflows.

The project combines computer vision, image processing, and machine learning technologies to support digital museum preservation and research.

## 🎯 2. Problem Statement

Museums and cultural heritage institutions maintain valuable collections of historical artifacts. Digitizing these artifacts is essential for preservation, research, documentation, and accessibility.

However, developing reliable computer vision systems requires large and diverse image datasets.

Traditional artifact image datasets face several challenges:

- Limited availability of artifact images.
- Different lighting conditions affecting image quality.
- Limited viewing angles and perspectives.
- Imbalanced image datasets.
- Time-consuming manual image augmentation.
- Difficulty organizing and preparing datasets for machine learning.

### Proposed Solution

ArtifactAugment AI addresses these challenges through an intelligent image augmentation platform that provides controlled lighting transformations, geometric augmentation, image validation, dataset management, and TensorFlow-compatible dataset preparation.

The system helps generate diverse image variations while maintaining important visual characteristics of museum artifacts.

---

## 🎯 3. Project Objectives

- Develop an AI-powered museum artifact image augmentation platform.
- Apply realistic lighting transformations.
- Generate geometric and viewing-angle variations.
- Improve image dataset diversity.
- Organize original and augmented images.
- Validate generated images.
- Prepare datasets for machine learning workflows.
- Integrate TensorFlow dataset preparation.
- Provide a user-friendly Flask web application.

---

## ✨ 4. Key Features

### Image Augmentation
- Upload original museum artifact images.
- Generate multiple image variations.
- Apply controlled transformations.
- Preserve important visual characteristics.

### Lighting Transformations
- Brightness adjustment.
- Contrast modification.
- Lighting variations.
- Controlled illumination changes.

### Geometric Transformations
- Image rotation.
- Horizontal and vertical flipping.
- Image resizing.
- Geometric variations.
- Viewing-angle-inspired transformations.

### Dataset Management
- Store original images.
- Organize augmented images.
- Maintain dataset manifests.
- Manage artifact categories.
- Prepare structured datasets.

### Image Validation
- Validate generated images.
- Check augmentation outputs.
- Maintain structured dataset information.

### TensorFlow Integration
- Dataset loading.
- Training dataset preparation.
- Validation dataset preparation.
- Testing dataset preparation.
- Dataset splitting for machine learning workflows.

### Web Interface
- Flask-based application.
- Interactive user interface.
- Image upload and processing.
- Dataset management interface.

---

## 🛠️ 5. Technologies Used

| Technology | Purpose |
|---|---|
| Python | Backend programming |
| Flask | Web application framework |
| OpenCV | Image processing and computer vision |
| Albumentations | Image augmentation |
| TensorFlow | Machine learning dataset integration |
| SQLite | Database management |
| NumPy | Numerical operations |
| HTML5 | Frontend structure |
| CSS3 | Interface styling |
| JavaScript | Frontend interactions |
| Pytest | Automated testing |

---

## 🏗️ 6. System Architecture

The project follows a modular architecture consisting of:

1. Frontend Layer – HTML, CSS, and JavaScript.
2. Application Layer – Flask application and routes.
3. Augmentation Layer – Lighting and geometric transformations.
4. Validation Layer – Image validation and quality checks.
5. Database Layer – SQLite database management.
6. Dataset Layer – Original, augmented, and prepared images.
7. TensorFlow Integration Layer – Dataset loading and splitting.

### System Workflow

```text
             USER
               |
               v
       FLASK WEB INTERFACE
               |
               v
          IMAGE UPLOAD
               |
               v
      IMAGE PROCESSING PIPELINE
               |
       +-------+-------+
       |               |
       v               v
  LIGHTING         GEOMETRIC
 TRANSFORMATIONS  TRANSFORMATIONS
       |               |
       +-------+-------+
               |
               v
       IMAGE VALIDATION
               |
               v
      AUGMENTED IMAGE STORAGE
               |
               v
        DATASET MANAGEMENT
               |
               v
      TENSORFLOW INTEGRATION
               |
               v
       TRAIN / VALIDATION / TEST
               |
               v
        PREPARED DATASET
```

---

## 📂 7. Project Structure

```text
ArtifactAugment-AI/
│
├── README.md
│
└── ArtifactAugmentAI/
    ├── app.py
    ├── config.py
    ├── database.py
    ├── requirements.txt
    │
    ├── augmentation/
    │   ├── __init__.py
    │   ├── lighting.py
    │   ├── geometric.py
    │   ├── pipeline.py
    │   └── validation.py
    │
    ├── dataset/
    │   ├── original/
    │   ├── augmented/
    │   ├── prepared/
    │   ├── manifest.csv
    │   └── artifactaugment.db
    │
    ├── tensorflow_integration/
    │   ├── __init__.py
    │   ├── dataset_loader.py
    │   └── dataset_split.py
    │
    ├── templates/
    │   ├── base.html
    │   ├── index.html
    │   ├── about.html
    │   ├── augment.html
    │   ├── dataset.html
    │   ├── pipeline.html
    │   └── tensorflow.html
    │
    ├── static/
    │   ├── css/
    │   ├── js/
    │   └── images/
    │
    ├── docs/
    │   ├── ARCHITECTURE.md
    │   ├── DEMONSTRATION.md
    │   └── PROJECT_REPORT.md
    │
    ├── reports/
    │   ├── FINAL_COMPLETION_REPORT.md
    │   └── TEST_REPORT.md
    │
    └── tests/
        ├── conftest.py
        ├── test_augmentation.py
        ├── test_dataset.py
        └── test_routes.py
```

---

## ⚙️ 8. Installation and Setup

### Prerequisites

- Python 3.11
- pip
- Git
- Modern web browser

### Step 1: Clone Repository

```bash
git clone https://github.com/ap24110010730/ArtifactAugment-AI.git
```

### Step 2: Navigate to Project Folder

```bash
cd ArtifactAugment-AI/ArtifactAugmentAI
```

### Step 3: Create Virtual Environment

```bash
python -m venv venv
```

### Step 4: Activate Virtual Environment

**Windows:**

```bash
venv\Scripts\activate
```

**macOS / Linux:**

```bash
source venv/bin/activate
```

### Step 5: Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 6: Run Application

```bash
python app.py
```

### Step 7: Open in Browser

```text
http://127.0.0.1:5000
```

The application should now be running locally.

---

## 🧪 9. Testing

The project includes automated testing using Pytest.

Run all tests:

```bash
pytest
```

Run tests with detailed output:

```bash
pytest -v
```

### Testing Modules

| Test File | Testing Area |
|---|---|
| test_augmentation.py | Image augmentation |
| test_dataset.py | Dataset management |
| test_routes.py | Flask application routes |
| conftest.py | Test configuration |

---

## 📊 10. Expected Outcomes

- Generation of diverse museum artifact images.
- Controlled lighting and geometric variations.
- Organized original and augmented datasets.
- Validated image processing outputs.
- Structured machine learning datasets.
- An accessible web-based augmentation platform.

---

## 🌍 11. Applications

1. Museum digitization.
2. Cultural heritage preservation.
3. Historical artifact documentation.
4. Computer vision research.
5. Machine learning dataset generation.
6. Educational and academic research.
7. Digital museum archives.

---

## 👥 12. Team Members

| S.No | Name | Role |
|---|---|---|
| 1 | Sai Subash Raja Kosaraju | Project Leader |
| 2 | Khushwanth Medarametla | Team Member |
| 3 | Shreyank Gautam Madhyanapu | Team Member |
| 4 | Venu Madhav Kodipalli | Team Member |

---

## 🚀 13. Future Enhancements

- Advanced deep learning-based image augmentation.
- More realistic 3D viewing-angle transformations.
- Automatic museum artifact classification.
- Advanced artifact recognition models.
- Cloud-based deployment.
- Support for larger museum datasets.
- Enhanced analytics and reporting.
- Integration with digital museum archives.

---

## 🎥 14. Project Demonstration

**Project Demonstration Video:** Add Google Drive video link here.

The demonstration showcases the application interface, image augmentation workflow, dataset management, and overall project functionality.

---

## 📚 15. Documentation

Additional project documentation is available in the repository:

- System Architecture
- Project Report
- Demonstration Documentation
- Evaluation Mapping
- Final Completion Report
- Test Report

---

## 🤝 16. Contribution

Contributions and suggestions are welcome.

1. Fork this repository.
2. Create a new branch.
3. Make your changes.
4. Test your modifications.
5. Submit a pull request.

---

## 📜 17. License

This project is developed for academic and educational purposes.

---

## ❤️ Acknowledgement

We sincerely thank our faculty, mentors, and everyone who supported the development of this project.

**ArtifactAugment AI – Preserving History Through Intelligent Image Augmentation.**

⭐ If you find this project interesting, consider giving the repository a star!
