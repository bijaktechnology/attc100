# Attendance Sync C100

**Attendance Sync C100** adalah aplikasi middleware desktop berbasis Python yang berfungsi untuk menghubungkan mesin absensi **ZKTeco** dengan sistem **Frappe/ERPNext**.

Aplikasi ini bekerja secara otomatis menarik data *log* kehadiran dari mesin sidik jari, menyimpannya sementara di database lokal (SQLite) untuk keamanan data, lalu mengirimkannya ke server ERP secara real-time atau terjadwal.

## 🚀 Fitur Utama

*   **ZKTeco Integration**: Kompatibel dengan mesin ZKTeco (protokol UDP/TCP) menggunakan library `pyzk`.
*   **Frappe/ERPNext Sync**: Mengirim data ke DocType `Employee Checkin` dengan autentikasi API Key/Secret yang aman.
*   **Offline Buffering**: Data disimpan di SQLite lokal terlebih dahulu. Jika internet mati, data tidak hilang dan akan dikirim otomatis saat koneksi kembali.
*   **User Friendly GUI**: Dilengkapi antarmuka visual (Tkinter) untuk memantau status koneksi dan log aktivitas.
*   **Configuration Manager**: Pengaturan IP Mesin, URL Server, dan API Key dapat diubah langsung melalui menu GUI tanpa mengedit file teks.
*   **Auto-Start**: Opsi untuk menjalankan aplikasi otomatis saat Windows menyala (via Registry).
*   **Auto-Update**: Fitur pembaruan otomatis yang terintegrasi dengan **GitHub Private Repository**. Aplikasi akan mendeteksi rilis baru, mengunduh, dan menginstal update tanpa intervensi manual.

## 🛠️ Teknologi

*   **Language**: Python 3.10+
*   **GUI**: Tkinter
*   **Database**: SQLite3
*   **Networking**: Requests, PyZK
*   **Packaging**: PyInstaller (untuk build .exe)

## 📦 Struktur Folder Distribusi

Saat mendistribusikan aplikasi ke klien (cabang/kantor), struktur folder yang disarankan adalah:

```text
AttendanceSync/
├── AttendanceSync.exe   # Aplikasi Utama
└── config.json          # Konfigurasi (Opsional, agar siap pakai)
```
*Catatan: File `attendance_data.db` dan `attendance_sync.log` akan dibuat otomatis saat aplikasi dijalankan.*

## 🔧 Panduan Instalasi & Penggunaan

### Untuk Pengguna Akhir (Client/Windows)
1.  Download dan ekstrak folder aplikasi.
2.  Jalankan file **`AttendanceSync.exe`**.
3.  Klik tombol **Settings** untuk mengatur:
    *   **ZKTeco IP/Port**: Alamat IP mesin fingerprint.
    *   **Frappe URL**: Alamat server ERP (misal: `https://erp.example.com`).
    *   **API Key & Secret**: Kredensial dari User Administrator/HRD di ERP.
    *   **Auto Start**: Centang jika ingin aplikasi berjalan otomatis saat PC nyala.
4.  Klik **Save**. Aplikasi akan mulai melakukan sinkronisasi.

### Untuk Server (Ubuntu/Linux Service)
1.  Upload source code ke server.
2.  Berikan izin eksekusi pada script instalasi: `chmod +x install_ubuntu.sh`.
3.  Jalankan instalasi: `./install_ubuntu.sh`.
4.  Layanan akan berjalan sebagai service systemd (`attendance-sync`).

---

## 💻 Panduan Developer (Build & Release)

### 1. Persiapan Lingkungan
```bash
# Clone repository
git clone https://github.com/username/repo-name.git
cd repo-name

# Install dependencies
pip install -r requirements.txt
```

### 2. Konfigurasi Auto-Update (PENTING)
Sebelum melakukan build, buka file `monitor_gui.py` dan isi konstanta berikut dengan akun GitHub Developer agar klien bisa menarik update dari repo private:

```python
DEVELOPER_GITHUB_REPO = "username/repo-name"
DEVELOPER_GITHUB_TOKEN = "ghp_YOUR_PERSONAL_ACCESS_TOKEN"
```

### 3. Build ke EXE (Windows)
Jalankan file batch berikut (klik kanan -> Run as Administrator):
`build_exe.bat`

File hasil build akan muncul di folder `dist/AttendanceSync.exe`.

### 4. Cara Merilis Update Baru
Agar semua klien otomatis ter-update:
1.  Ubah versi di `config.json` (misal dari `1.0.0` ke `1.0.1`).
2.  Build ulang aplikasi menjadi `.exe`.
3.  Buka GitHub Repository -> **Releases** -> **Draft a new release**.
4.  Buat tag baru (misal: `v1.0.1`).
5.  Upload file **`AttendanceSync.exe`** terbaru ke bagian Assets.
6.  Publish release.
7.  Semua aplikasi klien akan mendeteksi update ini dan menawarkannya ke pengguna.

---

## 📄 Lisensi
Copyright © https://samkarsa.com. All Rights Reserved.
