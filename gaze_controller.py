"""
gaze_controller.py  –  Standalone gaze + voice controller (uses dlib).
Note: For the main EyeVox app, voice_commands.py (MediaPipe-based) is used.
      This file is kept as an alternative dlib-based implementation.
"""

import cv2
import dlib
import pyautogui
import speech_recognition as sr
import subprocess
import webbrowser
import threading
import time
import os
import sys

# ─── Model path ────────────────────────────────────────────────────────────────
if getattr(sys, 'frozen', False):
    BASE_DIR = os.path.dirname(sys.executable)
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))

PREDICTOR_PATH = os.path.join(BASE_DIR, "shape_predictor_68_face_landmarks.dat")

if not os.path.exists(PREDICTOR_PATH):
    print("❌ shape_predictor_68_face_landmarks.dat not found!")
    print("   Download it from: http://dlib.net/files/shape_predictor_68_face_landmarks.dat.bz2")
    print("   Extract and place it in the same folder as this script.")
    sys.exit(1)

predictor = dlib.shape_predictor(PREDICTOR_PATH)
detector  = dlib.get_frontal_face_detector()

screen_width, screen_height = pyautogui.size()
pyautogui.FAILSAFE = False
pyautogui.PAUSE    = 0.0

cap = cv2.VideoCapture(0)


def eye_aspect_ratio(landmarks, left_indices, right_indices):
    """
    Compute a simple EAR (Eye Aspect Ratio).
    left_indices / right_indices: 6 landmark indices per eye
      [outer, top-outer, top-inner, inner, bot-inner, bot-outer]
    """
    def _ear(pts):
        # vertical distances
        v1 = abs(pts[1].y - pts[5].y)
        v2 = abs(pts[2].y - pts[4].y)
        # horizontal distance
        h  = abs(pts[0].x - pts[3].x)
        return (v1 + v2) / (2.0 * h + 1e-6)

    left_pts  = [landmarks.part(i) for i in left_indices]
    right_pts = [landmarks.part(i) for i in right_indices]
    return _ear(left_pts), _ear(right_pts)


# dlib 68-point eye landmark indices
LEFT_EYE_IDX  = [36, 37, 38, 39, 40, 41]
RIGHT_EYE_IDX = [42, 43, 44, 45, 46, 47]
EAR_THRESHOLD = 0.20
BLINK_CONSEC_FRAMES = 2


class VoiceGazeController:
    def __init__(self):
        self.recognizer  = sr.Recognizer()
        self.running     = True
        self.blink_count = 0
        self.blink_frames = 0
        self.start_voice_thread()

    def start_voice_thread(self):
        threading.Thread(target=self.listen_commands, daemon=True).start()

    def listen_commands(self):
        with sr.Microphone() as source:
            self.recognizer.adjust_for_ambient_noise(source)
            print("🎤 Voice input ready.")
            while self.running:
                try:
                    audio   = self.recognizer.listen(source, timeout=5, phrase_time_limit=5)
                    command = self.recognizer.recognize_google(audio).lower()
                    print(f"🗣️ {command}")
                    self.process_command(command)
                except sr.WaitTimeoutError:
                    continue
                except sr.UnknownValueError:
                    continue
                except Exception as e:
                    print(f"🎤 Error: {e}")

    def process_command(self, command):
        if command.startswith("open "):
            self.open_application(command[5:])
        elif command.startswith("type "):
            pyautogui.typewrite(command[5:], interval=0.05)
        elif command == "click":
            pyautogui.click()
        elif command in ("exit", "quit"):
            self.running = False

    def open_application(self, app_name):
        app_name = app_name.lower().strip()
        try:
            if app_name == "notepad":
                subprocess.Popen("notepad.exe")
            elif app_name == "youtube":
                webbrowser.open("https://www.youtube.com")
            elif app_name == "chrome":
                subprocess.Popen("chrome.exe")
            else:
                webbrowser.open(f"https://www.google.com/search?q={app_name}")
        except Exception as e:
            print(f"❌ {e}")

    def run_gaze_control(self):
        print("🧿 Gaze control active (dlib). Press Q to quit.")
        while self.running:
            ret, frame = cap.read()
            if not ret:
                print("❌ Camera error.")
                break

            frame = cv2.flip(frame, 1)
            gray  = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            faces = detector(gray)

            for face in faces:
                landmarks = predictor(gray, face)

                left_ear, right_ear = eye_aspect_ratio(
                    landmarks, LEFT_EYE_IDX, RIGHT_EYE_IDX)
                avg_ear = (left_ear + right_ear) / 2.0

                if avg_ear < EAR_THRESHOLD:
                    self.blink_frames += 1
                else:
                    if self.blink_frames >= BLINK_CONSEC_FRAMES:
                        self.blink_count += 1
                        print(f"👁️ Blink #{self.blink_count}")
                        if self.blink_count >= 2:
                            pyautogui.click()
                            print("🖱️ Double-blink click!")
                            self.blink_count = 0
                    self.blink_frames = 0

                # Move cursor using midpoint of both eye outer corners
                eye_center_x = (landmarks.part(36).x + landmarks.part(45).x) // 2
                eye_center_y = (landmarks.part(37).y + landmarks.part(44).y) // 2

                cursor_x = int(eye_center_x / frame.shape[1] * screen_width)
                cursor_y = int(eye_center_y / frame.shape[0] * screen_height)
                pyautogui.moveTo(cursor_x, cursor_y, duration=0.05)

            cv2.imshow("Gaze Control (dlib)", frame)
            if cv2.waitKey(1) & 0xFF == ord('q'):
                break

        cap.release()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    controller = VoiceGazeController()
    controller.run_gaze_control()
