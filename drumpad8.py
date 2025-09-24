import serial
import threading
import pygame
import time
import sounddevice as sd
import numpy as np
import queue
import wave
import requests
import os
import datetime
import socketio   # 🔹 เพิ่ม SocketIO client

# ====== CONFIG ======
SERIAL_PORT_DRUM = "/dev/ttyACM0"
SERIAL_PORT_CTRL = "/dev/ttyACM1"
BAUD_RATE = 115200
UPLOAD_URL = "https://drum-cloud-server.onrender.com/upload"
SOCKET_URL = "https://drum-cloud-server.onrender.com"  # 🔹 Server SocketIO
UPLOAD_FOLDER = "./uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# ====== DRUM MAP ======
DRUM_MAP = {
    "HIT": "snare.wav",
    "HIT1": "O_hihat.wav",
    "HIT1-2": "C_hihat.wav",
    "HIT3": "tom.wav",
    "HIT4": "tom2.wav",
    "HIT5": "ride.wav",
    "HIT6": "crash.wav",
    "KICK": "kick.wav"
}

# ====== INIT PYGAME ======
pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=256)
pygame.mixer.set_num_channels(32)
SOUNDS = {}
for key, filename in DRUM_MAP.items():
    try:
        SOUNDS[key] = pygame.mixer.Sound(filename)
    except:
        print(f"Error loading {filename}")

try:
    METRONOME = pygame.mixer.Sound("click.wav")
except:
    METRONOME = None

# ====== GLOBAL ======
current_channel = 0
hihat_channel = pygame.mixer.Channel(31)
VOLUME = [50]*6
BPM = 120
MODE = 2
isRecording = False
record_q = queue.Queue()
FILENAME = None

# ====== SocketIO Client ======
sio = socketio.Client()

try:
    sio.connect(SOCKET_URL)
    print("✅ Connected to server socket")
except Exception as e:
    print("⚠️ Could not connect socket:", e)

# ====== Play Sound ======
def play_sound(key):
    global current_channel
    if key not in SOUNDS:
        return
    sound = SOUNDS[key]
    drum_index_map = {"HIT":0, "HIT1":1, "HIT1-2":1, "HIT3":2, "HIT4":3, "HIT5":4, "KICK":5}
    idx = drum_index_map.get(key, 0)
    sound.set_volume(VOLUME[idx]/100.0)
    if key == "HIT1":
        if hihat_channel.get_busy():
            hihat_channel.stop()
        hihat_channel.play(sound)
    elif key == "HIT1-2":
        hihat_channel.play(sound)
    else:
        pygame.mixer.Channel(current_channel).play(sound)
        current_channel = (current_channel + 1) % (pygame.mixer.get_num_channels() - 1)

# ====== Serial Drum ======
def serial_worker_drum(port, baud, mapping):
    try:
        ser = serial.Serial(port, baud, timeout=1)
        while True:
            line = ser.readline().decode("utf-8", errors="ignore").strip()
            if line in mapping:
                play_sound(line)
                # 🔹 ส่ง event ไป server realtime
                try:
                    sio.emit("drum_hit", {"note": line, "time": time.time()*1000})
                except:
                    pass
    except Exception as e:
        print(f"Drum serial error: {e}")

# ====== Serial Ctrl ======
def serial_worker_ctrl(port, baud):
    global VOLUME, BPM, MODE, isRecording, FILENAME
    try:
        ser = serial.Serial(port, baud, timeout=1)
        while True:
            line = ser.readline().decode("utf-8", errors="ignore").strip()
            if line.startswith("VOLUME:"):
                try:
                    idx_val = line[7:].split("=")
                    idx = int(idx_val[0])
                    val = int(idx_val[1])
                    if 0 <= idx < 6:
                        VOLUME[idx] = val
                except: pass
            elif line.startswith("BPM:"):
                try: BPM = int(line[4:])
                except: pass
            elif line.startswith("Mode="):
                try: MODE = int(line[5:])
                except: pass
            elif line == "Recording Started":
                isRecording = True
                FILENAME = os.path.join(UPLOAD_FOLDER, f"recording_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.wav")
                print("Recording started ->", FILENAME)
            elif line == "Recording Stopped":
                isRecording = False
                print("Recording stopped")
    except Exception as e:
        print(f"Ctrl serial error: {e}")

# ====== Recording Worker ======
def audio_callback(indata, frames, time_, status):
    if isRecording:
        record_q.put(indata.copy())

def record_worker():
    global isRecording, FILENAME
    with sd.InputStream(samplerate=44100, channels=1, dtype='float32', callback=audio_callback):
        while True:
            if isRecording and FILENAME:
                frames = []
                while isRecording:
                    try: frames.append(record_q.get(timeout=0.1))
                    except queue.Empty: pass
                frames_int16 = np.concatenate(frames)
                frames_int16 = (frames_int16 * 32767).astype(np.int16)
                wf = wave.open(FILENAME, 'wb')
                wf.setnchannels(1)
                wf.setsampwidth(2)
                wf.setframerate(44100)
                wf.writeframes(frames_int16.tobytes())
                wf.close()
                print(f"Recording saved: {FILENAME}")
                upload_file(FILENAME)
            else:
                time.sleep(0.1)

# ====== Upload File ======
def upload_file(filepath):
    try:
        with open(filepath, 'rb') as f:
            r = requests.post(UPLOAD_URL, files={'file': f})
        print("Upload response:", r.text)
    except Exception as e:
        print("Upload failed:", e)

# ====== Upload Existing Files ======
def upload_existing(folder=UPLOAD_FOLDER):
    for fname in os.listdir(folder):
        if fname.endswith(".wav"):
            filepath = os.path.join(folder, fname)
            upload_file(filepath)

# ====== Metronome ======
def metronome_worker():
    while True:
        if MODE == 1 and METRONOME is not None:
            start = time.time()
            METRONOME.play()
            elapsed = time.time() - start
            time.sleep(max(0, 60.0 / BPM - elapsed))
        else:
            time.sleep(0.1)

# ====== Main ======
def main():
    upload_existing(UPLOAD_FOLDER)
    threading.Thread(target=serial_worker_drum, args=(SERIAL_PORT_DRUM, BAUD_RATE, DRUM_MAP), daemon=True).start()
    threading.Thread(target=serial_worker_ctrl, args=(SERIAL_PORT_CTRL, BAUD_RATE), daemon=True).start()
    threading.Thread(target=metronome_worker, daemon=True).start()
    threading.Thread(target=record_worker, daemon=True).start()

    try:
        while True:
            print(f"Mode={MODE}, BPM={BPM}, Volumes={VOLUME}, Recording={isRecording}")
            time.sleep(2)
    except KeyboardInterrupt:
        print("Program terminated")
    finally:
        pygame.mixer.quit()

if __name__ == "__main__":
    main()

