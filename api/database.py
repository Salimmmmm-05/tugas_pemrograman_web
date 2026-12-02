"""SQLite database layer for Sistem Manajemen Siswa."""

from __future__ import annotations

import contextlib
import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator

DEFAULT_DB_PATH = Path(__file__).resolve().parent.parent / "data" / "students.db"

ALLOWED_STATUSES = ("Aktif", "Lulus", "Cuti", "Nonaktif")
ALLOWED_GENDERS = ("Laki-laki", "Perempuan")
SORTABLE_COLUMNS = {
    "id": "id",
    "nis": "nis",
    "nama": "nama",
    "kelas": "kelas",
    "jurusan": "jurusan",
    "status": "status",
    "nilai_rata": "nilai_rata",
    "created_at": "created_at",
    "updated_at": "updated_at",
}

SAMPLE_STUDENTS: list[dict[str, Any]] = [
    {
        "nis": "2026001",
        "nama": "Alya Putri Rahmawati",
        "kelas": "XI RPL 1",
        "jurusan": "Rekayasa Perangkat Lunak",
        "jenis_kelamin": "Perempuan",
        "email": "alya.putri@sekolah.sch.id",
        "telepon": "081234567801",
        "alamat": "Jl. Merdeka No. 14, Bandung",
        "status": "Aktif",
        "nilai_rata": 91.5,
        "custom_fields": {
            "Ekstrakurikuler": "Robotika",
            "Beasiswa": "Prestasi Akademik",
        },
    },
    {
        "nis": "2026002",
        "nama": "Bima Pratama Wijaya",
        "kelas": "XII IPA 2",
        "jurusan": "IPA",
        "jenis_kelamin": "Laki-laki",
        "email": "bima.pratama@sekolah.sch.id",
        "telepon": "081234567802",
        "alamat": "Jl. Diponegoro No. 27, Semarang",
        "status": "Aktif",
        "nilai_rata": 88.0,
        "custom_fields": {
            "Ekstrakurikuler": "Basket",
            "Wali Kelas": "Ibu Ratna Sari",
        },
    },
    {
        "nis": "2026003",
        "nama": "Citra Dewi Lestari",
        "kelas": "X TKJ 1",
        "jurusan": "Teknik Komputer dan Jaringan",
        "jenis_kelamin": "Perempuan",
        "email": "citra.dewi@sekolah.sch.id",
        "telepon": "081234567803",
        "alamat": "Jl. Ahmad Yani No. 5, Surabaya",
        "status": "Aktif",
        "nilai_rata": 85.4,
        "custom_fields": {
            "Ekstrakurikuler": "Klub Jaringan",
        },
    },
    {
        "nis": "2025014",
        "nama": "Dimas Saputra Nugroho",
        "kelas": "XII IPS 1",
        "jurusan": "IPS",
        "jenis_kelamin": "Laki-laki",
        "email": "dimas.saputra@sekolah.sch.id",
        "telepon": "081234567804",
        "alamat": "Jl. Sudirman No. 88, Yogyakarta",
        "status": "Lulus",
        "nilai_rata": 89.2,
        "custom_fields": {
            "Tahun Lulus": "2026",
            "Universitas Tujuan": "UGM",
        },
    },
    {
        "nis": "2026005",
        "nama": "Eka Nurul Hidayah",
        "kelas": "XI DKV 2",
        "jurusan": "Desain Komunikasi Visual",
        "jenis_kelamin": "Perempuan",
        "email": "eka.nurul@sekolah.sch.id",
        "telepon": "081234567805",
        "alamat": "Jl. Gatot Subroto No. 19, Malang",
        "status": "Cuti",
        "nilai_rata": 83.0,
        "custom_fields": {
            "Alasan Cuti": "Pertukaran Pelajar",
        },
    },
    {
        "nis": "2026006",
        "nama": "Fajar Ramadhan Hakim",
        "kelas": "XI RPL 2",
        "jurusan": "Rekayasa Perangkat Lunak",
        "jenis_kelamin": "Laki-laki",
        "email": "fajar.ramadhan@sekolah.sch.id",
        "telepon": "081234567806",
        "alamat": "Jl. Asia Afrika No. 41, Bandung",
        "status": "Aktif",
        "nilai_rata": 94.0,
        "custom_fields": {
            "Ekstrakurikuler": "Competitive Programming",
            "Prestasi": "Juara 1 LKS Web Tech",
        },
    },
]


