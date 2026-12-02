"""Automated tests for SiswaHub REST API, HTTP handler, and SQLite CRUD."""

from __future__ import annotations

import io
import json
import re
import tempfile
import unittest
from pathlib import Path
from typing import Any

from api.database import StudentDatabase
from api.handler import ROOT_DIR, StudentAPIHandler
from server import SiswaHTTPServer


class _MockServer:
    quiet = True


class _NonClosingBytesIO(io.BytesIO):
    """BytesIO buffer that retains data after StreamRequestHandler closes wfile."""

    def close(self) -> None:
        self.flush()


class _FakeSocket:
    """Minimal socket adapter so BaseHTTPRequestHandler runs in-memory without TCP."""

    def __init__(self, raw_request: bytes) -> None:
        self._rfile = io.BytesIO(raw_request)
        self._wfile = _NonClosingBytesIO()

    def makefile(self, mode: str, *args: Any, **kwargs: Any) -> io.BytesIO:
        if "r" in mode:
            return self._rfile
        return self._wfile

    def sendall(self, data: bytes) -> None:
        self._wfile.write(data)

    @property
    def response_bytes(self) -> bytes:
        return self._wfile.getvalue()


def _invoke_handler(
    database: StudentDatabase,
    method: str,
    path: str,
    payload: dict[str, Any] | None = None,
) -> tuple[int, dict[str, str], dict[str, Any] | str]:
    body_bytes = b""
    headers_lines = [
        f"{method} {path} HTTP/1.1",
        "Host: localhost:8000",
        "Connection: close",
    ]
    if payload is not None:
        body_bytes = json.dumps(payload).encode("utf-8")
        headers_lines.append("Content-Type: application/json")
        headers_lines.append(f"Content-Length: {len(body_bytes)}")

    raw_request = ("\r\n".join(headers_lines) + "\r\n\r\n").encode("utf-8") + body_bytes
    fake_sock = _FakeSocket(raw_request)

    class BoundHandler(StudentAPIHandler):
        db = database
        root_dir = ROOT_DIR

    BoundHandler(fake_sock, ("127.0.0.1", 0), _MockServer())
    raw_response = fake_sock.response_bytes

    head, _, body = raw_response.partition(b"\r\n\r\n")
    head_lines = head.decode("iso-8859-1").split("\r\n")
    status_code = int(head_lines[0].split(" ", 2)[1])
    resp_headers: dict[str, str] = {}
    for line in head_lines[1:]:
        if ":" in line:
            k, v = line.split(":", 1)
            resp_headers[k.strip().lower()] = v.strip()

    text = body.decode("utf-8")
    try:
        return status_code, resp_headers, json.loads(text)
    except json.JSONDecodeError:
        return status_code, resp_headers, text


