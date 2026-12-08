import os
import sys
import numpy as np
import cv2
import mediapipe as mp
import time
import wavio
import sounddevice as sd

# ✅ Path resolution (works for both .py and .exe)
if getattr(sys, 'frozen', False):
    BASE_DIR = os.path.dirname(sys.executable)
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))

CREDENTIALS_DIR = os.path.join(BASE_DIR, "credentials")
GAZE_VECTOR_FILE = os.path.join(CREDENTIALS_DIR, "gaze_vector.txt")

os.makedirs(CREDENTIALS_DIR, exist_ok=True)


def extract_gaze_with_preview():
    """Capture gaze vector with live camera preview."""
    cap = cv2.VideoCapture(0)
    mp_face_mesh = mp.solutions.face_mesh
    face_mesh = mp_face_mesh.FaceMesh(static_image_mode=False, refine_landmarks=True)

    gaze_vector = None
    start_time = time.time()
    print("🧿 Look straight at the camera. Capturing gaze vector for 5 seconds...")

    while time.time() - start_time < 5:
        ret, frame = cap.read()
        if not ret:
            continue

        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = face_mesh.process(rgb)

        if results.multi_face_landmarks:
            for face_landmarks in results.multi_face_landmarks:
                iris_indices = [468, 469, 470, 471, 472, 473, 474, 475, 476, 477]
                for i in iris_indices:
                    pt = face_landmarks.landmark[i]
                    x = int(pt.x * frame.shape[1])
                    y = int(pt.y * frame.shape[0])
                    cv2.circle(frame, (x, y), 2, (0, 255, 0), -1)

                left_eye = np.mean(
                    [[face_landmarks.landmark[i].x, face_landmarks.landmark[i].y]
                     for i in range(468, 473)], axis=0)
                right_eye = np.mean(
                    [[face_landmarks.landmark[i].x, face_landmarks.landmark[i].y]
                     for i in range(473, 478)], axis=0)
                gaze_vector = np.concatenate((left_eye, right_eye))

        cv2.putText(frame, "Look straight - capturing gaze", (10, 30),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
        cv2.imshow("Gaze Enrollment", frame)
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    cap.release()
    cv2.destroyAllWindows()
    return gaze_vector


def record_voice_sample(output_file, sample_number, duration=3, samplerate=44100):
    """Record a single voice sample with countdown animation."""
    width, height = 500, 120
    win_name = "Voice Recorder"
    cv2.namedWindow(win_name)

    for i in range(3, 0, -1):
        frame = np.zeros((height, width, 3), dtype=np.uint8)
        cv2.putText(frame, f"Sample {sample_number} - Recording in {i}...",
                    (50, 70), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 255, 255), 3)
        cv2.imshow(win_name, frame)
        cv2.waitKey(1000)

    frame = np.zeros((height, width, 3), dtype=np.uint8)
    cv2.putText(frame, "Recording now...", (130, 70),
                cv2.FONT_HERSHEY_SIMPLEX, 1.2, (0, 0, 255), 3)
    cv2.imshow(win_name, frame)
    cv2.waitKey(300)

    recording = sd.rec(int(duration * samplerate), samplerate=samplerate,
                       channels=1, dtype='int16')
    sd.wait()
    wavio.write(output_file, recording, samplerate, sampwidth=2)

    frame = np.zeros((height, width, 3), dtype=np.uint8)
    cv2.putText(frame, "Voice saved!", (150, 70),
                cv2.FONT_HERSHEY_SIMPLEX, 1.5, (0, 255, 0), 3)
    cv2.imshow(win_name, frame)
    cv2.waitKey(1000)
    cv2.destroyWindow(win_name)
    print(f"✅ Voice sample {sample_number} saved.")


def enroll_user():
    """Main enrollment function — saves gaze vector and 3 voice samples."""
    # Step 1: Capture gaze
    gaze = extract_gaze_with_preview()
    if gaze is not None:
        with open(GAZE_VECTOR_FILE, "w") as f:
            f.write(" ".join(map(str, gaze)))
        print("✅ Gaze vector saved.")
    else:
        print("❌ Failed to capture gaze vector. Please retry.")
        return

    # Step 2: Record 3 voice samples (matching authenticate_user.py glob pattern)
    print("\n🎤 Now record 3 voice samples. Say the SAME phrase each time.")
    print("   Suggested phrase: 'EyeVox open sesame'\n")
    for i in range(1, 4):
        sample_path = os.path.join(CREDENTIALS_DIR, f"voice_sample_{i}.wav")
        input(f"Press ENTER when ready for sample {i}...")
        record_voice_sample(sample_path, i)

    print("\n✅ Enrollment complete! You can now log in.")


if __name__ == "__main__":
    enroll_user()
