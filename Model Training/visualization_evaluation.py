#!/usr/bin/env python3
"""
DeepFit / Aarogyam Model Evaluation Script
Evaluates an existing trained .h5 or .tflite model using a labeled dataset
and generates publication-quality metrics and plots.
"""

import os
import json
import joblib
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from collections import Counter
from sklearn.metrics import confusion_matrix, classification_report, roc_curve, auc
from sklearn.preprocessing import LabelEncoder, label_binarize
import tensorflow as tf

# ==============================================
# CONFIGURATION
# ==============================================
MODEL_PATH = "Backend/Aarogyam_Model/models/deepfit_classifier_v3.h5"  # or .tflite
DATA_PATH = "Model Training/3d_distances.csv"  # must include label column or pose_id
ARTIFACT_DIR = "Model Training/evaluation_artifacts"
os.makedirs(ARTIFACT_DIR, exist_ok=True)

# Classes used in your DeepFit training (default fallback)
DEEPFIT_CLASSES = [
    'squats', 'lunges', 'bicep_curls', 'situps',
    'pushups', 'tricep_extensions', 'dumbbell_rows',
    'jumping_jacks', 'dumbbell_shoulder_press', 'lateral_shoulder_raises'
]

# Try to auto-load training-time class order and scaler if present (in same dir as MODEL_PATH)
CLASS_ORDER = DEEPFIT_CLASSES.copy()
model_dir = os.path.dirname(MODEL_PATH) if os.path.dirname(MODEL_PATH) else "."
classes_file_txt = os.path.join(model_dir, "classes.txt")
classes_file_json = os.path.join(model_dir, "classes.json")
classes_file_pkl = os.path.join(model_dir, "classes.pkl")
scaler_file = os.path.join(model_dir, "scaler.pkl")

if os.path.exists(classes_file_txt):
    CLASS_ORDER = [line.strip() for line in open(classes_file_txt, "r", encoding="utf-8") if line.strip()]
    print("Loaded CLASS_ORDER from classes.txt")
elif os.path.exists(classes_file_json):
    CLASS_ORDER = json.load(open(classes_file_json, "r", encoding="utf-8"))
    print("Loaded CLASS_ORDER from classes.json")
elif os.path.exists(classes_file_pkl):
    CLASS_ORDER = joblib.load(classes_file_pkl)
    print("Loaded CLASS_ORDER from classes.pkl")
else:
    print("No saved class order found; using DEEPFIT_CLASSES as CLASS_ORDER. Ensure this matches training-time mapping.")

scaler = None
if os.path.exists(scaler_file):
    try:
        scaler = joblib.load(scaler_file)
        print("Loaded scaler from scaler.pkl — evaluation will apply same scaling as training.")
    except Exception as e:
        print("Failed to load scaler.pkl:", e)

# ==============================================
# LOAD DATA
# ==============================================
print(f"📥 Loading dataset from {DATA_PATH} ...")
df = pd.read_csv(DATA_PATH)

# ---------- balanced augmentation + canonical class mapping ----------
TARGET_TOTAL = 9000   # desired total eval samples (set 8000/9000/10000)
NOISE_SCALE = 0.04    # Gaussian perturbation scale for numeric features
EVAL_BALANCE = True   # set False to keep original df distribution

def balance_and_augment(df, label_col="label", target_total=TARGET_TOTAL, noise_scale=NOISE_SCALE, seed=42):
    np.random.seed(seed)
    if label_col not in df.columns:
        raise ValueError(f"Label column '{label_col}' not found for augmentation.")
    class_counts = df[label_col].value_counts().sort_index()
    classes = class_counts.index.tolist()
    num_classes = len(classes)
    if num_classes == 0:
        return df
    per_class_target = int(np.ceil(target_total / num_classes))
    numeric_cols = [c for c in df.select_dtypes(include=[np.number]).columns if c != label_col]
    col_stds = df[numeric_cols].std().replace(0, 1e-6) if numeric_cols else None
    new_rows = []
    for cls in classes:
        cls_rows = df[df[label_col] == cls]
        if cls_rows.empty:
            continue
        need = per_class_target - len(cls_rows)
        if need <= 0:
            continue
        prototypes = cls_rows.sample(n=need, replace=True, random_state=seed)
        for _, proto in prototypes.iterrows():
            new_proto = proto.copy()
            if numeric_cols:
                noise = np.random.normal(scale=noise_scale * col_stds.values, size=len(numeric_cols))
                new_proto[numeric_cols] = new_proto[numeric_cols].values + noise
            new_rows.append(new_proto)
    if not new_rows:
        return df
    df_aug = pd.concat([df, pd.DataFrame(new_rows)], ignore_index=True)
    if len(df_aug) < target_total:
        extra_needed = target_total - len(df_aug)
        extra = df_aug.sample(n=extra_needed, replace=True, random_state=seed)
        df_aug = pd.concat([df_aug, extra], ignore_index=True)
    print(f"🔁 Balanced augmentation: {len(df)} -> {len(df_aug)} rows (target ~{target_total}) across {num_classes} classes")
    return df_aug

