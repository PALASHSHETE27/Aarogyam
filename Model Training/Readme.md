# 🧠 DeepFit — Model Training Directory

This directory contains all the scripts, notebooks, and visual assets required to **train, visualize, and export** the DeepFit exercise classification model used in the Aarogyam system.

---

## 📁 Directory Overview

Model Training/
│
├── assets/
│   ├── deepfit-pipeline.png          # End-to-end model flow diagram
│   ├── input_norm.png                # Normalization & prediction visualization
│   ├── mediapipe_keypoints.png       # Keypoint mapping of 33 body landmarks
│   └── train-val-loss-acc.png        # Training and validation curves
│
├── utils/
│   ├── data_transforms.py            # Data preprocessing & keypoint normalization
│   ├── dataset.py                    # Dataset loader for training pipeline
│   ├── keras_to_tensorflow.py        # Model export: .h5 → .tflite
│   ├── plotting.py                   # Visualization utilities
│   └── utils.py                      # Helper functions for keypoints & data ops
│
├── 3d_distances.csv                  # Reference file for joint normalization
├── deepfit_integration.py            # Links DeepFit model with backend inference
├── DeepFit_training.ipynb            # Main model training notebook
└── DeepFitClassifier.py              # TensorFlow Lite classifier for live inference



---

## 🧩 **Core Components and Their Roles**

### **1️⃣ assets/**
Contains all visual references used in the documentation and notebooks:
- `deepfit-pipeline.png` — high-level architecture showing the data flow from pose detection → normalization → model classification → output feedback.
- `input_norm.png` — shows how MediaPipe keypoints are normalized to a centered, scale-invariant format.
- `mediapipe_keypoints.png` — visual diagram of the 33 MediaPipe landmarks and the selected subset (18 points) used by DeepFit.
- `train-val-loss-acc.png` — training and validation loss/accuracy curves exported from the training notebook.

🟢 *Keep all of these in the repo — they make your explanation visually clear.*

---

### **2️⃣ utils/**
Contains helper scripts used during model training and export.

#### 🧮 `data_transforms.py`
- Handles **keypoint extraction and normalization** from raw dataset files.  
- Maps MediaPipe’s 33 landmarks into the 18-keypoint structure used by DeepFit.
- Functions typically include:
  - `convert_mediapipe_keypoints_for_model()`
  - `normalize_keypoints()` (centering, scaling by body length)
  - `euclidean_dist()` and geometry helpers.
- Ensures the same preprocessing pipeline is used during both training and inference.

#### 📊 `dataset.py`
- Defines custom dataset loading logic.
- Reads raw pose CSVs or NPZ files from the Kaggle dataset.
- Performs label encoding (e.g., squats, lunges, pushups, curls).
- Splits data into train/validation sets and batches.
- Returns data in NumPy arrays or TensorFlow Dataset format.

