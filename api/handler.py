"""HTTP request handler for REST API CRUD and static frontend assets."""

from __future__ import annotations

import csv
import io
import json
import mimetypes
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

from api.database import (
    ConflictError,
    NotFoundError,
    StudentDatabase,
    ValidationError,
)

ROOT_DIR = Path(__file__).resolve().parent.parent
MAX_BODY_BYTES = 1024 * 1024  # 1 MB


def _safe_csv_cell(value: Any) -> str:
    text = "" if value is None else str(value)
    if text and text[0] in ("=", "+", "-", "@", "\t", "\r"):
        return f"'{text}"
    return text


def _students_to_csv(students: list[dict[str, Any]]) -> bytes:
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    headers = [
        "id",
        "nis",
        "nama",
        "kelas",
        "jurusan",
        "jenis_kelamin",
        "email",
        "telepon",
        "alamat",
        "status",
        "nilai_rata",
        "custom_fields",
        "created_at",
        "updated_at",
    ]
    writer.writerow(headers)
    for item in students:
        writer.writerow(
            [
                _safe_csv_cell(item.get("id")),
                _safe_csv_cell(item.get("nis")),
                _safe_csv_cell(item.get("nama")),
                _safe_csv_cell(item.get("kelas")),
                _safe_csv_cell(item.get("jurusan")),
                _safe_csv_cell(item.get("jenis_kelamin")),
                _safe_csv_cell(item.get("email")),
                _safe_csv_cell(item.get("telepon")),
                _safe_csv_cell(item.get("alamat")),
                _safe_csv_cell(item.get("status")),
                _safe_csv_cell(item.get("nilai_rata")),
                _safe_csv_cell(
                    json.dumps(item.get("custom_fields", {}), ensure_ascii=False)
                ),
                _safe_csv_cell(item.get("created_at")),
                _safe_csv_cell(item.get("updated_at")),
            ]
        )
    return ("\ufeff" + buffer.getvalue()).encode("utf-8")


