import os
import time
import random
import requests
import threading
from flask import Flask, jsonify, request
from flask_cors import CORS
from datetime import datetime
from collections import deque

app = Flask(__name__)
CORS(app)

REGIONS = {
    'A': {'url': os.environ.get('REGION_A_URL', 'http://localhost:5001'), 'name': 'us-east-1', 'id': 'A', 'color': '#00f5ff', 'city': 'Virginia, USA'},
    'B': {'url': os.environ.get('REGION_B_URL', 'http://localhost:5002'), 'name': 'eu-west-2', 'id': 'B', 'color': '#ff6b35', 'city': 'London, UK'},
    'C': {'url': os.environ.get('REGION_C_URL', 'http://localhost:5003'), 'name': 'ap-southeast-1', 'id': 'C', 'color': '#39ff14', 'city': 'Singapore'},
}

killed_regions = set()
region_health = {'A': True, 'B': True, 'C': True}
request_log = deque(maxlen=200)
total_requests = 0
failed_requests = 0
start_time = time.time()
rr_index = 0
lock = threading.Lock()

def check_health():
    while True:
        for rid, region in REGIONS.items():
            if rid in killed_regions:
                region_health[rid] = False
                continue
            try:
                r = requests.get(f"{region['url']}/health", timeout=1.5)
                region_health[rid] = r.status_code == 200
            except:
                region_health[rid] = False
        time.sleep(2)

threading.Thread(target=check_health, daemon=True).start()

def get_next_region():
    global rr_index
    healthy = [rid for rid, alive in region_health.items() if alive and rid not in killed_regions]
    if not healthy:
        return None
    with lock:
        region_id = healthy[rr_index % len(healthy)]
        rr_index += 1
    return region_id

@app.route('/request')
def handle_request():
    global total_requests, failed_requests
    total_requests += 1
    region_id = get_next_region()

    entry = {
        'id': total_requests,
        'timestamp': datetime.utcnow().isoformat(),
        'success': False,
        'region_id': None,
        'latency_ms': None,
        'error': None
    }

    if not region_id:
        failed_requests += 1
        entry['error'] = 'ALL REGIONS DOWN — TOTAL SYSTEM FAILURE'
        entry['status'] = 'CRITICAL'
        request_log.appendleft(entry)
        return jsonify(entry), 503

    region = REGIONS[region_id]
    t0 = time.time()
    try:
        r = requests.get(f"{region['url']}/process", timeout=3)
        data = r.json()
        latency = round((time.time() - t0) * 1000, 2)
        entry.update({
            'success': True,
            'region_id': region_id,
            'region_name': region['name'],
            'region_color': region['color'],
            'city': region['city'],
            'latency_ms': latency,
            'status': data.get('status', 'ok')
        })
    except Exception as e:
        failed_requests += 1
        region_health[region_id] = False
        entry.update({
            'error': str(e),
            'region_id': region_id,
            'status': 'FAILED'
        })

    request_log.appendleft(entry)
    return jsonify(entry), 200 if entry['success'] else 503

@app.route('/kill/<region_id>', methods=['POST'])
def kill_region(region_id):
    rid = region_id.upper()
    killed_regions.add(rid)
    region_health[rid] = False
    return jsonify({'killed': rid, 'remaining': [r for r in region_health if region_health[r]]})

@app.route('/revive/<region_id>', methods=['POST'])
def revive_region(region_id):
    rid = region_id.upper()
    killed_regions.discard(rid)
    return jsonify({'revived': rid})

@app.route('/degrade/<region_id>', methods=['POST'])
def degrade_region(region_id):
    rid = region_id.upper()
    if rid in REGIONS:
        try:
            requests.post(f"{REGIONS[rid]['url']}/degrade", timeout=2)
        except:
            pass
    return jsonify({'degraded': rid})

@app.route('/status')
def status():
    healthy_count = sum(1 for alive in region_health.values() if alive)
    system_status = 'OPERATIONAL'
    if healthy_count == 2:
        system_status = 'DEGRADED'
    elif healthy_count == 1:
        system_status = 'CRITICAL'
    elif healthy_count == 0:
        system_status = 'TOTAL_FAILURE'

    return jsonify({
        'system_status': system_status,
        'healthy_regions': healthy_count,
        'total_requests': total_requests,
        'failed_requests': failed_requests,
        'success_rate': round((total_requests - failed_requests) / max(total_requests, 1) * 100, 1),
        'uptime': round(time.time() - start_time, 1),
        'regions': {
            rid: {
                **REGIONS[rid],
                'alive': region_health[rid],
                'killed': rid in killed_regions
            } for rid in REGIONS
        },
        'recent_log': list(request_log)[:30]
    })

@app.route('/reset', methods=['POST'])
def reset():
    global total_requests, failed_requests, rr_index
    killed_regions.clear()
    total_requests = 0
    failed_requests = 0
    rr_index = 0
    request_log.clear()
    for rid in region_health:
        region_health[rid] = True
    return jsonify({'status': 'reset'})

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8080)
