import time
import requests

time.sleep(10)

try:
    response = requests.get('http://localhost:8081/api/parts')
    print(f"Status: {response.status_code}")
    print(f"Response: {response.text[:500]}")
except Exception as e:
    print(f"Error: {e}")