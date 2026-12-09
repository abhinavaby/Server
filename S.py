cat > dashboard.py <<'PY'
from flask import Flask, jsonify
import os, time, shutil

app = Flask(__name__)
last_cpu = None

def read_cpu():
    global last_cpu
    try:
        values = list(map(int, open('/proc/stat').readline().split()[1:]))
        idle = values[3] + values[4]
        total = sum(values)

        result = 0
        if last_cpu:
            dt = total - last_cpu[0]
            di = idle - last_cpu[1]
            if dt > 0:
                result = round((dt-di)*100/dt, 1)

        last_cpu = (total, idle)
        return result
    except:
        return 0

def get_ram():
    data = {}
    with open('/proc/meminfo') as f:
        for line in f:
            p = line.split()
            if len(p) >= 2:
                data[p[0].rstrip(':')] = int(p[1])*1024

    total = data.get('MemTotal', 0)
    available = data.get('MemAvailable', data.get('MemFree', 0))
    return {
        'total': total,
        'available': available,
        'used': total-available,
        'percent': round((total-available)*100/total, 1) if total else 0
    }

@app.route('/')
def home():
    return """
    <html>
    <head>
    <meta name="viewport" content="width=device-width,initial-scale=1">
    <title>Phone Monitor</title>
    <style>
    body{background:#101827;color:white;font-family:Arial;padding:20px}
    .card{background:#1e293b;padding:20px;margin:15px 0;border-radius:15px}
    h2{color:#38bdf8}
    .value{font-size:30px;color:#38bdf8}
    </style>
    </head>
    <body>
    <h2>PHONE SERVER MONITOR</h2>
    <div class="card"><h3>CPU Usage</h3><div class="value" id="cpu">--</div></div>
    <div class="card"><h3>RAM Usage</h3><div class="value" id="ram">--</div><p id="raminfo"></p></div>
    <div class="card"><h3>Storage</h3><div class="value" id="disk">--</div><p id="diskinfo"></p></div>
    <div class="card"><h3>CPU Cores</h3><div class="value" id="cores">--</div></div>
    <p>Last updated: <span id="updated">--</span></p>
    <script>
    const gb=n=>(n/1073741824).toFixed(2)+' GB';
    async function refresh(){
      try{
        let d=await (await fetch('/api/stats')).json();
        document.getElementById('cpu').textContent=d.cpu+'%';
        document.getElementById('ram').textContent=d.ram.percent+'%';
        document.getElementById('raminfo').innerHTML='Total: '+gb(d.ram.total)+'<br>Available: '+gb(d.ram.available);
        document.getElementById('disk').textContent=d.disk.percent+'%';
        document.getElementById('diskinfo').innerHTML='Total: '+gb(d.disk.total)+'<br>Free: '+gb(d.disk.free);
        document.getElementById('cores').textContent=d.cores;
        document.getElementById('updated').textContent=new Date().toLocaleTimeString();
      }catch(e){console.log(e)}
    }
    refresh();
    setInterval(refresh,2000);
    </script>
    </body>
    </html>
    """

@app.route('/api/stats')
def stats():
    path='/storage/emulated/0'
    if not os.path.exists(path):
        path=os.path.expanduser('~')

    d=shutil.disk_usage(path)

    return jsonify({
        'cpu':read_cpu(),
        'cores':os.cpu_count(),
        'ram':get_ram(),
        'disk':{
            'total':d.total,
            'free':d.free,
            'percent':round(d.used*100/d.total,1)
        }
    })

if __name__ == '__main__':
    app.run(host='0.0.0.0',port=8081)
PY