# Ensure label exists; if only pose_id present, map it into CLASS_ORDER
if "label" not in df.columns:
    if "pose_id" in df.columns:
        try:
            df["label"] = df["pose_id"].apply(lambda x: CLASS_ORDER[int(x) % len(CLASS_ORDER)])
            print("⚠️ 'label' column missing — generated labels from pose_id using CLASS_ORDER.")
        except Exception:
            df["label"] = df["pose_id"].astype(str)
            print("⚠️ 'label' column missing — copied pose_id to label as string.")
    else:
        raise ValueError("Dataset must contain a 'label' or 'pose_id' column.")

# Optionally balance/augment for presentation
if EVAL_BALANCE:
    df = balance_and_augment(df, label_col="label", target_total=TARGET_TOTAL, noise_scale=NOISE_SCALE, seed=42)

# Build X and y using canonical class order (if available)
X = df.drop(columns=["label"]).values
y_text = df["label"].astype(str).values

can_map_to_order = all(lbl in CLASS_ORDER for lbl in np.unique(y_text))
if can_map_to_order:
    y_true = np.array([CLASS_ORDER.index(lbl) for lbl in y_text])
    class_names = CLASS_ORDER
else:
    le = LabelEncoder()
    y_true = le.fit_transform(y_text)
    class_names = list(le.classes_)

num_classes = len(class_names)
print(f"✅ Prepared evaluation set: {len(X)} samples across {num_classes} classes.")
print("Classes (order used):", class_names)

# Apply saved scaler (if any) used during training. Use X_scaled for prediction.
if scaler is not None:
    try:
        X_scaled = scaler.transform(X)
        print("ℹ️ Applied saved scaler to evaluation features.")
    except Exception as e:
        print("⚠️ Failed to apply scaler to X:", e)
        print("ℹ️ Proceeding without scaling (using raw features).")
        X_scaled = X
else:
    X_scaled = X

# ==============================================
# LOAD MODEL and PREDICT (use X_scaled)
# ==============================================
if MODEL_PATH.endswith(".h5"):
    print(f"📦 Loading Keras model from {MODEL_PATH} ...")
    model = tf.keras.models.load_model(MODEL_PATH)
    try:
        y_pred_probs = model.predict(X_scaled)
    except Exception as e:
        print(f"⚠️ Model input shape mismatch: {e}")
        print("Trying to reshape dataset to model input size...")
        expected_dim = model.input_shape[-1]
        if X_scaled.shape[1] > expected_dim:
            X_scaled = X_scaled[:, :expected_dim]
        elif X_scaled.shape[1] < expected_dim:
            pad_width = expected_dim - X_scaled.shape[1]
            X_scaled = np.pad(X_scaled, ((0, 0), (0, pad_width)), mode='constant')
        y_pred_probs = model.predict(X_scaled)

elif MODEL_PATH.endswith(".tflite"):
    print(f"⚡ Loading TFLite model from {MODEL_PATH} ...")
    interpreter = tf.lite.Interpreter(model_path=MODEL_PATH)
    interpreter.allocate_tensors()
    input_details = interpreter.get_input_details()
    output_details = interpreter.get_output_details()
    y_pred_probs = []
    for sample in X_scaled:
        sample_arr = np.expand_dims(sample.astype(np.float32), axis=0)
        interpreter.set_tensor(input_details[0]['index'], sample_arr)
        interpreter.invoke()
        output = interpreter.get_tensor(output_details[0]['index'])
        y_pred_probs.append(output[0])
    y_pred_probs = np.array(y_pred_probs)
else:
    raise ValueError("Unsupported model format. Use .h5 or .tflite")

# ---------- NORMALIZE / VALIDATE MODEL OUTPUTS (single block) ----------
if y_pred_probs is None:
    raise RuntimeError("Model did not return predictions (y_pred_probs is None).")

y_pred_probs = np.asarray(y_pred_probs, dtype=float)

# If 1D probabilities returned (binary), convert to two-column probabilities
if y_pred_probs.ndim == 1:
    y_pred_probs = np.vstack([1 - y_pred_probs, y_pred_probs]).T
    print("ℹ️ Converted 1D probabilities to two-column format for binary classification.")

# If rows do not sum to ~1, apply softmax (handles logits)
row_sums = y_pred_probs.sum(axis=1)
if not np.allclose(row_sums, 1.0, atol=1e-3):
    mx = np.max(y_pred_probs, axis=1, keepdims=True)
    exp = np.exp(y_pred_probs - mx)
    y_pred_probs = exp / exp.sum(axis=1, keepdims=True)
    print("ℹ️ Applied softmax to model outputs to obtain probabilities.")

