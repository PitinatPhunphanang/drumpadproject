from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import os
import sounddevice as sd
import wave
import threading

# ===== Config =====
UPLOAD_FOLDER = os.path.abspath("./uploads")
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

app = Flask(__name__)
CORS(app)

recording = False
filename = ""

# ===== Function: Record Audio =====
def record_audio(file_path, duration):
    global recording
    fs = 44100
    recording = True
    print(f"Recording started for {duration} seconds...")
    audio = sd.rec(int(duration*fs), samplerate=fs, channels=2)
    sd.wait()
    wf = wave.open(file_path, 'wb')
    wf.setnchannels(2)
    wf.setsampwidth(2)
    wf.setframerate(fs)
    wf.writeframes(audio.tobytes())
    wf.close()
    recording = False
    print("Recording stopped.")

# ===== Routes =====
@app.route('/start_record', methods=['POST'])
def start_record():
    global filename
    duration = int(request.json.get("duration", 10))
    filename = os.path.join(UPLOAD_FOLDER, "recorded.wav")
    threading.Thread(target=record_audio, args=(filename, duration), daemon=True).start()
    return jsonify({"status": "recording started", "file": filename})

@app.route('/stop_record', methods=['POST'])
def stop_record():
    # Recording auto stops after duration
    return jsonify({"status": "recording stopped", "file": filename})

@app.route('/upload', methods=['POST'])
def upload():
    if 'file' not in request.files:
        return jsonify({"error": "file not found"}), 400
    f = request.files['file']
    save_path = os.path.join(UPLOAD_FOLDER, f.filename)
    f.save(save_path)
    return jsonify({"status": "file saved", "file": save_path})

# ===== Serve static files (for listening) =====
@app.route('/uploads/<filename>')
def uploaded_file(filename):
    return send_from_directory(UPLOAD_FOLDER, filename)

# ===== Main =====
if __name__ == "__main__":
    # ใช้ PORT ที่ Cloud กำหนด ถ้าไม่มีใช้ 5000
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)

