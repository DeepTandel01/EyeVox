"""
generate_gaze_vector_from_image.py
Generates a gaze vector from a reference image and saves it to credentials/.
Use this if you have a photo instead of using the live enrollment (enroll_user.py).
"""

import cv2
import mediapipe as mp
import numpy as np
import os
import sys

# ✅ Path resolution
if getattr(sys, 'frozen', False):
    BASE_DIR = os.path.dirname(sys.executable)
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))

CREDENTIALS_DIR = os.path.join(BASE_DIR, "credentials")
GAZE_VECTOR_FILE = os.path.join(CREDENTIALS_DIR, "gaze_vector.txt")
REFERENCE_IMAGE  = os.path.join(CREDENTIALS_DIR, "gaze_reference.jpg")

os.makedirs(CREDENTIALS_DIR, exist_ok=True)

# Load image
img = cv2.imread(REFERENCE_IMAGE)
if img is None:
    print(f"❌ Could not load image: {REFERENCE_IMAGE}")
    print("   Place a photo named 'gaze_reference.jpg' in the credentials/ folder.")
    sys.exit(1)

# Process with MediaPipe
mp_face_mesh = mp.solutions.face_mesh
face_mesh = mp_face_mesh.FaceMesh(
    static_image_mode=True, max_num_faces=1, refine_landmarks=True)

rgb_img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
results = face_mesh.process(rgb_img)

if not results.multi_face_landmarks:
    print("❌ No face detected in the reference image.")
    sys.exit(1)

landmarks    = results.multi_face_landmarks[0].landmark
image_height, image_width = img.shape[:2]


def get_iris_center(landmark_indices):
    coords = np.array([
        [landmarks[i].x * image_width, landmarks[i].y * image_height]
        for i in landmark_indices
    ])
    return np.mean(coords, axis=0)


LEFT_IRIS  = [474, 475, 476, 477]
RIGHT_IRIS = [469, 470, 471, 472]

left_center  = get_iris_center(LEFT_IRIS)
right_center = get_iris_center(RIGHT_IRIS)
gaze_vector  = np.concatenate((left_center, right_center))

np.savetxt(GAZE_VECTOR_FILE, gaze_vector)
print(f"✅ Gaze vector saved to: {GAZE_VECTOR_FILE}")
print(f"   Values: {gaze_vector}")
