import os
import requests
from flask import Flask, send_from_directory, jsonify

app = Flask(__name__, static_folder="static")

# 可选：填入你现有的实时模拟器 Cloud Run URL，实现网页一键启停流式数据
SIMULATOR_URL = os.environ.get("SIMULATOR_URL", "")

@app.route("/")
def index():
    return send_from_directory("static", "index.html")

@app.route("/charts")
def charts():
    # 把你 Colab 导出的 HTML 文件重命名为 olist_charts.html 放在 portal/static/ 下即可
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