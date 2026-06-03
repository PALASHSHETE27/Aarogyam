from fastapi import FastAPI, UploadFile, File, Request, HTTPException
from fastapi.responses import JSONResponse, FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
import shutil
import os
import mimetypes

from Api.utils.video_processor import process_uploaded_video_api
from Api.utils.live_feed import (
    start_live_feed_api,
    stop_live_feed_api,
    get_live_feedback,
)

# ----------------------------------------------------------
# ✅ Initialize FastAPI App
# ----------------------------------------------------------
app = FastAPI(
    title="Aarogyam Exercise Classifier API",
    description="DeepFit Integration for Live and Uploaded Exercise Classification",
    version="2.2.0"
)

# ----------------------------------------------------------
# ✅ Enable CORS
# ----------------------------------------------------------

ALLOWED_ORIGINS = [
    "http://localhost:8080",                   
    "http://localhost:3000",                   
    "https://aarogyam-seven.vercel.app",        
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,   
    allow_credentials=False,      
    allow_methods=["*"],
    allow_headers=["*"],
)

# ----------------------------------------------------------
# ✅ Ensure directories exist
# ----------------------------------------------------------
UPLOAD_DIR = "uploads"
OUTPUT_DIR = "outputs"
os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(OUTPUT_DIR, exist_ok=True)

# ----------------------------------------------------------
# ✅ Serve outputs statically
# ----------------------------------------------------------
app.mount("/outputs", StaticFiles(directory=OUTPUT_DIR), name="outputs")

# ----------------------------------------------------------
# ✅ Health Check
# ----------------------------------------------------------
@app.get("/")
def root():
    return {"message": "✅ Aarogyam Exercise Classifier API is running!"}


# ----------------------------------------------------------
# ✅ Process Uploaded Video
# ----------------------------------------------------------
@app.post("/process-video/")
async def process_video(request: Request, file: UploadFile = File(...)):
    valid_extensions = [".mp4", ".mov", ".avi"]
    _, ext = os.path.splitext(file.filename)
    if ext.lower() not in valid_extensions:
        raise HTTPException(status_code=400, detail="Unsupported format. Use MP4, MOV, or AVI.")

    input_path = os.path.join(UPLOAD_DIR, file.filename)
    # log arrival
    print(f"⤴️ Received upload: {file.filename} (content-type={file.content_type})")

    try:
        with open(input_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
    except Exception as e:
        print("⚠️ Failed to save uploaded file:", e)
        raise HTTPException(status_code=500, detail="Failed to save uploaded file.")

    # log saved file size
    try:
        size = os.path.getsize(input_path)
        print(f"📁 Saved to {input_path} ({size} bytes)")
    except Exception:
        pass

    # now call your processing function (it may take time)
    result = process_uploaded_video_api(input_path)
 # ---------- INSERT: ensure canonical "exercise" string in API response ----------
    model_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "Aarogyam_Model", "models"))
    classes_path = os.path.join(model_dir, "classes.txt")
    classes = None
    if os.path.exists(classes_path):
        try:
            with open(classes_path, "r", encoding="utf-8") as f:
                classes = [line.strip() for line in f if line.strip()]
            print("Loaded classes for mapping:", classes)
        except Exception as e:
            print("⚠️ Failed to load classes.txt:", e)
            classes = None

    # try common keys for the predicted label
    pred = result.get("predicted_exercise") or result.get("exercise") or None

    # if the backend returned an index (string or int), map to class name
    try:
        if pred is not None and classes and str(pred).isdigit():
            idx = int(pred)
            pred = classes[idx] if 0 <= idx < len(classes) else str(pred)
    except Exception:
        pred = str(pred) if pred is not None else None

    # ensure response always contains a human-readable exercise name
    result["exercise"] = pred or "unknown"
    result["predicted_exercise"] = result.get("predicted_exercise", result["exercise"])
    # ---------- END INSERT ----------
    
    if "error" in result:
        print("⚠️ Processing returned error:", result)
        return JSONResponse(content=result, status_code=400)

    output_filename = os.path.basename(result["output_video_path"])
    base_url = str(request.base_url).rstrip("/")

    view_url = f"{base_url}/view-video/{output_filename}"
    download_url = f"{base_url}/download-video/{output_filename}"

    print("✅ Processing finished. Responding with URLs.")
    return {
        "summary": result,
        "view_url": view_url,
        "download_url": download_url,
    }



