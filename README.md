# 👁️ EyeVox

EyeVox is a hands-free computer control system that combines **gaze + voice authentication** with **eye-controlled mouse movement** and **voice commands**. You enroll once with your gaze and voice, log in, and then control the cursor with your eyes and perform actions by speaking.

---

## ✨ Features

- **Two-factor biometric login**: gaze check (webcam) + voice check (microphone)
- **Eye-controlled cursor** using MediaPipe iris tracking
- **Smooth cursor movement**: rolling average + exponential moving average (EMA) + dead zone
- **Voice commands**: open apps, type text, click, scroll, and more
- **Voice-activated GUI**: say "sign up" or "log in" on the home screen
- **Dark Tkinter GUI** for sign up / log in
- Works as a plain `.py` project or a frozen `.exe` (PyInstaller-compatible path handling)

---

## 📁 Project Structure

```
EyeVox/
├── main_gui.py                        # Main entry point (Tkinter GUI)
├── authenticate_user.py               # Gaze + voice authentication
├── enroll_user.py                     # Gaze + voice enrollment
├── voice_commands.py                  # Main app: gaze cursor + voice commands (MediaPipe)
├── gaze_controller.py                 # Alternative dlib-based implementation (optional)
├── generate_gaze_vector_from_image.py # Create gaze vector from a photo (optional)
├── requirements.txt
├── SETUP_GUIDE.md
└── credentials/                       # Created automatically
    ├── gaze_vector.txt
    ├── voice_sample_1.wav
    ├── voice_sample_2.wav
    ├── voice_sample_3.wav
    └── voice_input.wav                # Temporary login recording
```

---

## 🧰 Requirements

- **Python 3.10** (MediaPipe has issues with 3.12+)
- A **webcam** and **microphone**
- **Internet connection** (speech recognition uses Google's free web API)
- Windows is the primary target (`notepad.exe`, `chrome.exe` commands); the rest is cross-platform

### Python packages

| Package | Purpose |
|---|---|
| `opencv-python` | Camera capture and preview windows |
| `mediapipe` | Face mesh and iris landmark detection |
| `numpy`, `scipy` | Math and WAV reading, cosine similarity |
| `sounddevice`, `wavio` | Recording and saving audio |
| `SpeechRecognition` | Voice command recognition |
| `pyautogui` | Mouse, keyboard, and scroll control |
| `dlib` *(optional)* | Only for `gaze_controller.py` (needs `cmake`) |

---

## 🚀 Installation

```bash
# 1. Create a virtual environment
python -m venv venv

# 2. Activate it
venv\Scripts\activate            # Windows
source venv/bin/activate         # Mac/Linux

# 3. Install dependencies
pip install --upgrade pip
pip install -r requirements.txt
```

**PyAudio / PortAudio error?**

```bash
pip install pipwin
pipwin install pyaudio
```

---

## ▶️ Usage

### 1. Start the app

```bash
python main_gui.py
```

A window opens with **Log In**, **Sign Up**, and **Exit** buttons. You can also say **"sign up"** or **"log in"**.

### 2. Sign up (enroll) — required first

1. Click **📝 Sign Up** (or say "sign up").
2. A camera window opens. **Look straight at the camera** for 5 seconds.
3. Record **3 voice samples**: press ENTER in the terminal before each one and say the **same phrase** every time (e.g. `EyeVox open sesame`).
4. Credentials are saved in the `credentials/` folder.

### 3. Log in

1. Click **🔒 Log In** (or say "log in").
2. Look at the camera the same way you did during enrollment.
3. Say your enrollment phrase when prompted.
4. If both checks pass, access is granted and `voice_commands.py` launches automatically.

### 4. Control your computer

Move your gaze to move the cursor, and use voice commands:

| Voice command | Action |
|---|---|
| `open youtube` | Opens YouTube in the browser |
| `open notepad` | Opens Notepad |
| `open chrome` / `open google chrome` | Opens Chrome |
| `open google` | Opens google.com |
| `open <anything else>` | Google-searches that term |
| `type <text>` | Types the text at the cursor |
| `click` | Left click |
| `double click` | Double click |
| `right click` | Right click |
| `scroll up` / `scroll down` | Scrolls the page |
| `exit` / `quit` / `stop` | Stops EyeVox |

Press **Q** in the EyeVox camera window to quit.

---

## ⚙️ Configuration

### Authentication thresholds (`authenticate_user.py`)

```python
GAZE_THRESHOLD  = 0.85
VOICE_THRESHOLD = 0.85
```

Lower these (e.g. to `0.75`) if you get denied too often. Raising them makes login stricter.

### Cursor smoothing (`voice_commands.py`)

```python
EMA_ALPHA    = 0.12   # Lower = smoother but laggier (0.05–0.3)
DEAD_ZONE_PX = 4      # Ignore movements smaller than this
HISTORY_SIZE = 5      # Frames averaged for stability
```

### Camera index

If the camera isn't found, change `cv2.VideoCapture(0)` to `cv2.VideoCapture(1)` in the scripts.

---

## 🔧 Optional Scripts

**`generate_gaze_vector_from_image.py`** — create the gaze vector from a photo instead of live enrollment. Place a photo named `gaze_reference.jpg` in `credentials/`, then run:

```bash
python generate_gaze_vector_from_image.py
```

**`gaze_controller.py`** — an alternative gaze + voice controller using dlib (eye-aspect-ratio double-blink click). Requires `shape_predictor_68_face_landmarks.dat` in the project folder
([download](http://dlib.net/files/shape_predictor_68_face_landmarks.dat.bz2)), and `pip install cmake dlib`. The main app does **not** use this file.

---

## ❗ Troubleshooting

| Problem | Fix |
|---|---|
| `ModuleNotFoundError: mediapipe` | `pip install mediapipe` (use Python 3.10) |
| `sounddevice` / `wavio` errors | `pip install sounddevice wavio` |
| `No module named 'speech_recognition'` | `pip install SpeechRecognition` |
| Camera not found | Close other apps using the webcam; try camera index `1` |
| Microphone not working | Windows: Settings → Privacy → Microphone → allow apps; set a default mic |
| Login keeps failing | Re-enroll in the same lighting, distance, and with a consistent voice volume; or lower the thresholds |
| Voice commands not recognized | Check your internet connection (Google speech API) and mic input |

---

## ⚠️ Known Limitations

- **Not production-grade security.** The gaze check compares iris positions (where the eyes are in the frame), not a unique identity, and the voice check compares raw waveforms with cosine similarity, which is sensitive to timing and volume. Treat EyeVox as a demo/prototype, not a real security system.
- **Gaze vector formats differ.** `enroll_user.py` stores normalized coordinates, while `generate_gaze_vector_from_image.py` stores pixel coordinates (with different iris index grouping). Use one method consistently and don't mix them.
- **Speech recognition needs internet** (`recognize_google`).
- **Default `credentials/` dummy files:** `authenticate_user.py` creates placeholder credentials if none exist, so always enroll before logging in.
- The `open chrome` and `open notepad` commands are Windows-specific.

---

## 📜 License

Add your preferred license here (e.g. MIT).
