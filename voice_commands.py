import os
import sys
import time
import cv2
import subprocess
import pyautogui
import threading
import webbrowser
import speech_recognition as sr
import mediapipe as mp
import numpy as np
from collections import deque

# ✅ Path resolution
if getattr(sys, 'frozen', False):
    BASE_DIR = os.path.dirname(sys.executable)
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Initialize MediaPipe face mesh
mp_face_mesh = mp.solutions.face_mesh
face_mesh = mp_face_mesh.FaceMesh(
    static_image_mode=False, max_num_faces=1, refine_landmarks=True,
    min_detection_confidence=0.7, min_tracking_confidence=0.7)

# Screen dimensions
screen_width, screen_height = pyautogui.size()

# Disable PyAutoGUI fail-safe
pyautogui.FAILSAFE = False
pyautogui.PAUSE = 0.0

# ── Cursor stability settings (tune these to your preference) ──────────────
EMA_ALPHA      = 0.12   # Lower = smoother but more lag (range: 0.05–0.3)
DEAD_ZONE_PX   = 4      # Ignore movements smaller than this many pixels
HISTORY_SIZE   = 5      # Number of frames to average for stability
# ───────────────────────────────────────────────────────────────────────────

# All 5 iris landmark indices for each eye (more points = more stable)
LEFT_IRIS_IDX  = [468, 469, 470, 471, 472]
RIGHT_IRIS_IDX = [473, 474, 475, 476, 477]


class GazeSmoother:
    """
    Combines a rolling average buffer with Exponential Moving Average (EMA)
    and a dead zone to produce a stable, jitter-free cursor position.
    """
    def __init__(self, alpha=EMA_ALPHA, history=HISTORY_SIZE, dead_zone=DEAD_ZONE_PX):
        self.alpha      = alpha
        self.dead_zone  = dead_zone
        self.history    = deque(maxlen=history)
        self.smooth_x   = None
        self.smooth_y   = None

    def update(self, raw_x, raw_y):
        # 1. Add to rolling history buffer
        self.history.append((raw_x, raw_y))

        # 2. Average over the history buffer (reduces frame-to-frame noise)
        avg_x = sum(p[0] for p in self.history) / len(self.history)
        avg_y = sum(p[1] for p in self.history) / len(self.history)

        # 3. First frame — initialise EMA
        if self.smooth_x is None:
            self.smooth_x = avg_x
            self.smooth_y = avg_y
            return int(self.smooth_x), int(self.smooth_y)

        # 4. Apply EMA
        new_x = self.alpha * avg_x + (1 - self.alpha) * self.smooth_x
        new_y = self.alpha * avg_y + (1 - self.alpha) * self.smooth_y

        # 5. Dead zone — only update if movement exceeds threshold
        dx = abs(new_x - self.smooth_x)
        dy = abs(new_y - self.smooth_y)
        if dx > self.dead_zone or dy > self.dead_zone:
            self.smooth_x = new_x
            self.smooth_y = new_y

        return int(self.smooth_x), int(self.smooth_y)


