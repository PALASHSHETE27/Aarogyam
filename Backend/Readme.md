# 🧠 Backend — Aarogyam (Exercise Classifier)

---

## 📄 Brief Project Summary

This backend implements **real-time and offline exercise classification** using **pose estimation + a lightweight pose classifier**.

A webcam or uploaded video is passed through **MediaPipe** (pose detection) to extract 2D keypoints.  
Those keypoints are **normalized** and fed into a pre-trained **TensorFlow model** (`.h5` / `.tflite`) called **DeepFit**,  
which predicts one of **10 exercise classes** *(squats, lunges, bicep_curls, etc.)*.

Heuristics then compute **angles, distances, smooth predictions, count reps**, and generate **visual overlays and feedback**.  
The service exposes a **FastAPI HTTP API** to:  

- Stream live pose frames  
- Return live feedback  
- Process uploaded videos  
- Serve processed outputs  

---

## ⚙️ How It Works — End-to-End (High Level)

1. **Input** — Webcam (live) or uploaded video file (`.mp4`, `.mov`, `.avi`)
2. **Pose Detection** — MediaPipe Pose extracts ~33 landmarks per frame.
3. **Mapping & Preprocessing** — Selected MediaPipe keypoints are mapped to a fixed 18-keypoint format, then normalized (centering by centroid and scaling by estimated body length) exactly as implemented in `DeepFitClassifier.norm_X`.
4. **Classification** — Normalized 36-dim vector (18 x, then 18 y) is passed to a TensorFlow model (TFLite at runtime) via `DeepFitClassifier.predict()` which returns the exercise label.
5. **Smoothing & Heuristics** — A short smoothing window (deque) stabilizes predictions. `exercise_logic()` computes angles, percent completion, and counts reps via simple heuristic thresholds per exercise.
6. **Outputs** — Visual overlays on video frames + numeric feedback (rep count, percent, text feedback).  
   - For uploaded videos, frames are written to a temporary AVI and compressed to MP4 using **FFmpeg** (via `imageio_ffmpeg`).  
   - For live camera, the backend streams multipart JPEG frames to the frontend and provides a separate endpoint for JSON feedback.

---

## 🧰 Technologies & Models Used

- **Python 3.x** (recommended ≥3.8)  
- **FastAPI** — HTTP API + streaming endpoints  
- **Uvicorn** — ASGI server (used to run the app)  
- **OpenCV (cv2)** — frame capture, drawing overlays, video I/O  
- **MediaPipe** — pose landmark detection  
- **TensorFlow / TensorFlow Lite** — models stored as `.h5` (training) and `.tflite` (runtime)  
- **NumPy** — numeric computations & vectorized preprocessing  
- **imageio-ffmpeg / ffmpeg** — video conversion (AVI → MP4)  
- **matplotlib** — debugging/plotting (not critical for runtime)  
- **threading, deque, collections** — concurrency primitives & smoothing buffers  

---

## 🧮 Model Architecture

The runtime model input is a **36-dimensional vector** (18 x-coordinates followed by 18 y-coordinates) produced by `norm_X()`.  
This strongly indicates a **fully-connected (MLP / dense) classifier**, trained on normalized skeleton keypoints rather than a spatial CNN.

**Stored Artifacts:**
- `Aarogyam_Model/models/deepfit_classifier_v3.h5` (Keras)
- `Aarogyam_Model/models/deepfit_classifier_v3.tflite` (TFLite runtime model)

✅ *If you want an explicit CNN/LSTM/temporal model, that would be a future extension — the current pipeline is a per-frame MLP classifier with heuristic temporal smoothing.*

---

## 📂 Repository Layout (Backend)

> Path referenced: `Backend/Aarogyam_Model/` plus top-level `Api` directory.  
> Each file below has a summary of its responsibilities and key functions.

---

### 🧩 Aarogyam_Model/deepfit_integration.py

**Role:**  
Glue logic that connects MediaPipe pose detection → keypoint mapping → classifier → exercise heuristics → UI overlays and streaming/video processing.

**Main Parts / Functions**
- `set_pose_parameters()` — returns MediaPipe pose constructor params.
- `get_pose()`, `get_position()` — draw landmarks and extract pixel coordinates from MediaPipe results.
- `safe_get()`, `get_angle()` — safe coordinate fetching and angle computation (degrees).
- `euclidean()` — safe Euclidean distance between two points.
- `convert_mediapipe_keypoints_for_model()` — maps MediaPipe indices to the 18 keypoints expected by DeepFit and flattens into a 36-dim vector.

**Video & Camera Setup**
- `set_video_feed_variables()` — initializes `cv2.VideoCapture`, classifier (`DeepFitClassifier`), smoothing deque, and local counters.

**UI Helpers**
- `draw_percentage_progress_bar()`, `display_rep_count()`, `show_workout_feedback()`, `display_workout_stats()` — overlay helper functions.

**Exercise Logic**
- `exercise_logic()` — per-exercise heuristics computing feedback, count, direction (up/down), percent, progress bar position.
- `check_initial_form()` — ensures counting starts only when in the correct initial pose.

**Processing Pipelines**
- `run_exercise_classification()` — single-frame processing pipeline (MediaPipe → Classifier → Feedback).
- `run_live_classification()` — live webcam loop (desktop mode).
- `generate_pose_data()` — generator yielding dicts per frame (`frame`, `feedback`, `count`, `workout`, `percent`) for API streaming.
- `process_uploaded_video()` — processes uploaded videos frame-by-frame, saves intermediate AVI, compresses to MP4 with FFmpeg, and returns results summary.

**Notes:**
- Uses `lm_dict` to reorder MediaPipe keypoints into 18-point format expected by classifier.  
- High CPU load due to per-frame MediaPipe + OpenCV processing.

