from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import os
import
# ===== Config =====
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


@app.route("/")
def index():
    return jsonify({
        "message": "Drum Cloud Server is running",
        "routes": ["/upload", "/uploads/<filename>", "/start_record", "/stop_record"]
    })


# ===== Main =====
if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
