
# 🧠 Aarogyam — AI Exercise Classifier

Aarogyam is a real-time and offline exercise classification system powered by pose estimation and deep learning.
It detects user exercises (like squats, lunges, bicep curls, etc.) from webcam streams or uploaded videos using
a lightweight neural network trained on the *Exercise Recognition Dataset (Kaggle)*. It provides rep counting,
posture feedback, and visual overlays in real time through a FastAPI backend and React frontend.

---

## 🚀 How to Start Aarogyam

Follow these steps to run both **backend (FastAPI)** and **frontend (Next.js)** components locally.

---

### 🧩 Prerequisites
Ensure you have:
- **Python ≥ 3.8**
- **Node.js ≥ 18**
- **npm** or **yarn**
- **FFmpeg** (for video compression)
- **Virtual environment** (recommended)

---

### ⚙️ 1️⃣ Setup Backend (Model + API)

#### 🧰 Create and Activate Virtual Environment
```bash
# Create virtual environment
python -m venv myenv
```

#### 🖥️ Activate Environment
**Mac / Linux:**
```bash
source myenv/bin/activate
```

**Windows (PowerShell):**
```bash
myenv\Scripts\activate
```

---

#### 📦 Install Dependencies
Inside the backend directory (contains `requirements.txt`):
```bash
pip install -r requirements.txt
```

---

#### 🧠 Run the Model / API

**Navigate to Backend directory first**
```bash
cd Backend
```

**To run only the DeepFit model (for testing):**
```bash
python -m Aarogyam_Model.deepfit_integration
```

**To run the full FastAPI backend:**
```bash
uvicorn Api.main:app --host 0.0.0.0 --port 8081 --reload
```

Access endpoints:
- API Docs → [http://localhost:8081/docs](http://localhost:8081/docs)
- Upload Video → `POST /process-video/`
- Live Stream → [http://localhost:8081/live-feed/stream](http://localhost:8081/live-feed/stream)

---

### 🌐 2️⃣ Setup Frontend (Next.js)

Open a **new terminal** for frontend:
```bash
cd frontend
npm install
npm run dev
```

This will start the development server at:
```
http://localhost:3000
```

Ensure CORS in backend allows these origins:
- `http://localhost:3000`
- `http://localhost:8080`
- `https://aarogyam.vercel.app`

---

### 🌍 Deployment Links

| Component | URL |
|------------|-----|
| **Frontend** | [https://aarogyam-seven.vercel.app](https://aarogyam-seven.vercel.app) |
| **Backend (API)** | [https://aarogyam-backend.onrender.com](https://aarogyam-backend.onrender.com) |

---

### ✅ Quick Recap

| Terminal | Command | Description |
|-----------|----------|-------------|
| **#1 (Backend)** | `uvicorn Api.main:app --host 0.0.0.0 --port 8081 --reload` | Starts FastAPI backend |
| **#2 (Frontend)** | `npm run dev` | Starts Next.js frontend |

---

..