# ----------------------------------------------------------
# ✅ View Processed Video
# ----------------------------------------------------------
@app.get("/view-video/{filename}")
async def view_video(request: Request, filename: str):
    """
    Serve video with support for Range requests (so browser <video> can seek).
    """
    file_path = os.path.join(OUTPUT_DIR, filename)
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="Video not found")

    file_size = os.path.getsize(file_path)
    range_header = request.headers.get("range")

    # Default media type
    media_type, _ = mimetypes.guess_type(file_path)
    if not media_type:
        media_type = "video/mp4"

    if range_header is None:
        # No Range header: return full file
        def iterfile():
            with open(file_path, "rb") as f:
                while True:
                    chunk = f.read(1024 * 1024)
                    if not chunk:
                        break
                    yield chunk
        return StreamingResponse(iterfile(), media_type=media_type)
    else:
        # Example Range header: "bytes=12345-"
        bytes_unit, bytes_range = range_header.split("=")
        start_str, end_str = bytes_range.split("-")
        try:
            start = int(start_str) if start_str else 0
        except:
            start = 0
        try:
            end = int(end_str) if end_str else file_size - 1
        except:
            end = file_size - 1

        if start >= file_size:
            # Range not satisfiable
            raise HTTPException(status_code=416, detail="Requested Range Not Satisfiable")

        # Limit end
        end = min(end, file_size - 1)
        chunk_size = (end - start) + 1

        def iter_range():
            with open(file_path, "rb") as f:
                f.seek(start)
                bytes_to_send = chunk_size
                while bytes_to_send > 0:
                    read_len = min(1024 * 1024, bytes_to_send)
                    chunk = f.read(read_len)
                    if not chunk:
                        break
                    yield chunk
                    bytes_to_send -= len(chunk)

        headers = {
            "Content-Range": f"bytes {start}-{end}/{file_size}",
            "Accept-Ranges": "bytes",
            "Content-Length": str(chunk_size),
        }
        return StreamingResponse(iter_range(), status_code=206, media_type=media_type, headers=headers)


# ----------------------------------------------------------
# ✅ Download Processed Video
# ----------------------------------------------------------
@app.get("/download-video/{filename}")
async def download_video(filename: str):
    file_path = os.path.join(OUTPUT_DIR, filename)
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="Video not found")

    return FileResponse(
        file_path,
        media_type="application/octet-stream",
        filename=filename,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'}
    )


# ----------------------------------------------------------
# ✅ Live Feed Stream (Pose + Feedback)
# ----------------------------------------------------------
@app.get("/live-feed/stream")
def stream_live_feed():
    try:
        response = start_live_feed_api()
        if isinstance(response, dict):
            return JSONResponse(response)
        return response
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ----------------------------------------------------------
# ✅ Stop Live Feed
# ----------------------------------------------------------
@app.get("/live-feed/stop")
def stop_live_feed():
    try:
        return stop_live_feed_api()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ----------------------------------------------------------
# ✅ Get Live Feedback
# ----------------------------------------------------------
@app.get("/live-feedback/")
def live_feedback():
    try:
        return get_live_feedback()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ----------------------------------------------------------
# ✅ Run Locally
# ----------------------------------------------------------
if __name__ == "__main__":
    import uvicorn
    uvicorn.run("Api.main:app", host="0.0.0.0", port=8081, reload=True)
