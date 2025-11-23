# server.py
import os
from datetime import datetime
from flask import Flask, request, jsonify, send_from_directory, render_template_string

APP_DIR = os.path.dirname(os.path.abspath(__file__))
UPLOADS = os.path.join(APP_DIR, "uploads")
os.makedirs(UPLOADS, exist_ok=True)

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 12 * 1024 * 1024  # 12MB

ADMIN_HTML = """
<!doctype html>
<html>
<head><meta charset="utf-8"><title>Pothole Reports</title></head>
<body style="font-family:Arial;max-width:900px;margin:20px auto;">
  <h2>Pothole Reports</h2>
  <p>Images saved to <b>/uploads</b>. Refresh to see new ones.</p>
  <table border="0" cellpadding="8">
    {% for f in files %}
    <tr>
      <td><a href="/uploads/{{f}}" target="_blank"><img src="/uploads/{{f}}" width="240"></a></td>
      <td style="vertical-align:top;">
        <b>{{f}}</b><br>
        Saved: {{meta[f].time}}<br>
        lat: {{meta[f].lat}} &nbsp; lon: {{meta[f].lon}}<br>
        notes: {{meta[f].notes}}<br>
      </td>
    </tr>
    {% endfor %}
  </table>
</body>
</html>
"""

def save_meta(filename, lat, lon, notes):
    meta_path = os.path.join(UPLOADS, filename + ".meta")
    with open(meta_path, "w") as f:
        f.write(f"time={datetime.utcnow().isoformat()}\nlat={lat}\nlon={lon}\nnotes={notes}\n")

def load_meta(filename):
    meta_path = os.path.join(UPLOADS, filename + ".meta")
    meta = {"time":"-", "lat":"-", "lon":"-", "notes":"-"}
    if os.path.exists(meta_path):
        with open(meta_path) as f:
            for line in f:
                if "=" in line:
                    k,v = line.strip().split("=",1)
                    meta[k] = v
    return meta

@app.route("/")
def home():
    return """<h3>Simple Pothhole Receiver</h3>
              <p>POST image to <code>/api/report</code> (multipart image OR JSON {image_base64}).</p>
              <p>Admin: <a href="/admin">/admin</a></p>"""

@app.route("/uploads/<path:fn>")
def uploaded_file(fn):
    return send_from_directory(UPLOADS, fn)

@app.route("/admin")
def admin():
    files = [f for f in os.listdir(UPLOADS) if not f.endswith(".meta")]
    files.sort(reverse=True)
    meta = {f: load_meta(f) for f in files}
    return render_template_string(ADMIN_HTML, files=files, meta=meta)

@app.route("/api/report", methods=["POST"])
def api_report():
    try:
        lat = request.form.get("lat") or (request.json.get("lat") if request.is_json else None)
        lon = request.form.get("lon") or (request.json.get("lon") if request.is_json else None)
        notes = request.form.get("notes") or (request.json.get("notes") if request.is_json else "")
        if "image" in request.files:
            f = request.files["image"]
            if f.filename == "":
                return jsonify({"status":"error","msg":"empty filename"}), 400
            ts = datetime.utcnow().strftime("%Y%m%dT%H%M%SZ")
            safe_name = f"{ts}_{f.filename.replace(' ', '_')}"
            path = os.path.join(UPLOADS, safe_name)
            f.save(path)
            save_meta(safe_name, lat or "-", lon or "-", notes or "-")
            return jsonify({"status":"ok","saved":safe_name}), 200

        if request.is_json and request.json.get("image_base64"):
            import base64, io
            b64 = request.json.get("image_base64")
            if "," in b64:
                b64 = b64.split(",",1)[1]
            img_data = base64.b64decode(b64)
            ts = datetime.utcnow().strftime("%Y%m%dT%H%M%SZ")
            safe_name = f"{ts}_rf.jpg"
            path = os.path.join(UPLOADS, safe_name)
            with open(path, "wb") as out:
                out.write(img_data)
            save_meta(safe_name, lat or "-", lon or "-", notes or "-")
            return jsonify({"status":"ok","saved":safe_name}), 200

        return jsonify({"status":"error","msg":"no image provided"}), 400
    except Exception as e:
        return jsonify({"status":"error","error": str(e)}), 500

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)