class ValidationError(Exception):
    """Raised when input payload fails validation."""

    def __init__(self, message: str, fields: dict[str, str] | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.fields = fields or {}


class ConflictError(Exception):
    """Raised when unique constraint (e.g. NIS) conflicts."""


class NotFoundError(Exception):
    """Raised when requested student record does not exist."""


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def _parse_custom_fields(raw_value: Any) -> dict[str, str]:
    if raw_value is None or raw_value == "":
        return {}
    if isinstance(raw_value, str):
        try:
            raw_value = json.loads(raw_value)
        except json.JSONDecodeError as exc:
            raise ValidationError(
                "Format custom_fields harus berupa JSON objek yang valid."
            ) from exc
    if not isinstance(raw_value, dict):
        raise ValidationError("custom_fields harus berupa objek key-value.")

    cleaned: dict[str, str] = {}
    for k, v in raw_value.items():
        key = str(k).strip()
        if not key:
            continue
        cleaned[key] = "" if v is None else str(v).strip()
    return cleaned


def _row_to_dict(row: sqlite3.Row) -> dict[str, Any]:
    try:
        custom_fields = json.loads(row["custom_fields"] or "{}")
    except json.JSONDecodeError:
        custom_fields = {}
    return {
        "id": row["id"],
        "nis": row["nis"],
        "nama": row["nama"],
        "kelas": row["kelas"],
        "jurusan": row["jurusan"],
        "jenis_kelamin": row["jenis_kelamin"],
        "email": row["email"],
        "telepon": row["telepon"],
        "alamat": row["alamat"],
        "status": row["status"],
        "nilai_rata": row["nilai_rata"],
        "custom_fields": custom_fields,
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
    }


def validate_student_payload(
    payload: dict[str, Any], partial: bool = False
) -> dict[str, Any]:
    """Validate and normalize student payload for create or update."""
    if not isinstance(payload, dict):
        raise ValidationError("Body permintaan harus berupa objek JSON.")

    errors: dict[str, str] = {}
    cleaned: dict[str, Any] = {}

    required_fields = ("nis", "nama", "kelas", "jurusan")
    for field in required_fields:
        if field in payload:
            val = str(payload[field]).strip()
            if not val:
                errors[field] = f"Field '{field}' tidak boleh kosong."
            else:
                cleaned[field] = val
        elif not partial:
            errors[field] = f"Field '{field}' wajib diisi."

    if "jenis_kelamin" in payload:
        gender = str(payload["jenis_kelamin"]).strip()
        if gender not in ALLOWED_GENDERS:
            errors["jenis_kelamin"] = (
                f"Jenis kelamin harus salah satu dari: {', '.join(ALLOWED_GENDERS)}."
            )
        else:
            cleaned["jenis_kelamin"] = gender
    elif not partial:
        cleaned["jenis_kelamin"] = "Laki-laki"

    if "status" in payload:
        status = str(payload["status"]).strip()
        if status not in ALLOWED_STATUSES:
            errors["status"] = (
                f"Status harus salah satu dari: {', '.join(ALLOWED_STATUSES)}."
            )
        else:
            cleaned["status"] = status
    elif not partial:
        cleaned["status"] = "Aktif"

    if "email" in payload:
        email = str(payload["email"] or "").strip()
        if email and ("@" not in email or "." not in email.split("@")[-1]):
            errors["email"] = "Format email tidak valid."
        else:
            cleaned["email"] = email
    elif not partial:
        cleaned["email"] = ""

    for text_field in ("telepon", "alamat"):
        if text_field in payload:
            cleaned[text_field] = str(payload[text_field] or "").strip()
        elif not partial:
            cleaned[text_field] = ""

    if "nilai_rata" in payload:
        raw_score = payload["nilai_rata"]
        if raw_score is None or raw_score == "":
            cleaned["nilai_rata"] = None
        else:
            try:
                score = float(raw_score)
            except (TypeError, ValueError):
                errors["nilai_rata"] = "Nilai rata-rata harus berupa angka."
            else:
                if not (0.0 <= score <= 100.0):
                    errors["nilai_rata"] = "Nilai rata-rata harus di antara 0 dan 100."
                else:
                    cleaned["nilai_rata"] = round(score, 2)
    elif not partial:
        cleaned["nilai_rata"] = None

    if "custom_fields" in payload:
        try:
            cleaned["custom_fields"] = _parse_custom_fields(payload["custom_fields"])
        except ValidationError as exc:
            errors["custom_fields"] = exc.message
    elif not partial:
        cleaned["custom_fields"] = {}

    if errors:
        first_msg = next(iter(errors.values()))
        raise ValidationError(first_msg, errors)

    return cleaned


class StudentDatabase:
    """Thread-safe per-operation SQLite repository for students."""

    def __init__(self, db_path: Path | str = DEFAULT_DB_PATH, auto_seed: bool = True):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema(auto_seed=auto_seed)

    @contextlib.contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(self.db_path, timeout=10)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def _init_schema(self, auto_seed: bool) -> None:
        is_new_db = not self.db_path.exists() or self.db_path.stat().st_size == 0
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS students (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    nis TEXT NOT NULL UNIQUE,
                    nama TEXT NOT NULL,
                    kelas TEXT NOT NULL,
                    jurusan TEXT NOT NULL,
                    jenis_kelamin TEXT NOT NULL DEFAULT 'Laki-laki',
                    email TEXT NOT NULL DEFAULT '',
                    telepon TEXT NOT NULL DEFAULT '',
                    alamat TEXT NOT NULL DEFAULT '',
                    status TEXT NOT NULL DEFAULT 'Aktif',
                    nilai_rata REAL,
                    custom_fields TEXT NOT NULL DEFAULT '{}',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
                """
            )
            conn.commit()
            if auto_seed and is_new_db:
                row = conn.execute("SELECT COUNT(*) AS cnt FROM students").fetchone()
                if row["cnt"] == 0:
                    self._insert_seed_rows(conn)

    def _insert_seed_rows(self, conn: sqlite3.Connection) -> int:
        inserted = 0
        now = _utc_now_iso()
        for item in SAMPLE_STUDENTS:
            existing = conn.execute(
                "SELECT id FROM students WHERE nis = ?", (item["nis"],)
            ).fetchone()
            if existing:
                continue
            conn.execute(
                """
                INSERT INTO students (
                    nis, nama, kelas, jurusan, jenis_kelamin, email, telepon,
                    alamat, status, nilai_rata, custom_fields, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    item["nis"],
                    item["nama"],
                    item["kelas"],
                    item["jurusan"],
                    item["jenis_kelamin"],
                    item["email"],
                    item["telepon"],
                    item["alamat"],
                    item["status"],
                    item["nilai_rata"],
                    json.dumps(item["custom_fields"], ensure_ascii=False),
                    now,
                    now,
                ),
            )
            inserted += 1
        conn.commit()
        return inserted

    def seed_sample_data(self) -> int:
        """Insert sample students whose NIS does not yet exist."""
        with self._connect() as conn:
            return self._insert_seed_rows(conn)

    def list_students(
        self,
        search: str = "",
        status: str = "",
        jurusan: str = "",
        jenis_kelamin: str = "",
        sort: str = "id",
        order: str = "desc",
    ) -> list[dict[str, Any]]:
        clauses: list[str] = []
        params: list[Any] = []

        if search:
            like = f"%{search.strip()}%"
            clauses.append(
                "(nis LIKE ? OR nama LIKE ? OR kelas LIKE ? OR jurusan LIKE ? "
                "OR email LIKE ? OR alamat LIKE ? OR custom_fields LIKE ?)"
            )
            params.extend([like] * 7)

        if status:
            clauses.append("status = ?")
            params.append(status.strip())

        if jurusan:
            clauses.append("jurusan = ?")
            params.append(jurusan.strip())

        if jenis_kelamin:
            clauses.append("jenis_kelamin = ?")
            params.append(jenis_kelamin.strip())

        where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        sort_col = SORTABLE_COLUMNS.get(sort, "id")
        sort_dir = "ASC" if order.lower() == "asc" else "DESC"

        sql = f"SELECT * FROM students {where_sql} ORDER BY {sort_col} {sort_dir}, id DESC"
        with self._connect() as conn:
            rows = conn.execute(sql, params).fetchall()
        return [_row_to_dict(r) for r in rows]

    def get_student(self, student_id: int) -> dict[str, Any]:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM students WHERE id = ?", (student_id,)
            ).fetchone()
        if row is None:
            raise NotFoundError(f"Siswa dengan id {student_id} tidak ditemukan.")
        return _row_to_dict(row)

    def create_student(self, payload: dict[str, Any]) -> dict[str, Any]:
        cleaned = validate_student_payload(payload, partial=False)
        now = _utc_now_iso()
        with self._connect() as conn:
            try:
                cursor = conn.execute(
                    """
                    INSERT INTO students (
                        nis, nama, kelas, jurusan, jenis_kelamin, email, telepon,
                        alamat, status, nilai_rata, custom_fields, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        cleaned["nis"],
                        cleaned["nama"],
                        cleaned["kelas"],
                        cleaned["jurusan"],
                        cleaned["jenis_kelamin"],
                        cleaned["email"],
                        cleaned["telepon"],
                        cleaned["alamat"],
                        cleaned["status"],
                        cleaned["nilai_rata"],
                        json.dumps(cleaned["custom_fields"], ensure_ascii=False),
                        now,
                        now,
                    ),
                )
                conn.commit()
                new_id = cursor.lastrowid
            except sqlite3.IntegrityError as exc:
                raise ConflictError(
                    f"NIS '{cleaned['nis']}' sudah terdaftar."
                ) from exc
        return self.get_student(int(new_id))

    def update_student(
        self, student_id: int, payload: dict[str, Any], partial: bool = False
    ) -> dict[str, Any]:
        existing = self.get_student(student_id)
        cleaned = validate_student_payload(payload, partial=partial)
        if not cleaned:
            raise ValidationError("Tidak ada field yang diperbarui.")

        merged = {**existing, **cleaned}
        now = _utc_now_iso()

        with self._connect() as conn:
            try:
                conn.execute(
                    """
                    UPDATE students
                    SET nis = ?, nama = ?, kelas = ?, jurusan = ?,
                        jenis_kelamin = ?, email = ?, telepon = ?, alamat = ?,
                        status = ?, nilai_rata = ?, custom_fields = ?, updated_at = ?
                    WHERE id = ?
                    """,
                    (
                        merged["nis"],
                        merged["nama"],
                        merged["kelas"],
                        merged["jurusan"],
                        merged["jenis_kelamin"],
                        merged["email"],
                        merged["telepon"],
                        merged["alamat"],
                        merged["status"],
                        merged["nilai_rata"],
                        json.dumps(merged["custom_fields"], ensure_ascii=False),
                        now,
                        student_id,
                    ),
                )
                conn.commit()
            except sqlite3.IntegrityError as exc:
                raise ConflictError(
                    f"NIS '{merged['nis']}' sudah digunakan oleh siswa lain."
                ) from exc
        return self.get_student(student_id)

    def delete_student(self, student_id: int) -> dict[str, Any]:
        existing = self.get_student(student_id)
        with self._connect() as conn:
            conn.execute("DELETE FROM students WHERE id = ?", (student_id,))
            conn.commit()
        return existing

    def get_stats(self) -> dict[str, Any]:
        with self._connect() as conn:
            summary = conn.execute(
                """
                SELECT
                    COUNT(*) AS total,
                    SUM(CASE WHEN status = 'Aktif' THEN 1 ELSE 0 END) AS aktif,
                    SUM(CASE WHEN status = 'Lulus' THEN 1 ELSE 0 END) AS lulus,
                    SUM(CASE WHEN status = 'Cuti' THEN 1 ELSE 0 END) AS cuti,
                    SUM(CASE WHEN status = 'Nonaktif' THEN 1 ELSE 0 END) AS nonaktif,
                    ROUND(AVG(nilai_rata), 2) AS rata_rata_nilai
                FROM students
                """
            ).fetchone()
            jurusan_rows = conn.execute(
                """
                SELECT jurusan, COUNT(*) AS jumlah
                FROM students
                GROUP BY jurusan
                ORDER BY jumlah DESC, jurusan ASC
                """
            ).fetchall()

        return {
            "total": summary["total"] or 0,
            "aktif": summary["aktif"] or 0,
            "lulus": summary["lulus"] or 0,
            "cuti": summary["cuti"] or 0,
            "nonaktif": summary["nonaktif"] or 0,
            "rata_rata_nilai": summary["rata_rata_nilai"],
            "jurusan": [
                {"jurusan": r["jurusan"], "jumlah": r["jumlah"]} for r in jurusan_rows
            ],
        }