class StudentAPITestCase(unittest.TestCase):
    """End-to-end HTTP handler & SQLite tests."""

    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "test_students.db"
        self.db = StudentDatabase(db_path=self.db_path, auto_seed=False)

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_health_cors_and_static_serving(self) -> None:
        status, headers, body = _invoke_handler(self.db, "GET", "/api/health")
        self.assertEqual(status, 200)
        self.assertTrue(body["success"])
        self.assertEqual(headers.get("access-control-allow-origin"), "*")

        opt_status, opt_headers, _ = _invoke_handler(self.db, "OPTIONS", "/api/students")
        self.assertEqual(opt_status, 204)
        self.assertIn("DELETE", opt_headers.get("access-control-allow-methods", ""))

        html_status, _, html_body = _invoke_handler(self.db, "GET", "/")
        self.assertEqual(html_status, 200)
        self.assertIn("SiswaHub", html_body)

        js_status, js_headers, js_body = _invoke_handler(self.db, "GET", "/assets/js/app.js")
        self.assertEqual(js_status, 200)
        self.assertIn("application/javascript", js_headers.get("content-type", ""))
        self.assertIn("SAMPLE_STUDENTS", js_body)

        # Sensitive backend files and traversal paths must not be served statically
        secret_status, _, _ = _invoke_handler(self.db, "GET", "/server.py")
        self.assertEqual(secret_status, 404)
        traversal_status, _, _ = _invoke_handler(self.db, "GET", "/assets/../server.py")
        self.assertEqual(traversal_status, 404)

    def test_full_crud_lifecycle_with_custom_fields(self) -> None:
        # 1. Create
        payload = {
            "nis": "2026999",
            "nama": "Rizky Pratama",
            "kelas": "XI RPL 1",
            "jurusan": "Rekayasa Perangkat Lunak",
            "jenis_kelamin": "Laki-laki",
            "email": "rizky@sekolah.sch.id",
            "telepon": "081200001111",
            "alamat": "Jl. Pahlawan No. 10",
            "status": "Aktif",
            "nilai_rata": 90.5,
            "custom_fields": {
                "Ekstrakurikuler": "Basket",
                "Beasiswa": "KIP",
            },
        }
        status, _, created_resp = _invoke_handler(self.db, "POST", "/api/students", payload)
        self.assertEqual(status, 201)
        self.assertTrue(created_resp["success"])
        student = created_resp["data"]
        student_id = student["id"]
        self.assertEqual(student["nis"], "2026999")
        self.assertEqual(student["custom_fields"]["Ekstrakurikuler"], "Basket")

        # 2. Read single & search list (including custom_fields match)
        status, _, get_resp = _invoke_handler(self.db, "GET", f"/api/students/{student_id}")
        self.assertEqual(status, 200)
        self.assertEqual(get_resp["data"]["nama"], "Rizky Pratama")

        status, _, list_resp = _invoke_handler(self.db, "GET", "/api/students?search=Basket")
        self.assertEqual(status, 200)
        self.assertEqual(list_resp["count"], 1)

        # 3. Update (PUT & PATCH)
        status, _, put_resp = _invoke_handler(
            self.db,
            "PUT",
            f"/api/students/{student_id}",
            {
                **payload,
                "nama": "Rizky Pratama Putra",
                "nilai_rata": 93.0,
                "custom_fields": {"Ekstrakurikuler": "Futsal"},
            },
        )
        self.assertEqual(status, 200)
        self.assertEqual(put_resp["data"]["nama"], "Rizky Pratama Putra")
        self.assertEqual(put_resp["data"]["custom_fields"]["Ekstrakurikuler"], "Futsal")

        status, _, patch_resp = _invoke_handler(
            self.db,
            "PATCH",
            f"/api/students/{student_id}",
            {"status": "Lulus"},
        )
        self.assertEqual(status, 200)
        self.assertEqual(patch_resp["data"]["status"], "Lulus")

        # 4. Delete
        status, _, del_resp = _invoke_handler(self.db, "DELETE", f"/api/students/{student_id}")
        self.assertEqual(status, 200)
        self.assertEqual(del_resp["data"]["id"], student_id)

        status, _, missing_resp = _invoke_handler(self.db, "GET", f"/api/students/{student_id}")
        self.assertEqual(status, 404)
        self.assertFalse(missing_resp["success"])

    def test_validation_and_duplicate_nis_conflict(self) -> None:
        # Missing required fields -> 400
        status, _, err_resp = _invoke_handler(
            self.db, "POST", "/api/students", {"nama": "Tanpa NIS"}
        )
        self.assertEqual(status, 400)
        self.assertFalse(err_resp["success"])

        # Invalid score -> 400
        status, _, score_err = _invoke_handler(
            self.db,
            "POST",
            "/api/students",
            {
                "nis": "2026100",
                "nama": "Tester",
                "kelas": "X IPA 1",
                "jurusan": "IPA",
                "nilai_rata": 150,
            },
        )
        self.assertEqual(status, 400)
        self.assertFalse(score_err["success"])

        # Duplicate NIS -> 409
        valid = {
            "nis": "2026101",
            "nama": "Siswa Satu",
            "kelas": "X IPA 1",
            "jurusan": "IPA",
        }
        status1, _, _ = _invoke_handler(self.db, "POST", "/api/students", valid)
        self.assertEqual(status1, 201)

        status2, _, dup_resp = _invoke_handler(self.db, "POST", "/api/students", valid)
        self.assertEqual(status2, 409)
        self.assertFalse(dup_resp["success"])

    def test_seed_stats_and_export(self) -> None:
        status, _, seed_resp = _invoke_handler(self.db, "POST", "/api/students/seed")
        self.assertEqual(status, 200)
        self.assertEqual(seed_resp["inserted"], 6)
        self.assertEqual(seed_resp["count"], 6)

        # Seeding again should be idempotent
        status, _, seed_again = _invoke_handler(self.db, "POST", "/api/students/seed")
        self.assertEqual(status, 200)
        self.assertEqual(seed_again["inserted"], 0)

        status, _, stats_resp = _invoke_handler(self.db, "GET", "/api/stats")
        self.assertEqual(status, 200)
        self.assertEqual(stats_resp["data"]["total"], 6)
        self.assertEqual(stats_resp["data"]["aktif"], 4)

        status, csv_headers, csv_body = _invoke_handler(
            self.db, "GET", "/api/students/export?format=csv"
        )
        self.assertEqual(status, 200)
        self.assertIn("text/csv", csv_headers.get("content-type", ""))
        self.assertIn("Alya Putri Rahmawati", csv_body)

        status, json_headers, json_body = _invoke_handler(
            self.db, "GET", "/api/students/export?format=json&status=Lulus"
        )
        self.assertEqual(status, 200)
        self.assertIn("application/json", json_headers.get("content-type", ""))
        self.assertEqual(json_body["count"], 1)

    def test_error_handling_filters_and_csv_formula_safety(self) -> None:
        # Invalid student ID -> 400
        status, _, bad_id = _invoke_handler(self.db, "GET", "/api/students/abc")
        self.assertEqual(status, 400)
        self.assertFalse(bad_id["success"])

        # Empty body on POST -> 400
        status, _, empty_body = _invoke_handler(self.db, "POST", "/api/students", None)
        self.assertEqual(status, 400)
        self.assertFalse(empty_body["success"])

        # Create student with formula-like field value & verify safe CSV export
        status, _, _ = _invoke_handler(
            self.db,
            "POST",
            "/api/students",
            {
                "nis": "2026777",
                "nama": "=CMD('calc')",
                "kelas": "X IPS 1",
                "jurusan": "IPS",
                "status": "Aktif",
                "nilai_rata": 82.0,
            },
        )
        self.assertEqual(status, 201)

        status, _, csv_text = _invoke_handler(
            self.db, "GET", "/api/students/export?format=csv"
        )
        self.assertEqual(status, 200)
        self.assertIn("'=CMD('calc')", csv_text)

    def test_frontend_dom_ids_and_server_auto_seed(self) -> None:
        html = (ROOT_DIR / "index.html").read_text(encoding="utf-8")
        js = (ROOT_DIR / "assets" / "js" / "app.js").read_text(encoding="utf-8")

        html_ids = set(re.findall(r'id="([^"]+)"', html))
        js_ids = set(re.findall(r'getElementById\("([^"]+)"\)', js))
        close_targets = set(re.findall(r'data-close-modal="([^"]+)"', html))

        self.assertEqual(js_ids - html_ids, set())
        self.assertEqual(close_targets - html_ids, set())

        seeded_db_path = Path(self.temp_dir.name) / "seeded.db"
        server = SiswaHTTPServer(
            ("127.0.0.1", 0), db_path=seeded_db_path, auto_seed=True, quiet=True
        )
        try:
            self.assertEqual(len(server.db.list_students()), 6)
        finally:
            server.server_close()


if __name__ == "__main__":
    unittest.main()
