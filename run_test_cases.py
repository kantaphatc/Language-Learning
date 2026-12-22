"""ยิง test case ทั้งหมดเข้า API แล้วเทียบกับผลที่คาด (ใช้แค่ไลบรารีมาตรฐานของ Python)

วิธีใช้ (เปิด API ก่อนด้วย scripts/run_all.ps1 หรือ docker compose up -d):
    python demo/run_test_cases.py
    python demo/run_test_cases.py --only F1,E4        # รันเฉพาะบางเคส
    python demo/run_test_cases.py --url http://localhost:8000
"""
import argparse
import json
import sys
import urllib.error
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent


def call(url, method="GET", body=None):
    data = body.encode("utf-8") if body is not None else None
    req = urllib.request.Request(url, data=data, method=method, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            return r.status, json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read() or b"{}")
        except json.JSONDecodeError:
            return e.code, {}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="http://localhost:8000")
    ap.add_argument("--only", help="รหัสเคสคั่นด้วยจุลภาค เช่น N1,F1,E4")
    a = ap.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    try:
        s, h = call(a.url + "/health")
    except urllib.error.URLError as e:
        print(f"เรียก API ไม่ได้ที่ {a.url} ({e.reason}) — เปิด API ก่อน")
        return 2
    print(f"/health -> {s} · model_version {h.get('model_version')} · threshold {h.get('threshold')}\n")

    cases = json.loads((HERE / "test_cases.json").read_text(encoding="utf-8"))
    if a.only:
        keep = {c.strip() for c in a.only.split(",")}
        cases = [c for c in cases if c["id"] in keep]

    ok_count = 0
    print(f"{'เคส':<5}{'กลุ่ม':<11}{'HTTP':>5}  {'ผลทำนาย':<20}{'สรุป':<7}รายละเอียด")
    for c in cases:
        status, resp = call(a.url + "/predict", "POST", c["body"])
        passed = status == c["expect_status"]
        if passed and c["expect_is_fraud"] is not None:
            passed = resp.get("is_fraud") == c["expect_is_fraud"]
        if status == 200:
            got = f"is_fraud={resp.get('is_fraud')} ({resp.get('fraud_score', 0):.3f})"
        else:
            detail = resp.get("detail", "")
            got = "ปฏิเสธ"
            c["desc"] += f"  → {detail if isinstance(detail, str) else 'Invalid request body'}"
        ok_count += passed
        print(f"{c['id']:<5}{c['group']:<11}{status:>5}  {got:<20}{'ผ่าน' if passed else 'ไม่ตรง':<7}{c['desc']}")

    print(f"\nตรงกับที่คาด {ok_count}/{len(cases)} เคส")
    return 0 if ok_count == len(cases) else 1


if __name__ == "__main__":
    sys.exit(main())