---

### 🧠 Aarogyam_Model/DeepFitClassifier.py

**Role:**  
Wrapper around TensorFlow Lite interpreter that handles inference and input normalization.

**Key Functions**
- `norm_X(X)` — normalizes skeleton keypoints:
  - Computes head, torso, and leg lengths via Euclidean distances  
  - Computes center of gravity  
  - Normalizes coordinates relative to body length  
- `euclidean_dist(a, b)` — computes safe Euclidean distance ignoring zeroed points  
- `DeepFitClassifier.__init__()` — loads `.tflite` model via `tf.lite.Interpreter`  
- `DeepFitClassifier.predict()` — preprocesses `X`, runs inference, returns predicted label  
- `get_results()` — returns probability dictionary of all labels  

**Model Artifact:**  
Uses `Aarogyam_Model/models/deepfit_classifier_v3.tflite` (runtime), `.h5` (training artifact).

---

### 🧾 Aarogyam_Model/utils.py

**Role:**  
Small supporting utilities for file loading, CSV parsing, and CLI argument parsing (mainly for dataset experiments).

**Functions**
- `load_modality(filepath)` — loads modality from `.npy` file.
- `load_labels(filepath)` — reads CSV `[start, end, reps, activity]`.
- `get_subset(data, start, end)` — extracts subset of data frames.
- `parse_args()` — argument parser for model training/evaluation.

---

### 🎥 Api/utils/live_feed.py

**Role:**  
FastAPI helper that wraps `generate_pose_data()` into a live MJPEG `StreamingResponse` and manages global feedback state.

**Key Functions**
- `start_live_feed_api()` — starts a live stream session.
- `_stream_frames()` — internal generator streaming frames and updating feedback state.
- `get_live_feedback()` — returns current JSON feedback snapshot.
- `stop_live_feed_api()` — gracefully stops live session.

**Notes:**  
Streams MJPEG frames as `multipart/x-mixed-replace; boundary=frame`, suitable for `<img>` or `<video>` elements.

---

### 📼 Api/utils/video_processor.py

**Role:**  
Thin FastAPI wrapper for `deepfit_integration.process_uploaded_video()`.

**Function**
- `process_uploaded_video_api(video_path)` — runs core processing and validates output existence.

---

### 🚀 Api/main.py

**Role:**  
FastAPI app exposing all backend endpoints — health, video processing, viewing/downloading, and live streaming/feedback.

**Endpoints**

| Method | Endpoint | Description |
|---------|-----------|-------------|
| `GET` | `/` | Health check |
| `POST` | `/process-video/` | Upload and process video (returns summary + URLs) |
| `GET` | `/view-video/{filename}` | Stream processed video (supports `Range` for seek) |
| `GET` | `/download-video/{filename}` | Download processed video |
| `GET` | `/live-feed/stream` | Start MJPEG live stream |
| `GET` | `/live-feed/stop` | Stop live stream |
| `GET` | `/live-feedback/` | Get current feedback JSON |

---

### ⚙️ Startup Configuration

- Ensures `uploads/` and `outputs/` directories exist.  
- Enables CORS for allowed origins:  
  - `http://localhost:8080`  
  - `http://localhost:3000`  
  - `https://aarogyam-seven.vercel.app`  

---

### 🧩 Run Locally

```bash
uvicorn Api.main:app --host 0.0.0.0 --port 8081 --reload
# or
python Api/main.py
```

---

### 🧪 Example API Usage

**▶️ Upload and Process a Video**
```bash
curl -X POST "http://localhost:8081/process-video/" -F "file=@/path/to/video.mp4"
```

**📡 Start Live MJPEG Stream**
```
http://localhost:8081/live-feed/stream
```

**📊 Get Live Feedback (JSON)**
```
GET http://localhost:8081/live-feedback/
```

**🎬 View Processed Video**
```
GET http://localhost:8081/view-video/processed_output.mp4
```

**💾 Download Processed Video**
```
GET http://localhost:8081/download-video/processed_output.mp4
```

---

## ⚡ Installation & Quick Start

### 1️⃣ Create Virtual Environment
```bash
python -m venv .venv
# Activate environment
# macOS/Linux
source .venv/bin/activate
# Windows
venv\Scripts\activate
```

### 2️⃣ Install Requirements
Create a `requirements.txt` with:
```
fastapi
uvicorn[standard]
opencv-python
mediapipe
numpy
tensorflow==2.*
imageio-ffmpeg
python-multipart
```
Then install:
```bash
pip install -r requirements.txt
```

### 3️⃣ Run the API
```bash
uvicorn Api.main:app --host 0.0.0.0 --port 8081 --reload
# or
python Api/main.py
```

💡 **Note:** If you only need TFLite runtime, install `tensorflow-lite` or `tflite-runtime` for lightweight inference.

---

### ⚙️ Configuration Notes & Runtime Considerations

- **Model Paths:** `Aarogyam_Model/models/deepfit_classifier_v3.tflite` must exist; update path if moved.  
- **Performance:** MediaPipe + OpenCV are CPU-intensive. For better throughput, reduce frame size or use GPU acceleration.  
- **FFmpeg:** Ensure available on system (used by imageio_ffmpeg for MP4 conversion).  
- **Single-Person Assumption:** The pipeline assumes one visible person. Extend keypoint selection for multi-person support if needed.  
- **Concurrency:** Global state (live feed) is thread-protected but single-session. For multiple clients, refactor session handling.  

---

### 🪪 License & Credits

- **License:** (Add your preferred license, e.g., MIT)  
- **Libraries:** MediaPipe, TensorFlow, OpenCV, FastAPI, and others — used under their respective licenses.
