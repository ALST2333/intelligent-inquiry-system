import requests

url = "http://localhost:8081/api/search/intelligent"
data = {"query": "螺栓"}

try:
    response = requests.post(url, json=data)
    print(f"Status: {response.status_code}")
    print(f"Response: {response.text[:500]}")
except Exception as e:
    print(f"Error: {e}")