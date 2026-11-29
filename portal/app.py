import os
import requests
from flask import Flask, send_from_directory, jsonify

app = Flask(__name__, static_folder="static")

SIMULATOR_URL = os.environ.get("SIMULATOR_URL", "")

@app.after_request
def add_no_cache_headers(response):
    # 强制浏览器和代理服务器不缓存 HTML 页面与 API 响应
    response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    response.headers["Pragma"] = "no-cache"
    response.headers["Expires"] = "0"
    return response

@app.route("/")
def index():
    return send_from_directory("static", "index.html")

@app.route("/charts")
def charts():
    return send_from_directory("static", "olist_charts.html")

@app.route("/api/stream/<action>", methods=["POST"])
def control_stream(action):
    if action not in ("start", "stop") or not SIMULATOR_URL:
        return jsonify({"status": "skipped", "message": "Simulator URL not configured"}), 200
    try:
        resp = requests.post(f"{SIMULATOR_URL.rstrip('/')}/{action}", timeout=10)
        return jsonify({"status": "ok", "code": resp.status_code, "detail": resp.text}), 200
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8080))
    app.run(host="0.0.0.0", port=port)