import cv2
import mediapipe as mp
import matplotlib.pyplot as plt
from Aarogyam_Model.DeepFitClassifier import DeepFitClassifier
import numpy as np
from collections import deque, Counter
import math
import time
import os
import ffmpeg
import imageio_ffmpeg

# Initialize Mediapipe modules globally
mpDraw = mp.solutions.drawing_utils
mpPose = mp.solutions.pose

# Global variables
pose = None
count = 0
direction = 0
form = 0
landmark_list_global = []
feedback = "Starting..."
workout_name_global = "detecting..."   # track model label across frames

# Mapping dictionary to map keypoints from Mediapipe to our Classifier model
lm_dict = {
  0:0 , 1:10, 2:12, 3:14, 4:16, 5:11, 6:13, 7:15, 8:24, 9:26, 10:28, 11:23, 12:25, 13:27, 14:5, 15:2, 16:8, 17:7,
}

# Helper: labels (same as in DeepFitClassifier)
LABELS = [
    "squats",
    "lunges",
    "bicep_curls",
    "situps",
    "pushups",
    "tricep_extensions",
    "dumbbell_rows",
    "jumping_jacks",
    "dumbbell_shoulder_press",
    "lateral_shoulder_raises",
]

# ---------------- Pose & utility functions ----------------
def set_pose_parameters():
    mode = False 
    complexity = 1
    smooth_landmarks = True
    enable_segmentation = False
    smooth_segmentation = True
    detectionCon = 0.5
    trackCon = 0.5
    mpPose = mp.solutions.pose
    return mode,complexity,smooth_landmarks,enable_segmentation,smooth_segmentation,detectionCon,trackCon,mpPose

def get_pose (img, results, draw=True):        
    # draws pose landmarks if draw True
    if results.pose_landmarks:
        if draw:
            mpDraw = mp.solutions.drawing_utils
            mpDraw.draw_landmarks(img,results.pose_landmarks,
                                       mpPose.POSE_CONNECTIONS) 
    return img

def get_position(img, results, height, width, draw=True ):
    landmark_list = []
    if results.pose_landmarks:
        for id, landmark in enumerate(results.pose_landmarks.landmark):
            # find height, width of the image printed
            height, width, c = img.shape
            # Determining the pixels of the landmarks
            landmark_pixel_x, landmark_pixel_y = int(landmark.x * width), int(landmark.y * height)
            landmark_list.append([id, landmark_pixel_x, landmark_pixel_y])
            if draw:
                cv2.circle(img, (landmark_pixel_x, landmark_pixel_y), 5, (255,0,0), cv2.FILLED)
    return landmark_list    

def safe_get(landmark_list, idx):
    # return (x,y) or None if not available
    try:
        r = landmark_list[idx]
        return (r[1], r[2])
    except:
        return None

def get_angle(img, landmark_list, point1, point2, point3, draw=True):   
    #Retrieve landmark coordinates from point identifiers
    p1 = safe_get(landmark_list, point1)
    p2 = safe_get(landmark_list, point2)
    p3 = safe_get(landmark_list, point3)
    if p1 is None or p2 is None or p3 is None:
        return None
    x1, y1 = p1
    x2, y2 = p2
    x3, y3 = p3
        
    angle = math.degrees(math.atan2(y3-y2, x3-x2) - 
                         math.atan2(y1-y2, x1-x2))
    
    #Handling angle edge cases: Obtuse and negative angles
    if angle < 0:
        angle += 360
        if angle > 180:
            angle = 360 - angle
    elif angle > 180:
        angle = 360 - angle
        
    if draw:
        #Drawing lines between the three points
        cv2.line(img, (x1, y1), (x2, y2), (255,255,255), 3)
        cv2.line(img, (x3, y3), (x2, y2), (255,255,255), 3)

        #Drawing circles at intersection points of lines
        cv2.circle(img, (x1, y1), 5, (75,0,130), cv2.FILLED)
        cv2.circle(img, (x1, y1), 15, (75,0,130), 2)
        cv2.circle(img, (x2, y2), 5, (75,0,130), cv2.FILLED)
        cv2.circle(img, (x2, y2), 15, (75,0,130), 2)
        cv2.circle(img, (x3, y3), 5, (75,0,130), cv2.FILLED)
        cv2.circle(img, (x3, y3), 15, (75,0,130), 2)
        
        #Show angles between lines
        cv2.putText(img, str(int(angle)), (x2-50, y2+50), 
                    cv2.FONT_HERSHEY_PLAIN, 2, (0,0,255), 2)
    return angle

