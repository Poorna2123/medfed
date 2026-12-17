"""Verify hospitals show data after server restart (from MongoDB restore)."""
import urllib.request, json, sys
sys.path.insert(0, '.')
BASE = 'http://127.0.0.1:8002'

body = 'username=admin%40medfed.ai&password=MedFed%40Admin2024'.encode()
req = urllib.request.Request(BASE+'/api/auth/login', data=body,
    headers={'Content-Type':'application/x-www-form-urlencoded'})
token = json.loads(urllib.request.urlopen(req, timeout=8).read())['access_token']
print('Login: OK (after restart)')

data = json.loads(urllib.request.urlopen(
    urllib.request.Request(BASE+'/api/hospitals', headers={'Authorization':'Bearer '+token}),
    timeout=8
).read())

print('Total hospitals: ' + str(data['total']))
all_ok = True
for h in data['hospitals']:
    samples = h.get('num_samples', 0)
    rnd = h.get('current_round', 0)
    acc = h.get('local_accuracy')
    history = h.get('all_rounds', [])
    status = 'OK' if samples > 0 else 'EMPTY'
    print('\n  [' + status + '] ' + h['hospital_name'])
    print('    samples=' + str(samples) + '  round=' + str(rnd))
    print('    accuracy=' + (str(round(acc*100,2))+'%' if acc else 'None'))
    print('    history=' + str(len(history)) + ' rounds')
    if samples == 0:
        all_ok = False

print()
if all_ok:
    print('=== PERSISTENCE VERIFIED: hospitals show data after restart ===')
else:
    print('FAIL: hospitals are empty after restart')
