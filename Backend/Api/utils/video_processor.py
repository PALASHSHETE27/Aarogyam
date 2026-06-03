# video_processor.py
import sys
import os
from Aarogyam_Model.deepfit_integration import process_uploaded_video


def process_uploaded_video_api(video_path: str):
    """
    Wrapper for DeepFit's process_uploaded_video() to be used in FastAPI.
    """
    print(f"📂 Processing uploaded video: {video_path}")

    # Run your integrated DeepFit function
    result = process_uploaded_video(video_path)

    # Ensure output path exists
    if "output_video_path" not in result or not os.path.exists(result["output_video_path"]):
        return {"error": "Failed to generate processed video."}

    print(f"✅ Processed output stored at: {result['output_video_path']}")
    return result