def euclidean(a, b):
    if a is None or b is None:
        return None
    return math.hypot(a[0]-b[0], a[1]-b[1])

def convert_mediapipe_keypoints_for_model(lm_dict, landmark_list):
    inp = []
    try:
        for index in range(0, 36):
            if index < 18:
                inp.append(round(landmark_list[lm_dict[index]][1],3))
            else:
                inp.append(round(landmark_list[lm_dict[index-18]][2],3))
    except Exception as e:
        # if conversion fails return empty
        return []
    return inp

# ---------------- Video feed setup ----------------
def set_video_feed_variables():
    cap = cv2.VideoCapture(0)
    time.sleep(2)

    if not cap.isOpened():
        print("❌ Error: Could not open camera.")
        exit()

    count = 0
    direction = 0
    form = 0
    feedback = "Bad Form."
    frame_queue = deque(maxlen=250)
    clf = DeepFitClassifier('Aarogyam_Model/models/deepfit_classifier_v3.tflite')
    return cap,count,direction,form,feedback,frame_queue,clf

# ---------------- Generic UI helpers ----------------
def draw_percentage_progress_bar(form, img, percent, progress_bar_pos):
    xd, yd, wd, hd = 10, 175, 50, 200
    if form == 1:
        cv2.rectangle(img, (xd,30), (xd+wd, yd+hd), (0, 255, 0), 3)
        cv2.rectangle(img, (xd, int(progress_bar_pos)), (xd+wd, yd+hd), (0, 255, 0), cv2.FILLED)
        cv2.putText(img, f'{int(percent)}%', (xd, yd+hd+50), cv2.FONT_HERSHEY_PLAIN, 2,
                        (255, 0, 0), 2)

def display_rep_count(count, img):
    xc, yc = 85, 100
    cv2.putText(img, "Reps: " + str(int(count)), (xc, yc), cv2.FONT_HERSHEY_PLAIN, 2,
                    (255, 0, 0), 2)

def show_workout_feedback(feedback, img):    
    xf, yf = 85, 70
    cv2.putText(img, feedback, (xf, yf), cv2.FONT_HERSHEY_PLAIN, 2,
                    (0,0,0), 2)

def show_workout_name_from_model(img, workout_name_after_smoothening):
    xw, yw = 85, 40
    cv2.putText(img, "Workout: " + workout_name_after_smoothening, (xw,yw), cv2.FONT_HERSHEY_PLAIN, 2,
                    (0,0,0), 2)

def display_workout_stats(count, form, feedback, img, percent, progress_bar_pos, workout_name_after_smoothening):
    draw_percentage_progress_bar(form, img, percent, progress_bar_pos)
    display_rep_count(count, img)
    show_workout_feedback(feedback, img)
    show_workout_name_from_model(img, workout_name_after_smoothening)

