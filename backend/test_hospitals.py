"""Run quick training then verify hospitals show enriched data."""
import urllib.request, urllib.parse, json, sys, time
sys.path.insert(0, '.')
BASE = 'http://127.0.0.1:8002'

def api(method, path, data=None, token=None):
    url = BASE + path
    body = json.dumps(data).encode() if data else None
    h = {'Content-Type': 'application/json'} if data else {}
    if token: h['Authorization'] = 'Bearer ' + token
    req = urllib.request.Request(url, data=body, headers=h, method=method)
    try:
        r = urllib.request.urlopen(req, timeout=20)
        return json.loads(r.read())
    except urllib.error.HTTPError as e:
        print('HTTP ' + str(e.code) + ': ' + e.read().decode())
        sys.exit(1)

# Login
body = 'username=admin%40medfed.ai&password=MedFed%40Admin2024'.encode()
req = urllib.request.Request(BASE+'/api/auth/login', data=body,
    headers={'Content-Type':'application/x-www-form-urlencoded'})
token = json.loads(urllib.request.urlopen(req, timeout=8).read())['access_token']
print('Login: OK')

# Run 2-round training
print('\nStarting quick 2-round training...')
tr = api('POST', '/api/training/start', {
    "dataset_type": "tabular", "strategy": "fedavg",
    "num_clients": 3, "num_rounds": 2, "local_epochs": 1,
    "batch_size": 64, "learning_rate": 0.001, "dp_enabled": False,
    "secure_aggregation": True, "anomaly_detection": True,
    "simulate_malicious": False, "partition_strategy": "iid"
}, token)
sid = tr['session_id']
print('Session: ' + sid)

for i in range(60):
    time.sleep(5)
    st = api('GET', '/api/training/status?session_id=' + sid, token=token)
    rnd = st.get('current_round', 0)
    total = st.get('total_rounds', 2)
    status = st.get('status', '')
    sys.stdout.write('\r  ' + str((i+1)*5) + 's Round ' + str(rnd) + '/' + str(total) + ' ' + status + '   ')
    sys.stdout.flush()
    if status in ('completed', 'failed', 'stopped'):
        print()
        if st.get('error'):
            print('ERROR: ' + str(st.get('error')))
        break

# Check hospitals now
print('\nChecking hospitals API after training...')
data = api('GET', '/api/hospitals', token=token)
print('Total hospitals: ' + str(data['total']))

all_ok = True
for h in data['hospitals']:
    name = h['hospital_name']
    samples = h.get('num_samples', 0)
    rnd = h.get('current_round', 0)
    acc = h.get('local_accuracy')
    loss = h.get('local_loss')
    history = h.get('all_rounds', [])
    print('\n  ' + name)
    print('    samples=' + str(samples) + '  round=' + str(rnd))
    print('    accuracy=' + (str(round(acc*100,2))+'%' if acc is not None else 'None'))
    print('    loss=' + (str(round(loss,4)) if loss is not None else 'None'))
    print('    history_rounds=' + str(len(history)))
    if history:
        for r in history:
            a = r.get('accuracy')
            acc_str = str(round(a*100,1))+'%' if a else 'N/A'
            print('      R' + str(r.get('round','?')) + ': acc=' + acc_str)
    if samples == 0:
        all_ok = False

if all_ok:
    print('\n=== HOSPITALS ENRICHMENT WORKING ===')
else:
    print('\nWARNING: Some hospitals still show 0 samples')
