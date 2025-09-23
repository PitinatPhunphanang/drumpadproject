from flask import Flask, request, jsonify, send_from_directory, render_template_string
from flask_cors import CORS
import os

UPLOAD_FOLDER = os.path.abspath("./uploads")
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

app = Flask(__name__)
CORS(app)

# ===== Routes =====
@app.route('/upload', methods=['POST'])
def upload():
    if 'file' not in request.files:
        return jsonify({"error": "file not found"}), 400
    f = request.files['file']
    save_path = os.path.join(UPLOAD_FOLDER, f.filename)
    f.save(save_path)
    return jsonify({"status": "file saved", "url": f"/uploads/{f.filename}"})

@app.route('/uploads/<filename>')
def uploaded_file(filename):
    return send_from_directory(UPLOAD_FOLDER, filename)

# ===== UI หน้าเว็บแสดงไฟล์ =====
@app.route('/')
def index():
    files = os.listdir(UPLOAD_FOLDER)
    file_list = "".join(
        [f'<li>{f} <audio controls src="/uploads/{f}"></audio></li>' for f in files]
    )

    html = f"""
    <html>
    <head><title>Drum Cloud Player</title></head>
    <body>
        <h1>🎵 Drum Recordings</h1>
        <ul>
            {file_list if files else "<p>No recordings yet</p>"}
        </ul>
    </body>
    </html>
    """
    return render_template_string(html)

# ===== Main =====
if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