# ---------------- Exercise logic (heuristics for 10 exercises) ----------------
def exercise_logic(workout, angles, distances, count, direction, form):
    """
    workout: string label
    angles: dict of computed angles (may contain None)
    distances: dict of computed distances (may contain None)
    count, direction, form: current state
    returns feedback, count, direction, percent, progress_bar_pos
    """
    active = 0
    feedback = "Feedback: Good form."
    percent = 0
    progress_bar_pos = 380

    def angle_percent(angle, low, high):
        if angle is None:
            return 0, 380
        p = np.interp(angle, (low, high), (0, 100))
        bar = np.interp(angle, (low, high), (380, 30))
        return p, bar

    w = workout.lower().strip()

    # PUSHUPS
    if w == "pushups":
        left_elbow = angles.get("left_elbow")
        right_elbow = angles.get("right_elbow")
        if left_elbow is None or right_elbow is None:
            percent = 0
            progress_bar_pos = 380
        else:
            percent = (np.interp(left_elbow, (90,160),(0,100)) + np.interp(right_elbow, (90,160),(0,100))) / 2
            progress_bar_pos = np.interp((left_elbow+right_elbow)/2, (90,160),(380,30))
        if form == 1:
            if percent < 10:
                if left_elbow <= 90 and right_elbow <= 90:
                    feedback = "Feedback: Go Up"
                    if direction == 0:
                        count += 0.5
                        direction = 1
                else:
                    feedback = "Feedback: Bad Form."
            elif percent > 90:
                if left_elbow > 160 and right_elbow > 160:
                    feedback = "Feedback: Go Down"
                    if direction == 1:
                        count += 0.5
                        direction = 0
                else:
                    feedback = "Feedback: Bad Form."

    # SQUATS
    elif w == "squats":
        knee = angles.get("knee")
        if knee is None:
            percent = 0
            progress_bar_pos = 380
        else:
            percent, progress_bar_pos = angle_percent(knee, 90, 169)
        if form == 1:
            if percent < 10:
                if knee < 90:
                    feedback = "Feedback: Go Up"
                    if direction == 0:
                        count += 0.5
                        direction = 1
                else:
                    feedback = "Feedback: Bad Form."
            elif percent > 90:
                if knee > 169:
                    feedback = "Feedback: Go Down"
                    if direction == 1:
                        count += 0.5
                        direction = 0
                else:
                    feedback = "Feedback: Bad Form."

    # LUNGES
    elif w == "lunges":
        knee = angles.get("knee")
        if knee is None:
            percent = 0; progress_bar_pos = 380
        else:
            percent, progress_bar_pos = angle_percent(knee, 60, 170)
        if form == 1:
            if percent < 20:
                if knee < 60:
                    feedback = "Feedback: Go Up"
                    if direction == 0:
                        count += 0.5; direction = 1
                else:
                    feedback = "Feedback: Bad Form."
            elif percent > 80:
                if knee > 160:
                    feedback = "Feedback: Back Position"
                    if direction == 1:
                        count += 0.5; direction = 0
                else:
                    feedback = "Feedback: Bad Form."

    # BICEP CURLS
    elif w == "bicep_curls":
        left_elbow = angles.get("left_elbow")
        right_elbow = angles.get("right_elbow")
        if left_elbow is None and right_elbow is None:
            percent = 0; progress_bar_pos = 380
        else:
            active = left_elbow if left_elbow is not None else right_elbow
            percent, progress_bar_pos = angle_percent(active, 40, 150)
        if form == 1:
            if percent < 20:
                feedback = "Feedback: Hold curl"
                if direction == 0 and ((left_elbow is not None and left_elbow < 45) or (right_elbow is not None and right_elbow < 45)):
                    count += 0.5; direction = 1
            elif percent > 90:
                if (left_elbow is not None and left_elbow > 150) or (right_elbow is not None and right_elbow > 150):
                    feedback = "Feedback: Lower arm"
                    if direction == 1:
                        count += 0.5; direction = 0
                else:
                    feedback = "Feedback: Bad Form."

    # SITUPS
    elif w == "situps":
        hip = angles.get("hip")
        if hip is None:
            percent = 0; progress_bar_pos = 380
        else:
            percent, progress_bar_pos = angle_percent(hip, 60, 170)
        if form == 1:
            if percent < 20:
                if hip < 80:
                    feedback = "Feedback: Sit Up"
                    if direction == 0:
                        count += 0.5; direction = 1
                else:
                    feedback = "Feedback: Bad Form."
            elif percent > 90:
                if hip > 160:
                    feedback = "Feedback: Lie Down"
                    if direction == 1:
                        count += 0.5; direction = 0
                else:
                    feedback = "Feedback: Bad Form."

    # TRICEP EXTENSIONS
    elif w == "tricep_extensions":
        left_elbow = angles.get("left_elbow")
        right_elbow = angles.get("right_elbow")
        if left_elbow is None and right_elbow is None:
            percent = 0; progress_bar_pos = 380
        else:
            active = left_elbow if left_elbow is not None else right_elbow
            percent, progress_bar_pos = angle_percent(active, 40, 170)
        if form == 1:
            if percent < 20:
                if active < 60:
                    feedback = "Feedback: Extend"
                    if direction == 0:
                        count += 0.5; direction = 1
                else:
                    feedback = "Feedback: Bad Form."
            elif percent > 90:
                if active > 150:
                    feedback = "Feedback: Bend elbow"
                    if direction == 1:
                        count += 0.5; direction = 0
                else:
                    feedback = "Feedback: Bad Form."

    # DUMBBELL ROWS
    elif w == "dumbbell_rows":
        shoulder = angles.get("shoulder")
        elbow = angles.get("left_elbow") or angles.get("right_elbow")
        if shoulder is None and elbow is None:
            percent = 0; progress_bar_pos = 380
        else:
            if elbow is not None:
                percent, progress_bar_pos = angle_percent(elbow, 40, 160)
            else:
                percent, progress_bar_pos = angle_percent(shoulder, 20, 160)
        if form == 1:
            if percent < 20:
                feedback = "Feedback: Pull"
                if direction == 0 and elbow is not None and elbow < 60:
                    count += 0.5; direction = 1
            elif percent > 80:
                if elbow is not None and elbow > 150:
                    feedback = "Feedback: Lower"
                    if direction == 1:
                        count += 0.5; direction = 0
                else:
                    feedback = "Feedback: Bad Form."

    # JUMPING JACKS
    elif w == "jumping_jacks" or w == "jumping_jacks_open":
        left_wrist = safe_get(landmark_list_global, 15)
        right_wrist = safe_get(landmark_list_global, 16)
        left_ankle = safe_get(landmark_list_global, 27)
        right_ankle = safe_get(landmark_list_global, 28)
        if None in [left_wrist, right_wrist, left_ankle, right_ankle]:
            percent = 0; progress_bar_pos = 380
        else:
            wrist_dist = euclidean(left_wrist, right_wrist)
            ankle_dist = euclidean(left_ankle, right_ankle)
            if wrist_dist is None or ankle_dist is None:
                percent, progress_bar_pos = 0, 380
            else:
                ratio = wrist_dist / ankle_dist if ankle_dist != 0 else 0
                percent, progress_bar_pos = np.interp(ratio, (0.5, 2.0), (0, 100)), np.interp(ratio, (0.5, 2.0), (380, 30))
        if form == 1:
            if percent > 90:
                feedback = "Feedback: Jump Down"
                if direction == 0:
                    count += 0.5; direction = 1
            elif percent < 20:
                feedback = "Feedback: Jump Up"
                if direction == 1:
                    count += 0.5; direction = 0

    # DUMBBELL SHOULDER PRESS
    elif w == "dumbbell_shoulder_press":
        left_elbow = angles.get("left_elbow")
        right_elbow = angles.get("right_elbow")
        if left_elbow is None and right_elbow is None:
            percent = 0; progress_bar_pos = 380
        else:
            active = (left_elbow + right_elbow) / 2 if left_elbow and right_elbow else left_elbow or right_elbow
            percent, progress_bar_pos = angle_percent(active, 60, 160)
        if form == 1:
            if percent > 90:
                feedback = "Feedback: Lower Arms"
                if direction == 0 and active > 150:
                    count += 0.5; direction = 1
            elif percent < 20:
                feedback = "Feedback: Push Up"
                if direction == 1 and active < 70:
                    count += 0.5; direction = 0

    # LATERAL SHOULDER RAISES
    elif w == "lateral_shoulder_raises":
        left_shoulder = angles.get("left_shoulder")
        right_shoulder = angles.get("right_shoulder")
        if left_shoulder is None and right_shoulder is None:
            percent = 0; progress_bar_pos = 380
        else:
            active = (left_shoulder + right_shoulder) / 2 if left_shoulder and right_shoulder else left_shoulder or right_shoulder
            percent, progress_bar_pos = angle_percent(active, 40, 120)
        if form == 1:
            if percent > 90:
                feedback = "Feedback: Lower Arms"
                if direction == 0 and active > 110:
                    count += 0.5; direction = 1
            elif percent < 20:
                feedback = "Feedback: Raise Arms"
                if direction == 1 and active < 50:
                    count += 0.5; direction = 0

    return feedback, count, direction, percent, progress_bar_pos

