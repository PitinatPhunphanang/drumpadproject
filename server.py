from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import os

# ===== Config =====
UPLOAD_FOLDER = os.path.abspath("./uploads")
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

app = Flask(__name__)
CORS(app)


# ===== Upload File =====
@app.route('/upload', methods=['POST'])
def upload():
    if 'file' not in request.files:
        return jsonify({"error": "file not found"}), 400
    f = request.files['file']
    save_path = os.path.join(UPLOAD_FOLDER, f.filename)
    f.save(save_path)
    return jsonify({"status": "file saved", "url": f"/uploads/{f.filename}"})


# ===== Serve Uploaded File =====
@app.route('/uploads/<filename>')
def uploaded_file(filename):
    return send_from_directory(UPLOAD_FOLDER, filename)


# ===== List Files (JSON) =====
@app.route('/list')
def list_files():
    files = [f for f in os.listdir(UPLOAD_FOLDER) if f.endswith(".wav")]
    return jsonify(files)


# ===== HTML Page with Audio Players =====
@app.route('/')
def index():
    files = [f for f in os.listdir(UPLOAD_FOLDER) if f.endswith(".wav")]
    file_list_html = ""
    for f in files:
        file_list_html += f"""
        <li>
            {f}<br>
            <audio controls>
                <source src="/uploads/{f}" type="audio/wav">
                Your browser does not support the audio element.
            </audio>
        </li>
        """
    return f"""
    <html>
    <head>
        <title>Drum Recordings</title>
    </head>
    <body style="font-family: sans-serif; padding: 20px;">
        <h1>🥁 Drum Recordings</h1>
        <p>ไฟล์เสียงทั้งหมดที่อัปโหลด:</p>
        <ul>
            {file_list_html if file_list_html else "<li>ยังไม่มีไฟล์</li>"}
        </ul>
    </body>
    </html>
    """


# ===== Main =====
if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
