import requests

BASE_URL = "http://localhost:8000/api/1.0"

def test_missing_header(url, name):
    print(f"Testing {name} ({url})...")
    try:
        response = requests.get(url)
        print(f"Status Code: {response.status_code}")
        print(f"Response: {response.text}")
        if response.status_code == 404:
            print("FAIL: Got 404, expected 401")
        elif response.status_code == 401:
            print("PASS: Got 401")
        else:
            print(f"FAIL: Got {response.status_code}, expected 401")
    except Exception as e:
        print(f"Error: {e}")
    print("-" * 20)

if __name__ == "__main__":
    test_missing_header(f"{BASE_URL}/teams/159874/users", "Team Users")
    test_missing_header(f"{BASE_URL}/time_periods/917392", "Time Period Detail")
    test_missing_header(f"{BASE_URL}/time_tracking_entries/917392", "Time Tracking Entry Detail")