# ---------------- Helper: initial-form detection ----------------
def check_initial_form(workout, angles, current_form):
    """
    Heuristic to set `form = 1` when initial (ready) posture is detected.
    Prevents counting until user is in a correct starting pose.
    """
    if current_form == 1:
        return 1

    w = workout.lower().strip()
    try:
        if w == "pushups":
            l = angles.get("left_elbow"); r = angles.get("right_elbow")
            if l is not None and r is not None and l > 140 and r > 140:
                return 1
        elif w == "squats":
            k = angles.get("knee")
            if k is not None and k > 160:
                return 1
        elif w in ("bicep_curls", "tricep_extensions", "dumbbell_shoulder_press", "lateral_shoulder_raises"):
            l = angles.get("left_elbow"); r = angles.get("right_elbow")
            if (l is not None and l > 140) or (r is not None and r > 140):
                return 1
        elif w == "situps":
            hip = angles.get("hip")
            if hip is not None and hip > 150:
                return 1
        elif w in ("jumping_jacks", "jumping_jacks_open"):
            if landmark_list_global and safe_get(landmark_list_global, 15) and safe_get(landmark_list_global, 16):
                return 1
        else:
            for a in angles.values():
                if a is not None:
                    return 1
    except Exception:
        return current_form

    return current_form