class VoiceGazeController:
    def __init__(self):
        self.recognizer = sr.Recognizer()
        self.running    = True
        self.smoother   = GazeSmoother()          # ← stable cursor
        self.voice_thread = threading.Thread(
            target=self.listen_commands, daemon=True)
        self.voice_thread.start()

    # ──────────────────────────────────────────
    # Voice
    # ──────────────────────────────────────────

    def listen_commands(self):
        with sr.Microphone() as source:
            self.recognizer.adjust_for_ambient_noise(source, duration=1)
            print("🎤 Voice input ready. Say a command...")
            while self.running:
                try:
                    audio = self.recognizer.listen(
                        source, timeout=5, phrase_time_limit=5)
                    command = self.recognizer.recognize_google(audio).lower()
                    print(f"🗣️ Command: {command}")
                    self.process_command(command)
                except sr.WaitTimeoutError:
                    continue
                except sr.UnknownValueError:
                    continue
                except Exception as e:
                    print(f"🎤 Voice error: {e}")
                    continue

    def process_command(self, command):
        if command.startswith("open "):
            self.open_application(command[5:].strip())
        elif command.startswith("type "):
            self.type_text(command[5:].strip())
        elif command == "click":
            pyautogui.click()
            print("🖱️ Click!")
        elif command == "double click":
            pyautogui.doubleClick()
            print("🖱️ Double Click!")
        elif command == "right click":
            pyautogui.rightClick()
            print("🖱️ Right Click!")
        elif command == "scroll up":
            pyautogui.scroll(500)
            print("⬆️ Scroll Up")
        elif command == "scroll down":
            pyautogui.scroll(-500)
            print("⬇️ Scroll Down")
        elif command in ("exit", "quit", "stop"):
            print("👋 Exiting EyeVox...")
            self.running = False

    def open_application(self, app_name):
        app_name = app_name.lower()
        try:
            if app_name == "notepad":
                subprocess.Popen("notepad.exe")
            elif app_name in ("chrome", "google chrome"):
                subprocess.Popen("chrome.exe")
            elif app_name == "youtube":
                webbrowser.open("https://www.youtube.com")
            elif app_name == "google":
                webbrowser.open("https://www.google.com")
            else:
                webbrowser.open(f"https://www.google.com/search?q={app_name}")
                print(f"🔍 Searching Google for: {app_name}")
        except Exception as e:
            print(f"❌ Error opening {app_name}: {e}")

    def type_text(self, text):
        pyautogui.typewrite(text, interval=0.05)
        print(f"⌨️ Typed: {text}")

    # ──────────────────────────────────────────
    # Gaze Control
    # ──────────────────────────────────────────

    def run_gaze_control(self):
        cap = cv2.VideoCapture(0)
        if not cap.isOpened():
            print("❌ Cannot open camera.")
            return

        # Increase camera buffer to reduce latency
        cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)

        print("🧿 Gaze control active. Press 'Q' in the window to quit.")
        print(f"   Smoothing: EMA α={EMA_ALPHA}  Dead zone={DEAD_ZONE_PX}px  History={HISTORY_SIZE} frames")

        while self.running:
            success, frame = cap.read()
            if not success:
                continue

            frame = cv2.flip(frame, 1)   # mirror for natural feel
            h, w  = frame.shape[:2]
            rgb   = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            results = face_mesh.process(rgb)

            if results.multi_face_landmarks:
                landmarks = results.multi_face_landmarks[0].landmark

                # ── Average ALL 5 iris points per eye (much more stable than 1 point) ──
                left_pts  = np.array([[landmarks[i].x * w, landmarks[i].y * h]
                                       for i in LEFT_IRIS_IDX])
                right_pts = np.array([[landmarks[i].x * w, landmarks[i].y * h]
                                       for i in RIGHT_IRIS_IDX])

                left_center  = left_pts.mean(axis=0)
                right_center = right_pts.mean(axis=0)

                # Draw iris circles
                for pt in [left_center, right_center]:
                    cv2.circle(frame, (int(pt[0]), int(pt[1])), 8, (0, 255, 0), 2)

                # Average of both eyes
                raw_x = (left_center[0] + right_center[0]) / 2
                raw_y = (left_center[1] + right_center[1]) / 2

                # ── Map to screen coordinates ──────────────────────────────────────
                screen_x_raw = screen_width  * (raw_x / w)
                screen_y_raw = screen_height * (raw_y / h)

                # ── Apply smoothing (EMA + dead zone + history buffer) ──────────────
                screen_x, screen_y = self.smoother.update(screen_x_raw, screen_y_raw)

                pyautogui.moveTo(screen_x, screen_y)   # no duration= needed; smoother handles it

                # HUD overlay
                cv2.putText(frame, f"Cursor: ({screen_x}, {screen_y})",
                            (10, 55), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 1)

            cv2.putText(frame, "EyeVox - Gaze Control | Press Q to quit",
                        (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 200, 255), 2)
            cv2.imshow("EyeVox", frame)

            if cv2.waitKey(1) & 0xFF == ord('q'):
                self.running = False
                break

        cap.release()
        cv2.destroyAllWindows()
        print("🛑 Gaze control stopped.")


if __name__ == "__main__":
    print("🚀 Starting EyeVox...")
    controller = VoiceGazeController()
    controller.run_gaze_control()