class StudentAPIHandler(BaseHTTPRequestHandler):
    """Handles REST API endpoints under /api/* and static frontend files."""

    db: StudentDatabase
    root_dir: Path = ROOT_DIR

    def log_message(self, format: str, *args: Any) -> None:
        """Suppress noisy stderr logs during tests unless overridden."""
        if getattr(self.server, "quiet", False):
            return
        super().log_message(format, *args)

    def _send_cors_headers(self) -> None:
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header(
            "Access-Control-Allow-Methods", "GET, POST, PUT, PATCH, DELETE, OPTIONS"
        )
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")

    def _send_json(self, status: int, payload: dict[str, Any]) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self._send_cors_headers()
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _send_error_json(
        self, status: int, message: str, fields: dict[str, str] | None = None
    ) -> None:
        payload: dict[str, Any] = {"success": False, "error": message}
        if fields:
            payload["fields"] = fields
        self._send_json(status, payload)

    def _read_json_body(self) -> dict[str, Any]:
        raw_length = self.headers.get("Content-Length", "0")
        try:
            length = int(raw_length)
        except ValueError as exc:
            raise ValidationError("Header Content-Length tidak valid.") from exc

        if length <= 0:
            raise ValidationError("Request body JSON tidak boleh kosong.")
        if length > MAX_BODY_BYTES:
            raise ValidationError("Ukuran request body melebihi batas 1 MB.")

        raw_bytes = self.rfile.read(length)
        try:
            data = json.loads(raw_bytes.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise ValidationError("Format JSON tidak valid.") from exc

        if not isinstance(data, dict):
            raise ValidationError("Payload JSON harus berupa objek.")
        return data

    def _extract_filter_params(self, query: dict[str, list[str]]) -> dict[str, str]:
        return {
            "search": query.get("search", [""])[0],
            "status": query.get("status", [""])[0],
            "jurusan": query.get("jurusan", [""])[0],
            "jenis_kelamin": query.get("jenis_kelamin", [""])[0],
            "sort": query.get("sort", ["id"])[0],
            "order": query.get("order", ["desc"])[0],
        }

    def _parse_student_id(self, segment: str) -> int | None:
        if not segment.isdigit():
            return None
        value = int(segment)
        return value if value > 0 else None

    def _serve_static(self, path: str) -> None:
        clean_path = path.lstrip("/") or "index.html"
        root_resolved = self.root_dir.resolve()
        target = (root_resolved / clean_path).resolve()

        allowed_index = (root_resolved / "index.html").resolve()
        allowed_assets = (root_resolved / "assets").resolve()
        is_allowed_target = target == allowed_index or target.is_relative_to(
            allowed_assets
        )

        if not is_allowed_target or not target.is_file():
            self._send_error_json(HTTPStatus.NOT_FOUND, "File tidak ditemukan.")
            return

        mime_type, _ = mimetypes.guess_type(str(target))
        if target.suffix == ".js":
            mime_type = "application/javascript"
        elif target.suffix == ".css":
            mime_type = "text/css"
        elif target.suffix == ".html":
            mime_type = "text/html"
        content_type = f"{mime_type or 'application/octet-stream'}; charset=utf-8"

        data = target.read_bytes()
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_OPTIONS(self) -> None:
        self.send_response(HTTPStatus.NO_CONTENT)
        self._send_cors_headers()
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path.rstrip("/") or "/"
        query = parse_qs(parsed.query)

        if not path.startswith("/api"):
            self._serve_static(path)
            return

        if path == "/api/health":
            self._send_json(
                HTTPStatus.OK,
                {
                    "success": True,
                    "service": "SiswaHub REST API",
                    "status": "healthy",
                },
            )
            return

        if path == "/api/stats":
            self._send_json(
                HTTPStatus.OK,
                {"success": True, "data": self.db.get_stats()},
            )
            return

        if path == "/api/students":
            filters = self._extract_filter_params(query)
            students = self.db.list_students(**filters)
            self._send_json(
                HTTPStatus.OK,
                {"success": True, "count": len(students), "data": students},
            )
            return

        if path == "/api/students/export":
            filters = self._extract_filter_params(query)
            students = self.db.list_students(**filters)
            fmt = query.get("format", ["csv"])[0].lower()
            if fmt == "json":
                body = json.dumps(
                    {"count": len(students), "data": students},
                    ensure_ascii=False,
                    indent=2,
                ).encode("utf-8")
                self.send_response(HTTPStatus.OK)
                self._send_cors_headers()
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header(
                    "Content-Disposition", 'attachment; filename="data_siswa.json"'
                )
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                return

            if fmt == "csv":
                csv_bytes = _students_to_csv(students)
                self.send_response(HTTPStatus.OK)
                self._send_cors_headers()
                self.send_header("Content-Type", "text/csv; charset=utf-8")
                self.send_header(
                    "Content-Disposition", 'attachment; filename="data_siswa.csv"'
                )
                self.send_header("Content-Length", str(len(csv_bytes)))
                self.end_headers()
                self.wfile.write(csv_bytes)
                return

            self._send_error_json(
                HTTPStatus.BAD_REQUEST,
                "Format export harus 'csv' atau 'json'.",
            )
            return

        if path.startswith("/api/students/"):
            segment = path.removeprefix("/api/students/")
            student_id = self._parse_student_id(segment)
            if student_id is None:
                self._send_error_json(
                    HTTPStatus.BAD_REQUEST, "ID siswa harus berupa angka positif."
                )
                return
            try:
                student = self.db.get_student(student_id)
            except NotFoundError as exc:
                self._send_error_json(HTTPStatus.NOT_FOUND, str(exc))
                return
            self._send_json(HTTPStatus.OK, {"success": True, "data": student})
            return

        self._send_error_json(HTTPStatus.NOT_FOUND, "Endpoint API tidak ditemukan.")

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path.rstrip("/")

        if path == "/api/students/seed":
            inserted = self.db.seed_sample_data()
            students = self.db.list_students()
            self._send_json(
                HTTPStatus.OK,
                {
                    "success": True,
                    "inserted": inserted,
                    "count": len(students),
                    "data": students,
                },
            )
            return

        if path == "/api/students":
            try:
                payload = self._read_json_body()
                created = self.db.create_student(payload)
            except ValidationError as exc:
                self._send_error_json(
                    HTTPStatus.BAD_REQUEST, exc.message, exc.fields
                )
                return
            except ConflictError as exc:
                self._send_error_json(HTTPStatus.CONFLICT, str(exc))
                return
            self._send_json(
                HTTPStatus.CREATED,
                {
                    "success": True,
                    "message": "Data siswa berhasil ditambahkan.",
                    "data": created,
                },
            )
            return

        self._send_error_json(HTTPStatus.NOT_FOUND, "Endpoint API tidak ditemukan.")

    def _handle_update(self, partial: bool) -> None:
        parsed = urlparse(self.path)
        path = parsed.path.rstrip("/")
        if not path.startswith("/api/students/"):
            self._send_error_json(HTTPStatus.NOT_FOUND, "Endpoint API tidak ditemukan.")
            return

        segment = path.removeprefix("/api/students/")
        student_id = self._parse_student_id(segment)
        if student_id is None:
            self._send_error_json(
                HTTPStatus.BAD_REQUEST, "ID siswa harus berupa angka positif."
            )
            return

        try:
            payload = self._read_json_body()
            updated = self.db.update_student(student_id, payload, partial=partial)
        except NotFoundError as exc:
            self._send_error_json(HTTPStatus.NOT_FOUND, str(exc))
            return
        except ValidationError as exc:
            self._send_error_json(HTTPStatus.BAD_REQUEST, exc.message, exc.fields)
            return
        except ConflictError as exc:
            self._send_error_json(HTTPStatus.CONFLICT, str(exc))
            return

        self._send_json(
            HTTPStatus.OK,
            {
                "success": True,
                "message": "Data siswa berhasil diperbarui.",
                "data": updated,
            },
        )

    def do_PUT(self) -> None:
        self._handle_update(partial=False)

    def do_PATCH(self) -> None:
        self._handle_update(partial=True)

    def do_DELETE(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path.rstrip("/")
        if not path.startswith("/api/students/"):
            self._send_error_json(HTTPStatus.NOT_FOUND, "Endpoint API tidak ditemukan.")
            return

        segment = path.removeprefix("/api/students/")
        student_id = self._parse_student_id(segment)
        if student_id is None:
            self._send_error_json(
                HTTPStatus.BAD_REQUEST, "ID siswa harus berupa angka positif."
            )
            return

        try:
            deleted = self.db.delete_student(student_id)
        except NotFoundError as exc:
            self._send_error_json(HTTPStatus.NOT_FOUND, str(exc))
            return

        self._send_json(
            HTTPStatus.OK,
            {
                "success": True,
                "message": "Data siswa berhasil dihapus.",
                "data": deleted,
            },
        )