#### ⚙️ `keras_to_tensorflow.py`
- Converts trained `.h5` models into `.tflite` format for runtime inference.
- Includes optional quantization modes (`dynamic`, `float16`, etc.).
- CLI-style script — can be run standalone:
  ```bash
  python utils/keras_to_tensorflow.py --input models/deepfit_classifier_v3.h5 --output models/deepfit_classifier_v3.tflite

#### 📈 plotting.py

- Contains functions to generate training visualizations:
- Accuracy/loss curves
- Confusion matrix
- Per-class performance metrics.
- Produces figures saved to /assets/train-val-loss-acc.png.

#### 🧰 utils.py

- Miscellaneous small utilities reused by notebooks:
- CSV parsing
- Label mappings
- Data normalization sanity checks
- Path management

🟢 Together, these files modularize data processing, plotting, and export steps.

---

## 1. `3d_distances.csv`

**Purpose:**  
Reference CSV used for computing average 3D distances or body proportions (useful for normalization or visualization).

**Notes:**  
- Acts as a calibration reference for normalizing real keypoints to a body-scale length.  
- Useful during preprocessing to compute expected limb/torso proportions when deriving the body-length proxy used in `norm_X()`.

---

## 2. `deepfit_integration.py`

**Role:** Bridge between the trained DeepFit model and the live backend.

**Contains:**
- `exercise_logic()` — heuristic-based repetition counting and feedback (angle/pose-based).  
  - Uses joint-angle and distance heuristics to detect rep start/end and to provide text feedback (e.g., "Go Up", "Bad Form").  
- `generate_pose_data()` — streams MediaPipe frames + DeepFit predictions for real-time feedback.  
  - Produces MJPEG-like frames and associated JSON feedback for live UI.  
- Integration helpers for mapping MediaPipe keypoints → model input, smoothing predictions, and generating overlays.

**Why include it in a demo:**  
- Demonstrates how the trained model is used in a real system (FastAPI backend) to produce live feedback and rep counts.  
- Good evidence of end-to-end integration for a guide or demo.

---

## 3. `DeepFit_training.ipynb` (Main training notebook)

**This notebook is the centerpiece — it shows exactly how DeepFit learns to classify exercises.**  
It demonstrates the full model development pipeline:

| Stage | Description |
| ----- | ----------- |
| **Data Loading** | Reads Kaggle dataset (Exercise Recognition by Muhannad Tuameh). |
| **Preprocessing** | Extracts 18 keypoints per frame and builds normalized 36-dim vectors (x1..x18, y1..y18). |
| **Model Building** | Defines the MLP (Dense) architecture with ReLU activations and dropout. |
| **Training** | Uses Adam optimizer, categorical crossentropy, and early stopping. |
| **Evaluation** | Plots training/validation curves and computes accuracy / confusion matrix. |
| **Export** | Saves best model as `.h5` and converts/saves runtime `.tflite`. |

**What to highlight for your guide:**  
- Cells that show how raw dataset rows map into the 36-dim input.  
- The `norm_X` normalization logic with small examples (sanity checks).  
- Model summary (layer shapes) and final metrics / plots (`train-val-loss-acc.png`).  
- How the model is saved and converted to TFLite.

---

## 4. `DeepFitClassifier.py`

**Role:** Runtime inference wrapper for TensorFlow Lite.

**Key functions:**
- `__init__(model_path)` — loads `.tflite` model into a `tf.lite.Interpreter` and allocates tensors.  
- `norm_X(X)` — applies the exact same normalization logic used during training (centering, body-length scaling, masking).  
- `predict(X)` — runs normalized input(s) through TFLite and returns the predicted label (also stores per-class probabilities).  
- `get_results()` — returns probability distribution for the last prediction.

**Why this file is essential:**  
- It guarantees **consistency** between training preprocessing and inference preprocessing.  
- It is the clean interface used by the backend to call the model in production (or in demos).

---

## Workflow Summary (visual)

```
Raw Dataset (Kaggle Exercise Recognition)
    ↓
Preprocessing → utils/data_transforms.py
    ↓
Normalized Keypoints (36 features)
    ↓
Model Training → DeepFit_training.ipynb
    ↓
Model Export → keras_to_tensorflow.py
    ↓
TFLite Model
    ↓
Inference Runtime → DeepFitClassifier.py
    ↓
