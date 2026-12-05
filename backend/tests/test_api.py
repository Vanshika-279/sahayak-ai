"""HTTP tests against a running server: BASE=http://127.0.0.1:8000 python tests/test_api.py"""
import os, requests
B = os.environ.get("BASE", "http://127.0.0.1:8000")
def main():
    print(requests.get(B+"/api/health").json())
    r = requests.post(B+"/api/chat", json={"question": "నాకు వృద్ధాప్య పెన్షన్ ఎలా వస్తుంది?", "language": "te"}).json()
    assert r["evidence_found"]
    assert requests.post(B+"/api/chat", json={"question": "What documents are required?", "language": "en", "session_id": r["session_id"]}).json()["evidence_found"]
    assert len(requests.get(B+"/api/schemes?q=widow").json()) >= 2
    assert requests.post(B+"/api/eligibility", json={"category": "old_age", "age": 66, "state": "AP", "income": "yes"}).json()["results"]
    assert requests.get(B+"/api/demo/pension/DEMO-005").json()["simulated"]
    assert requests.get(B+"/api/analytics").json()["queries"] >= 2
    assert requests.get(B+"/api/analytics?mode=demo").json()["is_demo"]
    assert requests.get(B+"/api/analytics/rag").json()[0]["retrieved"]
    assert len(requests.get(B+"/api/documents").json()) == 10
    assert requests.post(B+"/api/documents/url", json={"source_url": "https://evil.com", "scheme_name": "x", "department": "y"}).status_code == 400
    assert requests.get(B+"/api/documents", headers={"Origin": "https://evil.com"}).status_code == 401
    v = requests.post(B+"/api/voice", files={"audio": ("a.webm", b"1234")}, data={"language": "te"})
    print("voice:", v.status_code, v.json().get("detail"))
    print("ALL API CHECKS PASSED")
main()