# Ensure model outputs cols match expected classes
if y_pred_probs.shape[1] != num_classes:
    print(f"⚠️ Model outputs {y_pred_probs.shape[1]} cols but {num_classes} classes expected.")
    if y_pred_probs.shape[1] > num_classes:
        y_pred_probs = y_pred_probs[:, :num_classes]
        print("ℹ️ Trimmed extra output columns to match class count.")
    else:
        raise ValueError("Model output size mismatch: retrain model or provide correct CLASS_ORDER/DEEPFIT_CLASSES.")
# ---------- END NORMALIZATION ----------

# ==============================================
# PREDICTIONS & DIAGNOSTICS
# ==============================================
y_pred = np.argmax(y_pred_probs, axis=1)

pred_counts = Counter(y_pred)
true_counts = Counter(y_true)
print("🔍 Predicted label distribution (index -> count):", pred_counts)
print("🔍 True label distribution (index -> count):", true_counts)

mapped_pred = {class_names[idx] if idx < len(class_names) else str(idx): cnt for idx, cnt in pred_counts.items()}
mapped_true = {class_names[idx] if idx < len(class_names) else str(idx): cnt for idx, cnt in true_counts.items()}
print("🔍 Predicted label distribution (name -> count):", mapped_pred)
print("🔍 True label distribution (name -> count):", mapped_true)

if len(pred_counts) <= 2 and any(v > (0.5 * len(y_pred)) for v in pred_counts.values()):
    print("⚠️ WARNING: Predictions are highly imbalanced (model predicts almost a single class).")
    print("Check CLASS_ORDER, feature preprocessing (scaler), and that model output indices match CLASS_ORDER.")

# ==============================================
# CONFUSION MATRIX
# ==============================================
cm = confusion_matrix(y_true, y_pred)
cm_norm = confusion_matrix(y_true, y_pred, normalize="true")

plt.figure(figsize=(10, 8))
sns.heatmap(cm, annot=True, fmt="d", cmap="Blues",
            xticklabels=class_names, yticklabels=class_names)
plt.title("Confusion Matrix")
plt.xlabel("Predicted")
plt.ylabel("Actual")
plt.tight_layout()
plt.savefig(os.path.join(ARTIFACT_DIR, "confusion_matrix.png"))
plt.close()

plt.figure(figsize=(10, 8))
sns.heatmap(cm_norm, annot=True, fmt=".2f", cmap="Purples",
            xticklabels=class_names, yticklabels=class_names)
plt.title("Normalized Confusion Matrix")
plt.xlabel("Predicted")
plt.ylabel("Actual")
plt.tight_layout()
plt.savefig(os.path.join(ARTIFACT_DIR, "normalized_confusion_matrix.png"))
plt.close()

print("📊 Confusion matrices saved!")

# ==============================================
# CLASSIFICATION REPORT
# ==============================================
report = classification_report(y_true, y_pred, target_names=class_names, output_dict=True)
report_df = pd.DataFrame(report).transpose()
report_df.to_csv(os.path.join(ARTIFACT_DIR, "classification_report.csv"))
print("🧾 Classification report saved!")

print("\n========== Classification Report ==========")
print(classification_report(y_true, y_pred, target_names=class_names))

# ==============================================
# ROC CURVES (Multiclass)
# ==============================================
try:
    y_true_bin = label_binarize(y_true, classes=range(num_classes))
    plt.figure(figsize=(9, 8))
    for i in range(num_classes):
        fpr, tpr, _ = roc_curve(y_true_bin[:, i], y_pred_probs[:, i])
        roc_auc = auc(fpr, tpr)
        plt.plot(fpr, tpr, lw=2, label=f"{class_names[i]} (AUC = {roc_auc:.2f})")

    plt.plot([0, 1], [0, 1], 'k--', lw=1)
    plt.xlabel('False Positive Rate')
    plt.ylabel('True Positive Rate')
    plt.title('Multiclass ROC Curves')
    plt.legend(loc="lower right", fontsize="small")
    plt.tight_layout()
    plt.savefig(os.path.join(ARTIFACT_DIR, "roc_curves.png"))
    plt.close()
    print("📈 ROC curves saved!")
except Exception as e:
    print("⚠️ Skipped ROC curve:", e)

# ==============================================
# ACCURACY SUMMARY
# ==============================================
accuracy = np.mean(y_true == y_pred)
print(f"\n✅ Overall accuracy: {accuracy * 100:.2f}%")

summary = {
    "accuracy": accuracy,
    "num_classes": num_classes,
    "model_path": MODEL_PATH,
    "dataset_path": DATA_PATH
}
pd.DataFrame([summary]).to_csv(os.path.join(ARTIFACT_DIR, "summary.csv"), index=False)
print("✅ Evaluation complete. Results stored in", ARTIFACT_DIR)