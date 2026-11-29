import json, os, threading, time
from datetime import datetime, timezone
from flask import Flask, jsonify
from google.cloud import bigquery, pubsub_v1

app = Flask(__name__)
PROJECT_ID = "project-e6cc16fd-3698-47ad-880"
TOPIC_PATH = f"projects/{PROJECT_ID}/topics/olist-realtime-orders"
MAX_RUNTIME_SECONDS = 900

publisher = pubsub_v1.PublisherClient()
bq_client = bigquery.Client(project=PROJECT_ID)
state = {"running": False, "sent_count": 0, "started_at": None}

def fetch_sample_orders():
    sql = f"""
    SELECT order_id, customer_state, primary_payment_type AS payment_type,
           max_installments AS payment_installments, total_payment_value AS payment_value,
           delivery_delay_days, IF(actual_bad_review = 1, 1, 5) AS review_score,
           bad_review_risk_prob AS predicted_risk_prob
    FROM `{PROJECT_ID}.olist_gold.order_risk_predictions`
    ORDER BY RAND() LIMIT 500
    """
    return [dict(row) for row in bq_client.query(sql).result()]

def stream_worker():
    orders = fetch_sample_orders()
    start_ts, idx = time.time(), 0
    while state["running"] and (time.time() - start_ts < MAX_RUNTIME_SECONDS):
        for _ in range(2):
            row = dict(orders[idx % len(orders)])
            row["event_timestamp"] = datetime.now(timezone.utc).isoformat()
            row["order_id"] = f"{row['order_id'][:12]}_{int(time.time())}_{idx}"
            publisher.publish(TOPIC_PATH, json.dumps(row).encode("utf-8"))
            state["sent_count"] += 1
            idx += 1
        time.sleep(1.0)
    state["running"] = False

@app.route("/")
def index():
    return jsonify({**state, "endpoints": ["/start", "/stop"]})

@app.route("/start")
def start():
    if not state["running"]:
        state["running"] = True
        state["sent_count"] = 0
        state["started_at"] = datetime.now(timezone.utc).isoformat()
        threading.Thread(target=stream_worker, daemon=True).start()
    return jsonify({"status": "streaming_started", "auto_stop_minutes": 15, **state})

@app.route("/stop")
def stop():
    state["running"] = False
    return jsonify({"status": "streaming_stopped", **state})
