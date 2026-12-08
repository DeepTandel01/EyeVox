# EyeVox – Complete Setup & Run Guide (VS Code)

---

## 📁 Step 1: Create Your Project Folder

1. Create a folder anywhere, e.g. `C:\Projects\EyeVox`
2. Copy **all the fixed `.py` files** into this folder:
   - `main_gui.py`
   - `authenticate_user.py`
   - `enroll_user.py`
   - `voice_commands.py`
   - `gaze_controller.py`
   - `generate_gaze_vector_from_image.py`
   - `requirements.txt`

---

## 🐍 Step 2: Install Python 3.10

> ⚠️ Use **Python 3.10** (not 3.12+). MediaPipe has issues with newer Python.

1. Download from: https://www.python.org/downloads/release/python-31011/
2. During install, **check "Add Python to PATH"**
3. Verify: open Terminal and run:
   ```
   python --version
   ```
   Should show `Python 3.10.x`

---

## 💻 Step 3: Open in VS Code

1. Open VS Code
2. Go to **File → Open Folder** → select your `EyeVox` folder
3. Open the built-in terminal: **Terminal → New Terminal**

---

## 🌐 Step 4: Create a Virtual Environment

Run these commands in the VS Code terminal:

```bash
python -m venv venv
```

Activate it:
- **Windows:**  `venv\Scripts\activate`
- **Mac/Linux:** `source venv/bin/activate`

You'll see `(venv)` appear in the terminal prompt.

---

## 📦 Step 5: Install All Dependencies

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

Wait for everything to finish (may take 2-3 minutes).

### If you get a PyAudio/PortAudio error:
```bash
pip install pipwin
pipwin install pyaudio
```

---

## ▶️ Step 6: Run the App

```bash
python main_gui.py
```

A window will appear with **Log In**, **Sign Up**, and **Exit** buttons.

---

## 🔑 Step 7: First-Time Setup — Sign Up (Enroll)

**You MUST enroll before logging in.**

1. Click **📝 Sign Up** (or say "sign up")
2. A camera window opens — **look straight at the camera** for 5 seconds
3. After the camera closes, you'll be asked to record **3 voice samples**
4. Press ENTER before each sample
5. Say the **same phrase** each time, e.g.: `EyeVox open sesame`
6. After 3 samples, enrollment is complete ✅

---

## 🔐 Step 8: Log In

1. Click **🔒 Log In** (or say "log in")
2. **Look at the camera** the same way you did during enrollment
3. When asked, **say your phrase** into the mic
4. If both match → ✅ Access Granted, EyeVox gaze control launches
5. If denied → try again (make sure lighting and position are similar to enrollment)

---

## 🧿 Step 9: Using EyeVox (After Login)

Once logged in, `voice_commands.py` launches automatically:

| Voice Command | Action |
|---|---|
| `open youtube` | Opens YouTube in browser |
| `open notepad` | Opens Notepad |
| `open chrome` | Opens Chrome |
| `open [anything]` | Google searches it |
| `type hello world` | Types text at cursor |
| `click` | Left click |
| `double click` | Double click |
| `right click` | Right click |
| `scroll up` | Scrolls up |
| `scroll down` | Scrolls down |
| `exit` | Stops EyeVox |

**Your eyes control the mouse cursor.** Move your gaze to move the pointer.

Press **Q** in the EyeVox camera window to quit.

---

## ❗ Common Errors & Fixes

### `ModuleNotFoundError: No module named 'mediapipe'`
```bash
pip install mediapipe
```

### `sounddevice` or `wavio` error
```bash
pip install sounddevice wavio
```

### `No module named 'speech_recognition'`
```bash
pip install SpeechRecognition
```

### Camera not found / `cv2.VideoCapture(0)` fails
- Make sure your webcam is plugged in and not used by another app
- Try changing `cv2.VideoCapture(0)` to `cv2.VideoCapture(1)` in the scripts

### Voice recording doesn't work
- Check Windows microphone permissions: Settings → Privacy → Microphone → Allow apps
- Make sure your default microphone is set in Windows Sound settings

### Gaze similarity always low (< 0.85)
- Re-enroll in **same lighting conditions**
- Sit at the **same distance** from the camera
- Lower the threshold in `authenticate_user.py`: change `GAZE_THRESHOLD = 0.85` to `0.75`

### Voice similarity always low (< 0.85)
- Re-enroll your voice samples
- Speak **clearly** and at **consistent volume**
- Lower `VOICE_THRESHOLD = 0.85` to `0.75` if needed

---

## 📂 Folder Structure After Setup

```
EyeVox/
├── main_gui.py
├── authenticate_user.py
├── enroll_user.py
├── voice_commands.py
├── gaze_controller.py
├── generate_gaze_vector_from_image.py
├── requirements.txt
├── credentials/           ← created automatically after Sign Up
│   ├── gaze_vector.txt
│   ├── voice_sample_1.wav
│   ├── voice_sample_2.wav
│   └── voice_sample_3.wav
└── venv/
```

---

## ✅ Quick Command Summary

```bash
# One-time setup
python -m venv venv
venv\Scripts\activate        # Windows
pip install -r requirements.txt

# Run the app
python main_gui.py
```