# ======================================
# ✅ FUNCTION: Classify Exercise on One Frame
# ======================================
def run_exercise_classification(frame, pose, clf, lm_dict, smooth_window, count, direction, form):
    """
    Standardized single-frame classification path.

    Returns:
        img, feedback, count, direction, form, percent, progress_bar_pos
    """
    global landmark_list_global, workout_name_global

    # Initialize defaults so we always return defined values
    feedback_local = "Detecting..."
    workout_name_local = "detecting..."
    percent = 0
    progress_bar_pos = 380

    imgRGB = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    results = pose.process(imgRGB)
    img = get_pose(frame, results)
    h, w, _ = frame.shape
    landmark_list = get_position(img, results, h, w, draw=False)
    landmark_list_global = landmark_list

    if len(landmark_list) != 0:
        inp = convert_mediapipe_keypoints_for_model(lm_dict, landmark_list)
        if inp:
            pred = clf.predict(np.array(inp))
            if pred is not None:
                # smoothing: keep last N predictions & use majority
                try:
                    smooth_window.append(pred)
                    most_common = Counter(smooth_window).most_common(1)[0][0]
                    workout_name_local = most_common
                except Exception:
                    workout_name_local = pred

                # update global name so other routines can read it
                workout_name_global = workout_name_local

                angles = {
                    "left_elbow": get_angle(img, landmark_list, 11, 13, 15, draw=False),
                    "right_elbow": get_angle(img, landmark_list, 12, 14, 16, draw=False),
                    "knee": get_angle(img, landmark_list, 24, 26, 28, draw=False),
                    "hip": get_angle(img, landmark_list, 11, 23, 25, draw=False),
                    "shoulder": get_angle(img, landmark_list, 13, 11, 23, draw=False),
                }
                distances = {}

                # set initial form if appropriate
                form = check_initial_form(workout_name_local, angles, form)

                # get feedback + counts using same logic your desktop flow uses
                feedback_local, count, direction, percent, progress_bar_pos = exercise_logic(
                    workout_name_local, angles, distances, count, direction, form
                )

                # draw the same UI overlays used in the desktop version (optional)
                display_workout_stats(count, form, feedback_local, img, percent, progress_bar_pos, workout_name_local)

    # Return consistent set of values
    return img, feedback_local, count, direction, form, percent, progress_bar_pos

# ======================================
# ✅ FUNCTION: Run Live Classification
# ======================================
def run_live_classification():
    """
    Opens webcam and runs Aarogyam Exercise Detection live.
    """
    mode, complexity, smooth_lm, en_seg, smooth_seg, detCon, trackCon, mpPose = set_pose_parameters()
    cap, count, direction, form, feedback_init, frame_queue, clf = set_video_feed_variables()
    pose = mpPose.Pose(mode, complexity, smooth_lm, en_seg, smooth_seg, detCon, trackCon)
    smooth_window = deque(maxlen=20)

    while True:
        success, frame = cap.read()
        if not success:
            print("❌ Camera feed lost.")
            break

        frame, feedback_init, count, direction, form, percent, progress_bar_pos = run_exercise_classification(
            frame, pose, clf, lm_dict, smooth_window, count, direction, form
        )

        cv2.imshow("Aarogyam Live Trainer", frame)
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    cap.release()
    cv2.destroyAllWindows()

# ======================================
# ✅ FUNCTION: Stream Pose Data (for frontend)
# ======================================
def generate_pose_data(jpeg_quality: int = 75):
    """
    Generator that reads webcam frames and delegates to run_exercise_classification.
    Yields dicts with frame bytes and latest feedback/count/workout/percent.
    """
    mode, complexity, smooth_lm, en_seg, smooth_seg, detCon, trackCon, mpPose = set_pose_parameters()
    cap, count, direction, form, feedback_init, frame_queue, clf = set_video_feed_variables()
    pose = mpPose.Pose(mode, complexity, smooth_lm, en_seg, smooth_seg, detCon, trackCon)
    smooth_window = deque(maxlen=20)

    try:
        while True:
            success, frame = cap.read()
            if not success:
                break

            # Use single helper so logic is identical to desktop flow
            frame, feedback_local, count, direction, form, percent, progress_bar_pos = run_exercise_classification(
                frame, pose, clf, lm_dict, smooth_window, count, direction, form
            )

            # Encode frame to JPEG (compressed)
            encode_params = [int(cv2.IMWRITE_JPEG_QUALITY), jpeg_quality]
            success_enc, jpeg = cv2.imencode('.jpg', frame, encode_params)
            if not success_enc:
                success_enc, jpeg = cv2.imencode('.jpg', frame)

            frame_bytes = jpeg.tobytes()

            yield {
                "frame": frame_bytes,
                "feedback": feedback_local,
                "count": count,
                "workout": workout_name_global,
                "percent": float(percent)
            }

    except GeneratorExit:
        pass
    except Exception as e:
        print("⚠️ generate_pose_data exception:", str(e))
    finally:
        try:
            cap.release()
        except Exception:
            pass
        try:
            cv2.destroyAllWindows()
        except Exception:
            pass

