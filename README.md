# SiswaHub — Sistem Manajemen Siswa (CRUD & REST API)

Aplikasi CRUD **Sistem Manajemen Siswa** yang terintegrasi dengan **REST API** serta mendukung **Atribut Bebas (`custom_fields`)**. Proyek ini dirancang fleksibel sehingga dapat langsung dijalankan dengan **Backend REST API Lokal (Python + SQLite)** maupun dihubungkan ke **API Eksternal / MockAPI.io** langsung dari browser.

## Fitur Utama

- **CRUD Lengkap Terintegrasi API**: Tambah (`POST`), Tampil & Cari (`GET`), Ubah (`PUT`/`PATCH`), dan Hapus (`DELETE`) data siswa secara real-time.
- **Data Bebas / Atribut Tambahan (`custom_fields`)**: Tambahkan kolom/field dinamis sesuai kebutuhan (misalnya *Ekstrakurikuler*, *Beasiswa*, *Wali Kelas*, *Prestasi*, dll.).
- **Dual Mode Integrasi API**:
  - **Mode API Lokal**: Backend REST API berbasis Python standar (`http.server` + `sqlite3`) tanpa perlu instalasi library tambahan (`pip`).
  - **Mode API Eksternal / MockAPI**: Masukkan URL endpoint MockAPI.io atau REST API lain langsung dari tombol **Konfigurasi API** di UI.
- **Dashboard & Filter Lengkap**: Kartu ringkasan KPI, pencarian multi-kolom (termasuk data bebas), filter Status/Jurusan/Gender, pengurutan data, dan modal detail JSON.
- **Export Data**: Unduh data terfilter ke format **CSV** atau **JSON** langsung dari antarmuka maupun melalui endpoint `/api/students/export`.
- **Live API Request Log**: Panel inspektor bawaan di UI untuk memantau metode HTTP, URL, status code, waktu respons (`ms`), dan payload JSON secara langsung.

---

## Struktur Proyek

```text
Tugas_praktikum/
├── api/
│   ├── __init__.py
│   ├── database.py       # Layer SQLite, validasi payload, & data contoh
│   └── handler.py        # Handler REST API (/api/*) & static file server
├── assets/
│   ├── css/
│   │   └── styles.css    # Styling dashboard & modal responsif
│   └── js/
│       └── app.js        # Logika frontend CRUD, MockAPI/Lokal, & Inspector
├── tests/
│   └── test_api.py       # Automated unit & integration tests
├── index.html            # Halaman utama Web UI
├── server.py             # Entry point server Python lokal
├── .gitignore
└── README.md
```

---

## Cara Menjalankan

### Opsi 1 — Mode Lengkap (API Lokal Python + SQLite + Web UI)

1. Pastikan Python 3 sudah terpasang (`python --version`).
2. Jalankan server dari folder proyek:
   ```bash
   python server.py
   ```
3. Buka browser dan akses:
   ```text
   http://127.0.0.1:8000
   ```
   Database `data/students.db` otomatis dibuat dan diisi 6 data contoh saat pertama kali dijalankan.

### Opsi 2 — Mode Frontend + API Eksternal (MockAPI.io)

1. Buat project gratis di [mockapi.io](https://mockapi.io/) dan buat resource bernama `students`.
2. Buka `index.html` (atau jalankan via server statis / GitHub Pages).
3. Klik tombol **Status API / Konfigurasi API** di pojok kanan atas, pilih **API Eksternal / MockAPI.io**, tempel URL endpoint Anda (contoh: `https://xxxx.mockapi.io/api/v1/students`), lalu klik **Simpan & Hubungkan**.
4. Klik **Muat Contoh** untuk mengirim 6 data siswa awal melalui `POST`.

---

## Dokumentasi Endpoint REST API

| Method | Endpoint | Deskripsi |
| :--- | :--- | :--- |
| `GET` | `/api/health` | Cek status kesehatan server API |
| `GET` | `/api/stats` | Statistik ringkasan siswa & jurusan |
| `GET` | `/api/students` | Ambil daftar siswa (mendukung `?search=`, `?status=`, `?jurusan=`, `?jenis_kelamin=`, `?sort=`, `?order=`) |
| `GET` | `/api/students/{id}` | Ambil detail 1 siswa berdasarkan `id` |
| `POST` | `/api/students` | Tambah siswa baru |
| `PUT` | `/api/students/{id}` | Perbarui seluruh data siswa |
| `PATCH` | `/api/students/{id}` | Perbarui sebagian field siswa |
| `DELETE` | `/api/students/{id}` | Hapus data siswa |
| `POST` | `/api/students/seed` | Muat data contoh ke SQLite |
| `GET` | `/api/students/export?format=csv` | Unduh data dalam format `csv` atau `json` |

### Contoh Request `POST /api/students`

```json
{
  "nis": "2026010",
  "nama": "Nadia Kusuma",
  "kelas": "XI RPL 1",
  "jurusan": "Rekayasa Perangkat Lunak",
  "jenis_kelamin": "Perempuan",
  "email": "nadia@sekolah.sch.id",
  "telepon": "081234567890",
  "alamat": "Jl. Melati No. 8, Bandung",
  "status": "Aktif",
  "nilai_rata": 92.5,
  "custom_fields": {
    "Ekstrakurikuler": "Karya Ilmiah",
    "Beasiswa": "Prestasi"
  }
}
```

---

## Menjalankan Pengujian (Tests)

Jalankan test suite menggunakan `unittest`:

```bash
python -m unittest discover -s tests -v
```

---

## Panduan Push ke GitHub

Repositori ini sudah diinisialisasi secara lokal dengan Git pada branch `main`. Untuk mengunggahnya ke GitHub:

1. **Buat repository baru** di GitHub (`https://github.com/new`), misalnya bernama `sistem-manajemen-siswa` (jangan centang *Add a README file* atau *.gitignore* agar tidak bentrok).
2. **Atur identitas Git** (jika belum pernah diatur di perangkat Anda):
   ```bash
   git config user.name "Nama Anda"
   git config user.email "email-github-anda@example.com"
   git commit --amend --reset-author --no-edit
   ```
3. **Hubungkan remote & push ke GitHub**:
   ```bash
   git remote add origin https://github.com/USERNAME/sistem-manajemen-siswa.git
   git branch -M main
   git push -u origin main
   ```
