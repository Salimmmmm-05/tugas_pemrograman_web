"""Entry point server REST API & Dashboard Sistem Manajemen Siswa."""

from __future__ import annotations

import argparse
from http.server import ThreadingHTTPServer
from pathlib import Path

from api.database import DEFAULT_DB_PATH, StudentDatabase
from api.handler import StudentAPIHandler


class SiswaHTTPServer(ThreadingHTTPServer):
    """Threaded HTTP server carrying shared StudentDatabase reference."""

    def __init__(
        self,
        server_address: tuple[str, int],
        db_path: Path | str = DEFAULT_DB_PATH,
        auto_seed: bool = True,
        quiet: bool = False,
    ) -> None:
        self.quiet = quiet
        database = StudentDatabase(db_path=db_path, auto_seed=auto_seed)

        class BoundHandler(StudentAPIHandler):
            db = database

        super().__init__(server_address, BoundHandler)
        self.db = database


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Jalankan server Sistem Manajemen Siswa (REST API + Web UI)."
    )
    parser.add_argument("--host", default="127.0.0.1", help="Host server (default: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=8000, help="Port server (default: 8000)")
    parser.add_argument(
        "--db",
        default=str(DEFAULT_DB_PATH),
        help="Path file database SQLite",
    )
    args = parser.parse_args()

    server = SiswaHTTPServer((args.host, args.port), db_path=args.db)
    print(f"SiswaHub berjalan di http://{args.host}:{args.port}")
    print(f"REST API endpoint  : http://{args.host}:{args.port}/api/students")
    print(f"Database SQLite    : {Path(args.db).resolve()}")
    print("Tekan Ctrl+C untuk menghentikan server.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nServer dihentikan.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
