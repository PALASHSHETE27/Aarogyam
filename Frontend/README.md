# 💻 Frontend — Aarogyam (Exercise Classifier)

---

## 🧩 Project Overview

The **Frontend of Aarogyam** provides an intuitive and responsive web interface for **AI-powered exercise classification and analysis**.  
It interacts with the **FastAPI backend** to support:

- 🎥 **Real-time live camera streaming** (pose-based exercise detection)
- 📤 **Video uploads** for AI-based analysis, rep counting, and feedback
- 📊 **Visualization of progress, feedback, and workout summaries**

Built with **React + TypeScript** using **Vite** for fast builds and **TailwindCSS + shadcn/ui** for modern styling, it ensures smooth, real-time interactivity for fitness tracking.

---

## 🧠 Core Features

- ✅ Live video stream integration with backend `/live-feed/stream` endpoint  
- ✅ Real-time rep counting and feedback visualization  
- ✅ Upload any workout video (MP4, MOV, AVI) for automated analysis  
- ✅ Dynamic progress bar and AI-based posture feedback  
- ✅ API-driven interaction with backend (`process-video`, `live-feedback`)  
- ✅ Responsive layout with gradient UI and animations  
- ✅ Toast notifications and status messages using `sonner`

---

## 🧰 Technologies Used

- ⚛️ **React 18 + TypeScript**
- ⚡ **Vite** — fast build and dev server
- 🎨 **TailwindCSS** — utility-first styling
- 🧱 **shadcn/ui** — modern reusable UI components
- 🔔 **Sonner** — toast notifications
- 🧭 **Lucide-react** — vector icons
- 🧠 **Custom hooks, contexts, and services** — modular architecture
- 🌐 **REST API integration** with FastAPI backend

---

## 🧱 Key Pages & Modules

### 🎥 `Live.tsx` — Real-time AI Exercise Session

**Purpose:**  
Implements the **live webcam-based exercise classification** system using backend streaming.  
It connects to the `/live-feed/stream` endpoint, parses MJPEG frames in real-time, and renders them onto a `<canvas>` element.

**Key Features:**

- Fetches MJPEG byte stream and decodes frames manually  
- Displays video output in `<canvas>`  
- Polls `/live-feedback/` periodically to get feedback, count, and workout info  
- Provides start/stop controls for the session  
- Uses `AbortController` to safely cancel live sessions  
- Integrates toasts (`sonner`) for all user actions  

**UI Components Used:**  
- `Navbar`  
- `Card`, `Button` (from shadcn/ui)  
- Icons: `Video`, `Square`, `Activity`  

**State Variables:**  
- `isActive`, `count`, `exercise`, `feedback`  
- `controllerRef`, `canvasRef`, `readerRef`  
- `streamClosedRef`, `frameBlobUrlRef`  

**Flow:**  
1. `startSession()` → starts MJPEG stream  
2. `runLiveClassification()` → reads bytes & renders frames  
3. Poll `/live-feedback/` → update UI in real-time  
4. `stopSession()` → stops backend generator, clears stream  

**Highlights:**  
- Fully manual MJPEG parsing logic (reads 0xFFD8 → 0xFFD9 byte markers)  
- Maintains aspect ratio and prevents memory leaks with Blob URL revokes  
- Dynamic feedback and animation-driven UI transitions  

---

### 📤 `Upload.tsx` — Upload and Analyze Exercise Video

**Purpose:**  
Allows users to **upload workout videos** (MP4, MOV, AVI), sends them to backend `/process-video/`, and displays analyzed results.

**Key Features:**  
- Drag-and-drop or click-to-upload UI  
- Live upload progress bar  
- Calls `processVideo()` from `services/api.ts` with real-time progress tracking  
- Displays returned analysis:  
  - Exercise name  
  - Total repetitions  
  - Frame count  
  - Posture feedback  
- Inline video preview + processed video viewer  
- Supports download of processed video with overlays  

**UI Flow:**  
1. Drag/drop or browse file  
2. Validate file type  
3. Upload via `processVideo()`  
4. Display summary results and video links  
5. Allow re-upload/reset  

**Components Used:**  
- `Navbar`, `Card`, `Button`  
- Icons: `Upload`, `Play`, `Download`, `X`, `Loader2`  
- Animated gradient UI with Tailwind transitions  

**Example Response Structure:**
```json
{
  "summary": {
    "total_reps": 10,
    "last_feedback": "Good posture maintained",
    "frames_processed": 420
  },
  "view_url": "http://127.0.0.1:8081/view-video/output.mp4",
  "download_url": "http://127.0.0.1:8081/download-video/output.mp4",
  "exercise": "Squat"
}
```

**Highlights:**  
- Modern drag-drop file handling  
- Progress-based upload UX  
- Error handling + Toast notifications  
- Inline results visualization with beautiful cards and gradients  

---

### 🌐 `services/api.ts` — API Integration Layer

**Purpose:**  
Centralized API client for backend communication. Handles video uploads and automatically detects backend URL.

**Main Functions:**  

**🔍 getBackendBase()**  
Determines backend base URL dynamically:  
- Prefers `NEXT_PUBLIC_API_URL` from environment  
- Checks `window.__NEXT_PUBLIC_API_URL`  
- Falls back to `http://127.0.0.1:8081`  

**🚀 processVideo(file, onProgress?)**  
Uploads video file to `/process-video/` endpoint with progress tracking.  

**Implementation Details:**  
- Uses `XMLHttpRequest` for precise progress tracking  
- Returns parsed JSON response  
- Detects invalid responses and network errors  

---

## 🧩 How Frontend & Backend Communicate

| Frontend Action | Backend Endpoint | Purpose |
|------------------|------------------|----------|
| Start Live Session | `/live-feed/stream` | Streams real-time MJPEG frames |
| Stop Live Session | `/live-feed/stop` | Ends active generator |
| Fetch Live Feedback | `/live-feedback/` | Gets JSON feedback and counts |
| Upload Video | `/process-video/` | Uploads file for analysis |
| View Processed Video | `/view-video/{file}` | Streams analyzed output |
| Download Video | `/download-video/{file}` | Downloads processed MP4 |

---

## ⚙️ Running the Frontend

### 1️⃣ Install Dependencies
```bash
npm install
```

### 2️⃣ Start Development Server
```bash
npm run dev
```
Default URL: [http://localhost:8080](http://localhost:8080)

> Ensure your backend (FastAPI) runs on port 8081 and has CORS enabled.

### 3️⃣ Build for Production
```bash
npm run build
```

---

## 💡 Environment Configuration

Create a `.env` file in your frontend root:
```
NEXT_PUBLIC_API_URL=http://127.0.0.1:8081
```

This ensures all API calls target the correct backend.

---

## 🎨 UI & Design

- Gradient background transitions  
- Glassmorphism cards and buttons  
- Responsive grid layout  
- Smooth fade/slide animations  
- Real-time progress feedback with glow effects  

---

## 🚀 Future Improvements

- WebSocket-based real-time feedback (reduce polling delay)  
- User authentication & workout history dashboard  
- Cross-device video uploads (mobile camera input)  
- Integration with fitness APIs / wearables  
- PWA support for offline AI feedback  

---

## 🪪 License & Credits

- **License:** (Add your preferred license, e.g., MIT)  
- **Frameworks:** React, Vite, TypeScript, TailwindCSS, shadcn/ui  
- **Libraries:** Lucide-react, Sonner, Axios/XMLHttpRequest  
- **Backend Integration:** FastAPI (Aarogyam Backend)
