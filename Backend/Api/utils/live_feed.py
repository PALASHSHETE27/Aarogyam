from fastapi.responses import StreamingResponse
from Aarogyam_Model.deepfit_integration import generate_pose_data
import threading
import time

# Global state
_live_session_active = False
_current_feedback = {
    "feedback": "Initializing...",
    "count": 0,
    "workout": "Unknown",
    "percent": 0.0
}
_lock = threading.Lock()


# ------------------------------------------------------------
# ✅ Start Live Feed Stream (Camera + Pose Data)
# ------------------------------------------------------------
def start_live_feed_api():
    """
    Starts a live video stream and returns the StreamingResponse.
    """
    global _live_session_active
    if _live_session_active:
        return {"message": "Live session already active"}

    _live_session_active = True
    print("🎥 Live feed started...")

    return StreamingResponse(
        _stream_frames(),
        media_type="multipart/x-mixed-replace; boundary=frame"
    )


# ------------------------------------------------------------
# ✅ Internal Function: Stream Frames
# ------------------------------------------------------------
def _stream_frames():
    """
    Internal generator that streams frames as multipart JPEGs,
    and updates live feedback data in real time.
    """
    global _live_session_active
    pose_generator = generate_pose_data()

    try:
        for data in pose_generator:
            if not _live_session_active:
                break

            # Update feedback data safely
            try:
                with _lock:
                    _current_feedback.update({
                        "feedback": data.get("feedback", _current_feedback.get("feedback", "Processing...")),
                        "count": data.get("count", _current_feedback.get("count", 0)),
                        "workout": data.get("workout", _current_feedback.get("workout", "Unknown")),
                        "percent": float(data.get("percent", _current_feedback.get("percent", 0.0)))
                    })
            except Exception:
                # if any casting or missing-key problem arises, skip update
                pass

            # Get frame bytes
            frame_bytes = data.get("frame", None)
            if frame_bytes:
                yield (
                    b"--frame\r\n"
                    b"Content-Type: image/jpeg\r\n\r\n" + frame_bytes + b"\r\n"
                )

            # Slight delay to control stream rate
            time.sleep(0.02)

    except Exception as e:
        print(f"⚠️ Live feed error: {e}")

    finally:
        _live_session_active = False
        print("🛑 Live feed stopped or disconnected.")
        try:
            pose_generator.close()
        except Exception:
            pass


# ------------------------------------------------------------
# ✅ Get Current Live Feedback (for frontend counters)
# ------------------------------------------------------------
def get_live_feedback():
    """
    Returns current exercise feedback, rep count, workout type, etc.
    """
    with _lock:
        return _current_feedback.copy()


# ------------------------------------------------------------
# ✅ Stop Live Feed
# ------------------------------------------------------------
def stop_live_feed_api():
    """
    Stops the current live webcam session safely.
    """
    global _live_session_active
    if not _live_session_active:
        return {"message": "No live session active."}

    _live_session_active = False
    print("🛑 Stop signal sent to live feed.")
    return {"message": "Live session stopped."}

