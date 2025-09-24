from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import os
import sqlite3
from datetime import datetime

# ===== Config =====
UPLOAD_FOLDER = os.path.abspath("./uploads")
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
DB_PATH = "drum.db"

app = Flask(__name__)
CORS(app)

# ===== Init Database =====
def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS recordings (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        filename TEXT,
        uploaded_at TEXT
    )''')
    conn.commit()
    conn.close()

def save_record(filename):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("INSERT INTO recordings (filename, uploaded_at) VALUES (?, ?)",
              (filename, datetime.now().isoformat()))
    conn.commit()
    conn.close()

def get_records():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT filename, uploaded_at FROM recordings ORDER BY id DESC")
    rows = c.fetchall()
    conn.close()
    return rows

# ===== Upload File =====
@app.route('/upload', methods=['POST'])
def upload():
    if 'file' not in request.files:
        return jsonify({"error": "file not found"}), 400
    f = request.files['file']
    save_path = os.path.join(UPLOAD_FOLDER, f.filename)
    f.save(save_path)
    save_record(f.filename)
    return jsonify({"status": "file saved", "url": f"/uploads/{f.filename}"})

# ===== Serve Uploaded File =====
@app.route('/uploads/<filename>')
def uploaded_file(filename):
    return send_from_directory(UPLOAD_FOLDER, filename)

# ===== List Files (JSON) =====
@app.route('/list')
def list_files():
    rows = get_records()
    return jsonify([{"filename": r[0], "uploaded_at": r[1]} for r in rows])

# ===== HTML Page with Audio Players (Bootstrap UI + SQLite) =====
@app.route('/')
def index():
    rows = get_records()

    file_list_html = ""
    for filename, uploaded_at in rows:
        file_list_html += f"""
        <div class="col-12 col-md-6 col-lg-4">
            <div class="card mb-3 shadow-lg">
                <div class="card-body">
                    <h6 class="card-title">{filename}</h6>
                    <p class="text-muted" style="font-size: 0.85em;">อัปโหลดเมื่อ: {uploaded_at}</p>
                    <audio controls class="w-100">
                        <source src="/uploads/{filename}" type="audio/wav">
                        Your browser does not support the audio element.
                    </audio>
                    <a href="/uploads/{filename}" download class="btn btn-sm btn-outline-primary mt-2">⬇️ ดาวน์โหลด</a>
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
            body {{
                background:#333333;
                color:#fff;
                font-family: 'Prompt', sans-serif;
            }}
            h1 {{
                margin:20px 0;
                text-align:center;
            }}
            .card {{
                background:#ffffff;
                border-radius: 12px;
                box-shadow: 0 4px 15px rgba(0,0,0,0.4);
                transition: transform 0.2s ease, box-shadow 0.2s ease;
            }}
            .card:hover {{
                transform: translateY(-4px);
                box-shadow: 0 8px 20px rgba(0,0,0,0.6);
            }}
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
    init_db()
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
