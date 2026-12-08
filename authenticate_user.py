import os
import sys
import numpy as np
import wavio
import cv2
import mediapipe as mp
import time
import subprocess
import sounddevice as sd
from scipy.io.wavfile import read as read_wav
from scipy.spatial.distance import cosine
import glob

# ✅ Path resolution (works for both .py and .exe)
if getattr(sys, 'frozen', False):
    BASE_DIR = os.path.dirname(sys.executable)
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))

CREDENTIALS_DIR = os.path.join(BASE_DIR, "credentials")
GAZE_VECTOR_FILE = os.path.join(CREDENTIALS_DIR, "gaze_vector.txt")
VOICE_SAMPLE_GLOB = os.path.join(CREDENTIALS_DIR, "voice_sample_*.wav")
VOICE_INPUT_FILE = os.path.join(CREDENTIALS_DIR, "voice_input.wav")

GAZE_THRESHOLD = 0.85
VOICE_THRESHOLD = 0.85


def initialize_credentials():
    """Create credentials folder and dummy files if they don't exist."""
    os.makedirs(CREDENTIALS_DIR, exist_ok=True)

    if not os.path.exists(GAZE_VECTOR_FILE):
        with open(GAZE_VECTOR_FILE, "w") as f:
            f.write("0.5 0.5 0.5 0.5")
        print("⚠️  Dummy gaze vector created. Please enroll first.")

    if not glob.glob(VOICE_SAMPLE_GLOB):
        dummy_audio = np.zeros((44100 * 3,), dtype='int16')
        wavio.write(os.path.join(CREDENTIALS_DIR, "voice_sample_1.wav"),
                    dummy_audio, 44100, sampwidth=2)
        print("⚠️  Dummy voice sample created. Please enroll first.")


initialize_credentials()


def extract_gaze_vector_from_frame(frame):
    """Extract iris-based gaze vector from a single frame."""
    mp_face_mesh = mp.solutions.face_mesh
    with mp_face_mesh.FaceMesh(static_image_mode=True, refine_landmarks=True) as face_mesh:
        results = face_mesh.process(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
        if results.multi_face_landmarks:
            landmarks = results.multi_face_landmarks[0].landmark

            left_iris_indices  = [468, 469, 470, 471, 472]
            right_iris_indices = [473, 474, 475, 476, 477]

            left_iris  = np.mean([[landmarks[i].x, landmarks[i].y]
                                   for i in left_iris_indices], axis=0)
            right_iris = np.mean([[landmarks[i].x, landmarks[i].y]
                                   for i in right_iris_indices], axis=0)

            return np.concatenate((left_iris, right_iris))
    return None


def record_voice(output_file, duration=3, samplerate=44100):
    """Record voice from microphone and save as WAV."""
    print("🎙️  Recording voice now. Please say your phrase...")
    recording = sd.rec(int(duration * samplerate), samplerate=samplerate,
                       channels=1, dtype='int16')
    sd.wait()
    wavio.write(output_file, recording, samplerate, sampwidth=2)
    print("✅ Voice recorded.")


def compare_gaze_vectors(vector1, vector2):
    """Return cosine similarity between two gaze vectors."""
    if vector1 is None or vector2 is None:
        return 0.0
    v1 = np.array(vector1, dtype=float)
    v2 = np.array(vector2, dtype=float)
    if np.linalg.norm(v1) == 0 or np.linalg.norm(v2) == 0:
        return 0.0
    return float(1 - cosine(v1, v2))


def compare_voice(reference_path, input_path):
    """Return cosine similarity between two voice WAV files."""
    try:
        sr1, ref_data   = read_wav(reference_path)
        sr2, input_data = read_wav(input_path)

        ref_flat   = ref_data.flatten().astype(float)
        input_flat = input_data.flatten().astype(float)

        min_len    = min(len(ref_flat), len(input_flat))
        ref_flat   = ref_flat[:min_len]
        input_flat = input_flat[:min_len]

        if np.linalg.norm(ref_flat) == 0 or np.linalg.norm(input_flat) == 0:
            return 0.0

        return float(1 - cosine(ref_flat, input_flat))
    except Exception as e:
        print(f"❌ Error comparing voice: {e}")
        return 0.0


def authenticate():
    """
    Full authentication pipeline.
    Returns: (success: bool, gaze_similarity: float, voice_similarity: float)
    """
    print("🔐 Starting authentication...")

    # ── Gaze check ──────────────────────────────────────────────────────────
    print("🧿 Please look in the same direction as during enrollment...")
    cap = cv2.VideoCapture(0)
    time.sleep(2)
    ret, frame = cap.read()
    cap.release()

    if not ret:
        print("❌ Failed to capture camera frame.")
        return False, 0.0, 0.0

    current_gaze = extract_gaze_vector_from_frame(frame)
    if current_gaze is None:
        print("❌ No face/iris detected. Make sure your face is visible.")
        return False, 0.0, 0.0

    try:
        registered_gaze = np.array(
            list(map(float, open(GAZE_VECTOR_FILE).read().strip().split())))
    except Exception as e:
        print(f"❌ Could not read gaze vector file: {e}")
        return False, 0.0, 0.0

    gaze_similarity = compare_gaze_vectors(registered_gaze, current_gaze)
    print(f"🧠 Gaze similarity: {gaze_similarity:.2f}")

    if gaze_similarity < GAZE_THRESHOLD:
        print("❌ Gaze does not match. Access denied.")
        return False, gaze_similarity, 0.0

    # ── Voice check ─────────────────────────────────────────────────────────
    record_voice(VOICE_INPUT_FILE)

    voice_samples = glob.glob(VOICE_SAMPLE_GLOB)
    if not voice_samples:
        print("❌ No voice samples found. Please enroll first.")
        return False, gaze_similarity, 0.0

    best_voice_similarity = 0.0
    voice_match_found     = False

    for sample in voice_samples:
        sim = compare_voice(sample, VOICE_INPUT_FILE)
        print(f"🔎 vs {os.path.basename(sample)} → similarity: {sim:.2f}")
        if sim > best_voice_similarity:
            best_voice_similarity = sim
        if sim >= VOICE_THRESHOLD:
            voice_match_found = True
            break

    if voice_match_found:
        print("✅ Authentication successful! Access granted.")
        print("🚀 Launching EyeVox...")
        voice_cmd_path = os.path.join(BASE_DIR, "voice_commands.py")
        try:
            subprocess.Popen([sys.executable, voice_cmd_path])
        except Exception as e:
            print(f"❌ Failed to launch EyeVox: {e}")
        return True, gaze_similarity, best_voice_similarity
    else:
        print("❌ Voice does not match. Access denied.")
        return False, gaze_similarity, best_voice_similarity


if __name__ == "__main__":
    authenticate()
