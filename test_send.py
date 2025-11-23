# test_send.py
import requests, base64, sys, os

if not os.path.exists('sample.jpg'):
    print("ERROR: sample.jpg not found in current folder. Place a JPG named sample.jpg here.")
    sys.exit(1)

with open('sample.jpg', 'rb') as f:
    b64 = base64.b64encode(f.read()).decode()

try:
    r = requests.post('http://127.0.0.1:5000/api/report',
                      json={"image_base64": b64, "lat": 12.9141, "lon": 74.8560, "notes": "local test"},
                      timeout=10)
    print("STATUS:", r.status_code)
    print("RESPONSE:", r.text)
except Exception as e:
    print("ERROR sending request:", e)