# ======================================
# ✅ FUNCTION: Process Uploaded Video (for API)
# ======================================
def process_uploaded_video(video_path):
    """
    Processes an exercise video, applies DeepFit classification,
    and outputs a compressed, browser-friendly MP4.
    """
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        return {"error": "Could not open video file."}

    # ---- Setup pose detection and classifier ----
    mode, complexity, smooth_lm, en_seg, smooth_seg, detCon, trackCon, mpPose = set_pose_parameters()
    pose = mpPose.Pose(mode, complexity, smooth_lm, en_seg, smooth_seg, detCon, trackCon)
    clf = DeepFitClassifier("Aarogyam_Model/models/deepfit_classifier_v3.tflite")

    count, direction, form = 0, 0, 0
    smooth_window = deque(maxlen=20)
    frame_results = []

    # ---- Output setup ----
    fps = int(cap.get(cv2.CAP_PROP_FPS)) or 24
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

    output_dir = "outputs"
    os.makedirs(output_dir, exist_ok=True)
    temp_path = os.path.join(output_dir, "temp_output.avi")
    final_path = os.path.join(output_dir, "processed_output.mp4")

    # Write raw output first
    fourcc = cv2.VideoWriter_fourcc(*"XVID")
    out = cv2.VideoWriter(temp_path, fourcc, fps, (width, height))

    print("▶️ Processing frames...")
    while True:
        success, frame = cap.read()
        if not success:
            break

        frame, feedback_local, count, direction, form, percent, progress_bar_pos = run_exercise_classification(
            frame, pose, clf, lm_dict, smooth_window, count, direction, form
        )

        out.write(frame)
        # store per-frame feedback and current predicted workout name
        frame_results.append({"feedback": feedback_local, "count": count, "workout": workout_name_global})

    cap.release()
    out.release()
    cv2.destroyAllWindows()

    # ---- Convert AVI to MP4 using Python FFmpeg ----
    try:
        ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
        cmd = (
            f'"{ffmpeg_exe}" -y -i "{temp_path}" '
            f'-vcodec libx264 -acodec aac -crf 28 -preset veryfast '
            f'-movflags +faststart "{final_path}"'
        )
        os.system(cmd)

        if os.path.exists(final_path):
            os.remove(temp_path)
            output_path = final_path
            print(f"✅ Converted to compressed MP4 → {final_path}")
        else:
            output_path = temp_path
            print("⚠️ Conversion failed, using raw output.")

    except Exception as e:
        print(f"⚠️ FFmpeg conversion failed: {e}")
        output_path = temp_path

    print(f"🎯 Processed video saved to: {output_path}")

    # derive most common predicted exercise from frames (fallback to unknown)
    predicted_exercise = "unknown"
    try:
        if frame_results:
            predicted_exercise = Counter([r.get("workout", "detecting...") for r in frame_results]).most_common(1)[0][0]
    except Exception:
        predicted_exercise = "unknown"

    print(f"🎯 Predicted exercise (majority): {predicted_exercise}")

    return {
        "total_reps": count,
        "last_feedback": feedback_local if frame_results else "No feedback",
        "frames_processed": len(frame_results),
        "output_video_path": output_path,
        "predicted_exercise": predicted_exercise,
    }

# ======================================
# ✅ MAIN ENTRY POINT
# ======================================
if __name__ == "__main__":
    print("Select Mode:")
    print("1. Live Camera Feed")
    print("2. Process Uploaded Video File")

    choice = input("Enter choice (1/2): ").strip()

    if choice == "1":
        run_live_classification()
    elif choice == "2":
        video_path = input("Enter path to video file: ").strip()
        result = process_uploaded_video(video_path)
        print("\n📊 Exercise Summary:")
        print(result)
    else:
        print("❌ Invalid choice.")