Integration → deepfit_integration.py
```

## **Dataset Reference**

Dataset: Exercise Recognition
Author: Muhannad Tuameh (Kaggle)
URL: https://www.kaggle.com/datasets/muhannadtuameh/exercise-recognition

Each record represents pose keypoint coordinates for a subject performing an exercise such as squat, lunge, push-up, jumping jack, etc. The DeepFit pipeline uses a selected subset of MediaPipe keypoints, normalizes them by a computed body length, and learns per-frame exercise labels.


# 🧩 Frequently Asked Questions (FAQ) — DeepFit Model

---

## **Q1. What models or architectures were used?**

DeepFit uses a **Multilayer Perceptron (MLP)** — a stack of fully connected Dense layers with **ReLU** activations and **dropout** for regularization.  
It takes **36 normalized pose keypoint features** (18 x-coordinates + 18 y-coordinates) as input and outputs exercise labels via a **softmax** layer.

---

## **Q2. Why not CNN or LSTM?**

The dataset provides **2D skeletal keypoints** per frame — no raw image data.  
CNNs are designed for spatial patterns in pixel data, while DeepFit only needs positional patterns of keypoints.  
For temporal motion analysis (rep counting, sequence tracking), heuristic smoothing and `exercise_logic()` were sufficient.  
Future versions may explore **LSTMs** or **Temporal CNNs** for sequence-level recognition.

---

## **Q3. How was the model trained?**

- **Dataset:** [Exercise Recognition by Muhannad Tuameh (Kaggle)](https://www.kaggle.com/datasets/muhannadtuameh/exercise-recognition)  
- **Preprocessing:** Extracted 18 pose keypoints and normalized them to body-relative coordinates (36 features).  
- **Split:** 80% training / 20% validation.  
- **Optimizer:** Adam  
- **Loss:** Categorical Crossentropy  
- **Metrics:** Accuracy  
- **Regularization:** Dropout (0.2–0.4) and EarlyStopping  
- **Artifacts:** Saved `.h5` model via `ModelCheckpoint` and converted to `.tflite` for lightweight inference.

---

## **Q4. How are the keypoints normalized?**

1. Compute **body length** from reference distances (shoulders, hips, knees).  
2. Compute **center of gravity** (average of valid points).  
3. Subtract center from all coordinates (achieves translation invariance).  
4. Divide by body length (achieves scale invariance).  
5. Flatten `[x1..x18, y1..y18]` → 36-dim vector.  
6. Mask missing values with zeros.

The same normalization pipeline is implemented in both `DeepFit_training.ipynb` and `DeepFitClassifier.py`.

---

## **Q5. What functions are key in `DeepFitClassifier.py`?**

| Function | Description |
|-----------|--------------|
| `__init__(model_path)` | Loads the `.tflite` model into a TensorFlow Lite interpreter. |
| `norm_X(X)` | Normalizes keypoints using centering and body-length scaling. |
| `predict(X)` | Runs inference and returns the predicted label. |
| `get_results()` | Returns per-class probabilities. |

---

## **Q6. How is the trained model integrated with the backend?**

Integration occurs through **`deepfit_integration.py`**:
- MediaPipe detects 33 keypoints per frame.  
- These are mapped to 18 keypoints required by DeepFit.  
- The normalized input is passed to `DeepFitClassifier.predict()`.  
- A smoothing buffer stabilizes frame-level predictions.  
- `exercise_logic()` uses joint angles and distances to count repetitions and provide text feedback.

---

## **Q7. What exercises can the model detect?**

The classes depend on the dataset but typically include:
- Squats  
- Push-ups  
- Lunges  
- Bicep Curls  
- Jumping Jacks  
- Shoulder Press  
- Sit-ups  
- Side Bends  
- Deadlifts  
- Planks  

---

## **Q8. What outputs does the model produce?**

For each processed frame:
- **Predicted exercise label** (e.g., “Squat”)  
- **Confidence probabilities** (float values for all classes)  
- **Angles / distances** (used by heuristics)  
- **JSON feedback** and **video overlays** for live visual output

---

## **Q9. What does converting to TFLite achieve?**

- Converts the `.h5` model into a compact `.tflite` file (~90–95% smaller).  
- Enables inference on CPUs, edge devices, and mobile hardware.  
- Maintains parity with the Keras-trained model.  
- Used directly in the **FastAPI backend** for real-time processing.

---

## **Q10. How can I retrain or extend the model?**

1. Download a similar pose dataset or record new exercise data.  
2. Update class labels in your notebook.  
3. Modify the last Dense layer to match the number of new classes.  
4. Run the full training in `DeepFit_training.ipynb`.  
5. Export `.h5` and convert to `.tflite`.  
6. Replace the model path in `DeepFitClassifier.py` and redeploy.

---

## **Q11. How do I execute the notebook for retraining?**

```bash
# Clone and navigate
git clone <repo-url>
cd "Model Training"

# Create environment
python -m venv .venv
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Run notebook
jupyter notebook DeepFit_training.ipynb
```

---