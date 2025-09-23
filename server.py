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

# ===== HTML Page with Audio Players (Bootstrap UI) =====
@app.route('/')
def index():
    files = [f for f in os.listdir(UPLOAD_FOLDER) if f.endswith(".wav")]
    files.sort(reverse=True)

    file_list_html = ""
    for f in files:
        file_list_html += f"""
        <div class="col-12 col-md-6 col-lg-4">
            <div class="card shadow-sm mb-3">
                <div class="card-body">
                    <h6 class="card-title">{f}</h6>
                    <audio controls class="w-100">
                        <source src="/uploads/{f}" type="audio/wav">
                        Your browser does not support the audio element.
                    </audio>
                    <a href="/uploads/{f}" download class="btn btn-sm btn-outline-primary mt-2">⬇️ ดาวน์โหลด</a>
                </div>
            </div>
        </div>
        """

    return f"""
    <!DOCTYPE html>
    <html lang="th">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1">
        <title>🥁 Drum Recordings</title>
        <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.2/dist/css/bootstrap.min.css" rel="stylesheet">
        <style>
            body {{ background:#f8f9fa; font-family: 'Prompt', sans-serif; }}
            h1 {{ margin:20px 0; text-align:center; color:#dc3545; }}
        </style>
    </head>
    <body class="container py-4">
        <h1>🥁 Drum Recordings</h1>
        <div class="row">
            {file_list_html if file_list_html else "<p class='text-center text-muted'>ยังไม่มีไฟล์</p>"}
        </div>
        <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.2/dist/js/bootstrap.bundle.min.js"></script>
    </body>
    </html>
    """

# ===== Main =====
if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
