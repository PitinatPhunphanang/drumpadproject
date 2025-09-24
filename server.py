from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
from flask_socketio import SocketIO, emit
import os

# ===== Config =====
UPLOAD_FOLDER = os.path.abspath("./uploads")
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

app = Flask(__name__)
CORS(app)
socketio = SocketIO(app, cors_allowed_origins="*")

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


# ===== List Files =====
@app.route('/list')
def list_files():
    files = [f for f in os.listdir(UPLOAD_FOLDER) if f.endswith(".wav")]
    return jsonify(files)


# ===== HTML Page =====
@app.route('/')
def index():
    files = [f for f in os.listdir(UPLOAD_FOLDER) if f.endswith(".wav")]
    files.sort(reverse=True)

    file_list_html = ""
    for f in files:
        file_list_html += f"""
        <div class="col-12 col-md-6 col-lg-4">
            <div class="card mb-3 shadow-lg">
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
    <html>
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1">
        <title>🥁 Drum Recordings</title>
        <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.2/dist/css/bootstrap.min.css" rel="stylesheet">
        <style>
            body {{ background:#333; color:white; font-family:sans-serif; }}
            h1 {{ text-align:center; margin:20px 0; }}
            .card {{ background:white; color:black; border-radius:10px; }}
        </style>
    </head>
    <body class="container py-4">
        <h1>🥁 Drum Recordings</h1>
        <div class="row">{file_list_html if file_list_html else "<p class='text-center text-muted'>ยังไม่มีไฟล์</p>"}</div>
        <div class="text-center mt-4">
            <a href="/game" class="btn btn-danger btn-lg">🎮 Game Mode</a>
        </div>
    </body>
    </html>
    """


# ===== Game Page =====
@app.route('/game')
def game():
    return """
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="UTF-8">
        <title>🎮 Drum Hero</title>
        <script src="https://cdn.socket.io/4.5.4/socket.io.min.js"></script>
        <style>
            body { background:black; margin:0; overflow:hidden; }
            canvas { display:block; margin:0 auto; background:#111; }
        </style>
    </head>
    <body>
        <canvas id="gameCanvas" width="400" height="600"></canvas>
        <script>
            const canvas = document.getElementById("gameCanvas");
            const ctx = canvas.getContext("2d");
            let notes = [];

            // connect socket
            const socket = io();

            socket.on("drum_hit", data => {
                console.log("Hit:", data);
                notes.push({x: Math.random()*350, y:0, color:"lime"});
            });

            function draw() {
                ctx.clearRect(0,0,canvas.width,canvas.height);
                for (let n of notes) {
                    ctx.fillStyle = n.color;
                    ctx.fillRect(n.x, n.y, 40, 20);
                    n.y += 3;
                }
                requestAnimationFrame(draw);
            }
            draw();
        </script>
    </body>
    </html>
    """

# ===== WebSocket Handler =====
@socketio.on("drum_hit")
def handle_drum_hit(data):
    print("Drum hit:", data)
    emit("drum_hit", data, broadcast=True)

# ===== Main =====
if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    socketio.run(app, host="0.0.0.0", port=port)
