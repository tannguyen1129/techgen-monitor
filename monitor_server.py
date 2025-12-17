import subprocess
import re
import json
import threading
import socket
from datetime import datetime
from flask import Flask, jsonify, request, render_template_string
from flask_cors import CORS # Bắt buộc phải có thư viện này

app = Flask(__name__)

# --- CẤU HÌNH CORS (CHO PHÉP TẤT CẢ) ---
# Cho phép mọi tên miền, mọi method, mọi header
CORS(app, resources={r"/*": {"origins": "*"}})

# --- CẤU HÌNH DỮ LIỆU ---
LOG_BUFFER = [] 
MAX_LOGS = 1000 
DOCKER_MAP = {} 

# --- 1. HÀM LẤY IP TỪ DOCKER ---
def update_docker_map():
    global DOCKER_MAP
    try:
        cmd = "sudo docker ps -q"
        ids = subprocess.check_output(cmd, shell=True).decode().split()
        if ids:
            inspect_cmd = f"sudo docker inspect {' '.join(ids)}"
            data = json.loads(subprocess.check_output(inspect_cmd, shell=True))
            for c in data:
                name = c['Name'].replace('/', '')
                for net in c['NetworkSettings']['Networks'].values():
                    DOCKER_MAP[net['IPAddress']] = name
                    break
    except: pass
    threading.Timer(60, update_docker_map).start()

# --- 2. LUỒNG ĐỌC LOG FIREWALL ---
def tail_dmesg():
    process = subprocess.Popen(['sudo', 'dmesg', '-w'], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    while True:
        line = process.stdout.readline()
        if not line: break
        line_str = line.decode('utf-8', errors='ignore')
        
        if "CHEAT_DETECTED" in line_str:
            try:
                src_match = re.search(r'SRC=([\d\.]+)', line_str)
                dst_match = re.search(r'DST=([\d\.]+)', line_str)
                
                if src_match and dst_match:
                    src_ip = src_match.group(1)
                    dst_ip = dst_match.group(1)
                    
                    if dst_ip.startswith('172.') or dst_ip.startswith('127.'): continue

                    team_name = DOCKER_MAP.get(src_ip, f"Unknown ({src_ip})")
                    
                    log_entry = {
                        "time": datetime.now().strftime("%H:%M:%S"),
                        "team": team_name,
                        "target_ip": dst_ip,
                        "target_domain": "NETWORK BLOCKED",
                        "status": "BLOCKED"
                    }
                    LOG_BUFFER.insert(0, log_entry)
                    if len(LOG_BUFFER) > MAX_LOGS: LOG_BUFFER.pop()
            except: pass

# --- 3. API NHẬN BÁO CÁO TỪ TRÌNH DUYỆT (Fix lỗi 404 OPTIONS) ---
@app.route('/api/report', methods=['POST', 'OPTIONS'])
def receive_report():
    # Xử lý Preflight Request (OPTIONS)
    if request.method == 'OPTIONS':
        return jsonify({'status': 'ok'}), 200

    # Xử lý báo cáo thật (POST)
    data = request.json
    team_name = data.get('team', 'Unknown')
    action = data.get('action', 'UNKNOWN')
    details = data.get('details', '')
    
    timestamp = datetime.now().strftime("%H:%M:%S")
    
    # Tạo nội dung log
    domain_text = action
    if action == "TAB_SWITCH":
        domain_text = f"Rời tab ({details}s)"
    elif action == "PASTE":
        domain_text = f"Paste code ({details} chars)"

    log_entry = {
        "time": timestamp,
        "team": team_name,
        "target_ip": "BROWSER EVENT",
        "target_domain": domain_text,
        "status": "DETECTED" # Màu vàng
    }
    
    LOG_BUFFER.insert(0, log_entry)
    if len(LOG_BUFFER) > MAX_LOGS: LOG_BUFFER.pop()
    
    return jsonify({"status": "received"}), 200

# --- 4. GIAO DIỆN WEB ---
HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="vi">
<head>
    <meta charset="UTF-8">
    <title>TechGen Cheat Monitor</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
    <style>
        body { background-color: #f8f9fa; }
        .cheat-row { animation: flash 1s; }
        @keyframes flash { 0% { background-color: #ffcccc; } 100% { background-color: transparent; } }
    </style>
</head>
<body class="container mt-4">
    <div class="d-flex justify-content-between align-items-center mb-4">
        <h2 class="text-danger fw-bold">🛡️ TechGen Anti-Cheat Dashboard</h2>
        <span class="badge bg-success">Live Monitoring</span>
    </div>

    <div class="card shadow">
        <div class="card-header bg-dark text-white d-flex justify-content-between">
            <span>Nhật ký vi phạm</span>
            <span id="log-count" class="badge bg-warning text-dark">0</span>
        </div>
        <div class="card-body p-0">
            <table class="table table-striped table-hover mb-0">
                <thead class="table-light">
                    <tr>
                        <th>Thời gian</th>
                        <th>Đội thi</th>
                        <th>Loại vi phạm</th>
                        <th>Chi tiết</th>
                        <th>Trạng thái</th>
                    </tr>
                </thead>
                <tbody id="log-table-body"></tbody>
            </table>
        </div>
    </div>

    <script>
        function fetchLogs() {
            fetch('/api/logs')
                .then(response => response.json())
                .then(data => {
                    const tbody = document.getElementById('log-table-body');
                    tbody.innerHTML = '';
                    document.getElementById('log-count').innerText = data.length + " vi phạm";
                    
                    data.forEach(log => {
                        let badgeClass = log.status === 'BLOCKED' ? 'bg-danger' : 'bg-warning text-dark';
                        let row = `
                            <tr class="cheat-row">
                                <td>${log.time}</td>
                                <td class="fw-bold text-primary">${log.team}</td>
                                <td class="text-danger fw-bold">${log.target_ip}</td>
                                <td class="fst-italic">${log.target_domain}</td>
                                <td><span class="badge ${badgeClass}">${log.status}</span></td>
                            </tr>
                        `;
                        tbody.innerHTML += row;
                    });
                });
        }
        setInterval(fetchLogs, 2000);
        fetchLogs();
    </script>
</body>
</html>
"""

@app.route('/')
def index():
    return render_template_string(HTML_TEMPLATE)

@app.route('/api/logs')
def get_logs():
    return jsonify(LOG_BUFFER)

if __name__ == '__main__':
    update_docker_map()
    t = threading.Thread(target=tail_dmesg)
    t.daemon = True
    t.start()
    
    print("Monitor đang chạy tại: http://0.0.0.0:5000")
    # debug=True để hiện lỗi chi tiết nếu có
    app.run(host='0.0.0.0', port=5000, debug=False)