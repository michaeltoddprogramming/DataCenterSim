import os
import time
import random
import threading
from flask import Flask, jsonify
from flask_cors import CORS
from datetime import datetime

app = Flask(__name__)
CORS(app)

REGION_NAME = os.environ.get('REGION_NAME', 'unknown-region')
REGION_ID = os.environ.get('REGION_ID', 'X')
REGION_COLOR = os.environ.get('REGION_COLOR', '#ffffff')
PORT = int(os.environ.get('PORT', 5001))

# State
request_count = 0
start_time = time.time()
request_log = []
is_degraded = False  # simulated high load

CITIES = {
    'A': {'city': 'Virginia, USA', 'lat': 38.9, 'lng': -77.0, 'datacenter': 'AWS us-east-1'},
    'B': {'city': 'London, UK', 'lat': 51.5, 'lng': -0.1, 'datacenter': 'AWS eu-west-2'},
    'C': {'city': 'Singapore', 'lat': 1.3, 'lng': 103.8, 'datacenter': 'AWS ap-southeast-1'},
}

def get_latency():
    base = {'A': 12, 'B': 28, 'C': 45}.get(REGION_ID, 20)
    if is_degraded:
        base *= random.uniform(3, 8)
    return round(base + random.uniform(-5, 15), 2)

@app.route('/health')
def health():
    return jsonify({
        'status': 'degraded' if is_degraded else 'healthy',
        'region': REGION_NAME,
        'region_id': REGION_ID,
        'color': REGION_COLOR,
        'uptime': round(time.time() - start_time, 1),
        'requests_served': request_count,
        **CITIES.get(REGION_ID, {})
    })

@app.route('/process')
def process():
    global request_count
    request_count += 1
    latency = get_latency()
    time.sleep(latency / 1000)

    entry = {
        'id': request_count,
        'region': REGION_NAME,
        'region_id': REGION_ID,
        'latency_ms': latency,
        'timestamp': datetime.utcnow().isoformat(),
        'status': 'degraded' if is_degraded else 'ok',
        **CITIES.get(REGION_ID, {})
    }
    request_log.append(entry)
    if len(request_log) > 100:
        request_log.pop(0)

    return jsonify(entry)

@app.route('/stats')
def stats():
    avg_latency = 0
    if request_log:
        avg_latency = round(sum(r['latency_ms'] for r in request_log[-20:]) / min(len(request_log), 20), 2)
    return jsonify({
        'region': REGION_NAME,
        'region_id': REGION_ID,
        'color': REGION_COLOR,
        'total_requests': request_count,
        'avg_latency_ms': avg_latency,
        'status': 'degraded' if is_degraded else 'healthy',
        'uptime': round(time.time() - start_time, 1),
        'recent_log': request_log[-10:],
        **CITIES.get(REGION_ID, {})
    })

@app.route('/degrade', methods=['POST'])
def degrade():
    global is_degraded
    is_degraded = True
    return jsonify({'status': 'degraded', 'region': REGION_NAME})

@app.route('/recover', methods=['POST'])
def recover():
    global is_degraded
    is_degraded = False
    return jsonify({'status': 'healthy', 'region': REGION_NAME})

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=PORT)
