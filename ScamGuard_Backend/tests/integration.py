"""Chạy với TEST_DATABASE_URL trỏ đến PostgreSQL dành riêng cho kiểm thử."""
import json
import os
import socket
import subprocess
import sys
import threading
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from uuid import uuid4

import httpx
import psycopg

ROOT = Path(__file__).resolve().parents[1]
DATABASE_URL = os.environ["TEST_DATABASE_URL"]


def free_port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


class AnalyzerStub(BaseHTTPRequestHandler):
    mode = "valid"
    received = []

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        self.received.append(body)
        if self.mode == "error":
            self.send_response(500)
            self.end_headers()
            return
        result = {"risk_level": "high", "risk_score": 90, "reasons": ["Kết quả dịch vụ kiểm thử"]}
        if self.mode == "invalid":
            result["risk_score"] = 999
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps(result).encode())

    def log_message(self, *args):
        pass


class BackendIntegration(unittest.TestCase):
    @classmethod
    def start_api(cls, mode):
        env = dict(os.environ, DATABASE_URL=DATABASE_URL, ANALYZER_MODE=mode)
        endpoint = f"http://127.0.0.1:{cls.stub.server_port}/analyze"
        env.update(SMS_ANALYZER_URL=endpoint, URL_ANALYZER_URL=endpoint)
        cls.process = subprocess.Popen(
            [sys.executable, "-m", "uvicorn", "app.main:app",
             "--host", "127.0.0.1", "--port", str(cls.port)],
            cwd=ROOT / "backend", env=env, stdout=cls.log, stderr=cls.log,
        )
        for _ in range(100):
            try:
                if cls.client.get("/ready").status_code == 200:
                    return
            except httpx.HTTPError:
                pass
            if cls.process.poll() is not None:
                raise RuntimeError("API khởi động thất bại. Xem test-results/server.log")
            time.sleep(0.1)
        raise RuntimeError("API chưa sẵn sàng.")

    @classmethod
    def stop_api(cls):
        cls.process.terminate()
        cls.process.wait(timeout=15)

    @classmethod
    def setUpClass(cls):
        cls.output = ROOT / "test-results"
        cls.output.mkdir(exist_ok=True)
        cls.log = (cls.output / "server.log").open("w", encoding="utf-8")
        cls.stub = ThreadingHTTPServer(("127.0.0.1", 0), AnalyzerStub)
        cls.stub_thread = threading.Thread(target=cls.stub.serve_forever, daemon=True)
        cls.stub_thread.start()
        cls.port = free_port()
        cls.client = httpx.Client(
            base_url=f"http://127.0.0.1:{cls.port}", trust_env=False, timeout=15
        )
        cls.start_api("demo")
        cls.owners = []
        for _ in range(2):
            response = cls.client.post("/api/v1/clients")
            assert response.status_code == 201
            data = response.json()
            cls.owners.append(data["client_id"])
            if len(cls.owners) == 1:
                cls.headers = {"Authorization": "Bearer " + data["access_token"]}
            else:
                cls.other_headers = {"Authorization": "Bearer " + data["access_token"]}
        # Chỉ lưu nội dung giả lập, không ghi token vào bằng chứng.
        (cls.output / "environment.json").write_text(
            json.dumps({"database": "PostgreSQL", "api": "FastAPI", "mode": "demo"}),
            encoding="utf-8",
        )

    @classmethod
    def tearDownClass(cls):
        cls.stop_api()
        cls.stub.shutdown()
        cls.stub.server_close()
        cls.client.close()
        cls.log.close()
        with psycopg.connect(DATABASE_URL) as conn:
            for owner in cls.owners:
                conn.execute("DELETE FROM scan_records WHERE owner_id = %s", (owner,))
                conn.execute("DELETE FROM clients WHERE id = %s", (owner,))

    def post(self, endpoint, payload):
        return self.client.post(endpoint, json=payload, headers=self.headers)

    def sms(self, text="Tin nhắn thử nghiệm", **extra):
        return {"request_id": str(uuid4()), "text": text, **extra}

    def test_01_health_and_docs(self):
        self.assertEqual(self.client.get("/health").json()["status"], "ok")
        self.assertEqual(self.client.get("/docs").status_code, 200)
        self.assertEqual(self.client.get("/ready").json()["database"], "connected")
        schema = self.client.get("/openapi.json")
        self.assertIn("/api/v1/sms", schema.json()["paths"])
        (self.output / "openapi.json").write_text(schema.text, encoding="utf-8")

    def test_02_save_sms_and_read(self):
        result = self.post("/api/v1/sms", self.sms(sender="TEST")).json()
        self.assertEqual(result["analysis_status"], "pending")
        self.assertIsNone(result["risk_score"])
        response = self.client.get(f"/api/v1/scans/{result['id']}", headers=self.headers)
        self.assertEqual(response.json()["content"], "Tin nhắn thử nghiệm")
        with psycopg.connect(DATABASE_URL) as conn:
            row = conn.execute(
                "SELECT content FROM scan_records WHERE id = %s", (result["id"],)
            ).fetchone()
            self.assertEqual(row[0], "Tin nhắn thử nghiệm")
        (self.output / "saved-sms.json").write_text(
            json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8"
        )

    def test_03_demo_sms_and_url(self):
        sms = self.post("/api/v1/scans/sms", self.sms("Trúng thưởng, cung cấp OTP"))
        self.assertEqual(sms.status_code, 201)
        self.assertEqual(sms.json()["engine"], "demo_rules_v1")
        self.assertEqual(sms.json()["risk_level"], "high")
        url = self.post("/api/v1/scans/url", {
            "request_id": str(uuid4()), "url": "https://example.test/verify-account"
        })
        self.assertEqual(url.status_code, 201)
        self.assertEqual(url.json()["scan_type"], "url")

    def test_04_validate_and_auth(self):
        self.assertEqual(self.post("/api/v1/sms", self.sms("   ")).status_code, 422)
        self.assertEqual(self.post("/api/v1/sms", self.sms("a" * 10001)).status_code, 422)
        self.assertEqual(self.post("/api/v1/sms", self.sms("\x00")).status_code, 422)
        self.assertEqual(self.post("/api/v1/scans/url", {
            "request_id": str(uuid4()), "url": "file:///etc/passwd"
        }).status_code, 422)
        self.assertEqual(self.client.get("/api/v1/scans/history").status_code, 401)
        self.assertEqual(self.client.get(
            "/api/v1/scans/history", headers={"Authorization": "Bearer invalid"}
        ).status_code, 401)

    def test_05_owner_isolation(self):
        record = self.post("/api/v1/sms", self.sms()).json()
        self.assertEqual(self.client.get(
            f"/api/v1/scans/{record['id']}", headers=self.other_headers
        ).status_code, 404)
        self.assertEqual(self.client.post(
            f"/api/v1/sms/{record['id']}/analyze", headers=self.other_headers
        ).status_code, 404)
        self.assertEqual(self.client.get(
            "/api/v1/scans/history", headers=self.other_headers
        ).json()["items"], [])

    def test_06_idempotent_and_conflict(self):
        payload = self.sms()
        first = self.post("/api/v1/sms", payload)
        second = self.post("/api/v1/sms", payload)
        self.assertEqual(first.json()["id"], second.json()["id"])
        payload["text"] = "Đã đổi nội dung"
        self.assertEqual(self.post("/api/v1/sms", payload).status_code, 409)

    def test_07_concurrent_retries(self):
        payload = self.sms()
        with ThreadPoolExecutor(max_workers=6) as executor:
            responses = list(executor.map(
                lambda _: self.post("/api/v1/sms", payload), range(6)
            ))
        self.assertTrue(all(response.status_code == 201 for response in responses))
        self.assertEqual(len({response.json()["id"] for response in responses}), 1)

    def test_08_history_pagination(self):
        for _ in range(3):
            self.post("/api/v1/sms", self.sms())
        first = self.client.get("/api/v1/scans/history?limit=2", headers=self.headers).json()
        self.assertEqual(len(first["items"]), 2)
        next_page = self.client.get("/api/v1/scans/history", headers=self.headers,
                                   params={"limit": 2, "before_id": first["next_before_id"]}).json()
        self.assertTrue(set(row["id"] for row in first["items"]).isdisjoint(
            row["id"] for row in next_page["items"]
        ))
        self.assertEqual(self.client.get(
            "/api/v1/scans/history?limit=101", headers=self.headers
        ).status_code, 422)

    def test_09_analyze_saved_and_restart_persistence(self):
        record = self.post("/api/v1/sms", self.sms("Trúng thưởng")).json()
        result = self.client.post(
            f"/api/v1/sms/{record['id']}/analyze", headers=self.headers
        )
        self.assertEqual(result.json()["analysis_status"], "completed")
        self.stop_api()
        self.start_api("demo")
        restored = self.client.get(f"/api/v1/scans/{record['id']}", headers=self.headers)
        self.assertEqual(restored.status_code, 200)
        self.assertEqual(restored.json()["risk_score"], 35)

    def test_10_remote_and_failure_rollback(self):
        self.stop_api()
        self.start_api("remote")
        try:
            payload = self.sms()
            AnalyzerStub.mode = "error"
            self.assertEqual(self.post("/api/v1/scans/sms", payload).status_code, 503)
            AnalyzerStub.mode = "invalid"
            self.assertEqual(self.post("/api/v1/scans/sms", payload).status_code, 503)
            with psycopg.connect(DATABASE_URL) as conn:
                count = conn.execute(
                    "SELECT count(*) FROM scan_records WHERE request_id = %s",
                    (payload["request_id"],),
                ).fetchone()[0]
                self.assertEqual(count, 0)
            AnalyzerStub.mode = "valid"
            response = self.post("/api/v1/scans/sms", payload)
            self.assertEqual(response.status_code, 201)
            self.assertEqual(response.json()["engine"], "remote_sms")
            self.assertEqual(response.json()["risk_score"], 90)
            url = self.post("/api/v1/scans/url", {
                "request_id": str(uuid4()), "url": "https://example.test/"
            })
            self.assertEqual(url.json()["engine"], "remote_url")
            self.assertIn({"text": payload["text"]}, AnalyzerStub.received)
            self.assertIn({"url": "https://example.test/"}, AnalyzerStub.received)
        finally:
            self.stop_api()
            self.start_api("demo")

    def test_11_pending_mode_then_analyze(self):
        self.stop_api()
        self.start_api("pending")
        try:
            response = self.post("/api/v1/scans/sms", self.sms())
            self.assertEqual(response.status_code, 201)
            self.assertEqual(response.json()["analysis_status"], "pending")
            record_id = response.json()["id"]
            self.assertEqual(self.client.post(
                f"/api/v1/sms/{record_id}/analyze", headers=self.headers
            ).json()["analysis_status"], "pending")
        finally:
            self.stop_api()
            self.start_api("demo")


if __name__ == "__main__":
    unittest.main(verbosity=2)
