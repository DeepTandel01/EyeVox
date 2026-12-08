import tkinter as tk
from tkinter import messagebox
import threading
import subprocess
import sys
import os
import time
import speech_recognition as sr

import authenticate_user as auth_module

# ✅ Path resolution
if getattr(sys, 'frozen', False):
    BASE_DIR = os.path.dirname(sys.executable)
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))


# ──────────────────────────────────────────────
# GUI Handlers
# ──────────────────────────────────────────────

def handle_authenticate():
    """Run authentication in a background thread so GUI stays responsive."""
    status_label.config(text="🔍 Authenticating...", fg="yellow")
    app.update()

    def _auth():
        success, gaze_score, voice_score = auth_module.authenticate()
        if success:
            app.after(0, lambda: _on_auth_success(gaze_score, voice_score))
        else:
            app.after(0, lambda: _on_auth_fail(gaze_score, voice_score))

    threading.Thread(target=_auth, daemon=True).start()


def _on_auth_success(gaze_score, voice_score):
    status_label.config(text="✅ Access Granted!", fg="lime")
    messagebox.showinfo("Access Granted",
                        f"Gaze Match: {gaze_score:.2f}\nVoice Match: {voice_score:.2f}")
    app.iconify()  # minimize window


def _on_auth_fail(gaze_score, voice_score):
    status_label.config(text="❌ Access Denied!", fg="red")
    messagebox.showerror("Access Denied",
                         f"Gaze Match: {gaze_score:.2f}\nVoice Match: {voice_score:.2f}")


def register_credentials():
    """Run enroll_user.py as a subprocess."""
    status_label.config(text="📝 Registering credentials...", fg="yellow")
    app.update()

    def _enroll():
        enroll_path = os.path.join(BASE_DIR, "enroll_user.py")
        try:
            subprocess.run([sys.executable, enroll_path], check=True)
            app.after(0, lambda: _on_enroll_success())
        except subprocess.CalledProcessError:
            app.after(0, lambda: _on_enroll_fail())

    threading.Thread(target=_enroll, daemon=True).start()


def _on_enroll_success():
    status_label.config(text="✅ Credentials Registered", fg="lime")
    messagebox.showinfo("Success", "Gaze and voice credentials registered!\nYou can now log in.")


def _on_enroll_fail():
    status_label.config(text="❌ Registration Failed", fg="red")
    messagebox.showerror("Failed", "Could not register credentials.\nCheck the terminal for details.")


# ──────────────────────────────────────────────
# Background Voice Command Listener (before auth)
# ──────────────────────────────────────────────

def listen_for_commands():
    """Listen for 'sign up' or 'log in' voice triggers."""
    recognizer = sr.Recognizer()
    mic = sr.Microphone()

    with mic as source:
        recognizer.adjust_for_ambient_noise(source, duration=1)

    while True:
        try:
            with mic as source:
                audio = recognizer.listen(source, timeout=5, phrase_time_limit=4)
            command = recognizer.recognize_google(audio).lower()
            print(f"🗣️ Heard: {command}")

            if "sign up" in command:
                app.after(0, lambda: status_label.config(
                    text="🗣️ Heard: Sign up", fg="cyan"))
                app.after(0, register_credentials)

            elif "log in" in command or "login" in command:
                app.after(0, lambda: status_label.config(
                    text="🗣️ Heard: Log in", fg="cyan"))
                app.after(0, handle_authenticate)

        except sr.WaitTimeoutError:
            continue
        except sr.UnknownValueError:
            continue
        except Exception as e:
            print(f"🎤 Voice error: {e}")
            continue


# ──────────────────────────────────────────────
# Build GUI
# ──────────────────────────────────────────────

app = tk.Tk()
app.title("EyeVox Access Portal")
app.geometry("380x320")
app.configure(bg="black")
app.resizable(False, False)

tk.Label(app, text="👁️ EyeVox",
         font=("Arial", 28, "bold"), fg="cyan", bg="black").pack(pady=20)

auth_button = tk.Button(app, text="🔒 Log In",
                        command=handle_authenticate,
                        bg="#007bff", fg="white",
                        font=("Arial", 14), width=20)
auth_button.pack(pady=8)

register_button = tk.Button(app, text="📝 Sign Up",
                             command=register_credentials,
                             bg="#28a745", fg="white",
                             font=("Arial", 14), width=20)
register_button.pack(pady=5)

exit_button = tk.Button(app, text="❌ Exit",
                        command=app.quit,
                        bg="#dc3545", fg="white",
                        font=("Arial", 14), width=20)
exit_button.pack(pady=8)

status_label = tk.Label(app, text="🎤 Say 'Sign up' or 'Log in'",
                        font=("Arial", 12), fg="white", bg="black")
status_label.pack(pady=10)

# Start background voice listener
threading.Thread(target=listen_for_commands, daemon=True).start()

app.mainloop()
