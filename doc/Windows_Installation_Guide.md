# Panduan Instalasi dan Penggunaan `attendancec100` di Windows 10/11

Panduan ini akan membantu Anda menginstal dan mengkonfigurasi aplikasi `attendancec100` di sistem operasi Windows 10 atau yang lebih baru. Aplikasi ini berfungsi untuk menyinkronkan data absensi dari mesin ZKTeco ke sistem Frappe Anda.

## 1. Prasyarat

Sebelum memulai, pastikan Anda telah menginstal komponen berikut:

*   **Python 3.x**: Unduh dan instal versi terbaru Python 3 dari [python.org](https://www.python.org/downloads/windows/). Pastikan Anda mencentang opsi "Add Python to PATH" saat instalasi.
*   **pip**: `pip` (Python package installer) biasanya sudah termasuk dalam instalasi Python.

## 2. Penyiapan Proyek

1.  **Buat Folder Proyek**: Buat sebuah folder di lokasi yang mudah diakses di komputer Windows Anda, misalnya `C:\attendance-sync`.
2.  **Pindahkan File**: Salin semua file dari folder `attendancec100` (yaitu `main.py`, `attendance_downloader.py`, `db_manager.py`, `frappe_sync_client.py`, `requirements.txt`) ke folder `C:\attendance-sync` yang baru Anda buat.

## 3. Instalasi Dependensi Python

1.  **Buka Command Prompt**: Tekan `Windows Key + R`, ketik `cmd`, lalu tekan `Enter`.
2.  **Navigasi ke Folder Proyek**: Gunakan perintah `cd` untuk masuk ke folder proyek Anda:
    ```cmd
    cd C:\attendance-sync
    ```
3.  **Instal Pustaka yang Dibutuhkan**: Jalankan perintah berikut untuk menginstal semua dependensi yang terdaftar di `requirements.txt`:
    ```cmd
    pip install -r requirements.txt
    ```
    *(Jika ada error saat instalasi `pyzk`, pastikan Anda memiliki build tools seperti Visual C++ Build Tools yang terinstal, yang biasanya disertakan dengan Visual Studio Community Edition.)*

## 4. Konfigurasi Environment Variables

Aplikasi ini menggunakan *environment variables* untuk konfigurasi. Anda bisa mengaturnya melalui System Properties di Windows atau melalui Command Prompt/PowerShell untuk sesi sementara.

### Opsi A: Mengatur Environment Variables Secara Permanen (Disarankan)

1.  **Buka System Properties**: Tekan `Windows Key + R`, ketik `sysdm.cpl`, lalu tekan `Enter`.
2.  **Akses Environment Variables**:
    *   Pergi ke tab **Advanced**.
    *   Klik tombol **Environment Variables...**.
3.  **Tambahkan Variabel Baru**: Di bagian "System variables" (atau "User variables" jika Anda ingin hanya untuk user Anda), klik **New...** dan tambahkan variabel berikut satu per satu:

    *   **ZKTECO_IP**: `<IP_MESIN_ZKTeco_Anda>` (Contoh: `192.168.1.201`)
    *   **ZKTECO_PORT**: `4370` (Ganti jika port mesin ZKTeco Anda berbeda)
    *   **FRAPPE_URL**: `https://erp-latihan.siumang.com`
    *   **FRAPPE_API_KEY**: `f0d8f6b5079f19b`
    *   **FRAPPE_API_SECRET**: `2465b9ce448a10f`

    Setelah menambahkan semua, klik **OK** di semua jendela yang terbuka.

    **Penting**: Setelah mengubah *environment variables* secara permanen, Anda perlu **merestart Command Prompt/PowerShell** agar perubahan diterapkan.

### Opsi B: Mengatur Environment Variables untuk Sesi Command Prompt Saat Ini (Sementara)

Jika Anda ingin menguji tanpa mengubah *system variables* secara permanen, Anda bisa mengaturnya langsung di Command Prompt:

```cmd
set ZKTECO_IP=<IP_MESIN_ZKTeco_Anda>
set ZKTECO_PORT=4370
set FRAPPE_URL=https://erp-latihan.siumang.com
set FRAPPE_API_KEY=f0d8f6b5079f19b
set FRAPPE_API_SECRET=2465b9ce448a10f
```
*(Ganti `<IP_MESIN_ZKTeco_Anda>` dengan IP yang benar)*

## 5. Menjalankan Aplikasi

1.  **Buka Command Prompt** (jika belum terbuka atau sudah di-restart setelah pengaturan *environment variables*).
2.  **Navigasi ke Folder Proyek**:
    ```cmd
    cd C:\attendance-sync
    ```
3.  **Jalankan Aplikasi**:
    ```cmd
    python main.py
    ```

Aplikasi akan mulai berjalan, Anda akan melihat output log di Command Prompt yang menunjukkan status koneksi ke mesin ZKTeco dan upaya sinkronisasi ke Frappe.

## 6. Catatan Penting

*   **Konektivitas Mesin ZKTeco**: Pastikan komputer Windows Anda dapat "melihat" dan terhubung ke mesin ZKTeco di jaringan lokal Anda (misalnya, tidak ada firewall yang memblokir, IP address sudah benar). Anda bisa mencoba `ping <IP_MESIN_ZKTeco_Anda>` dari Command Prompt untuk menguji konektivitas dasar.
*   **API Key & Secret Frappe**: Pastikan API Key dan Secret yang Anda gunakan valid dan memiliki izin yang cukup di Frappe untuk membuat entri `Employee Checkin` dan membaca data `Employee`.
*   **Logging**: Aplikasi akan membuat file `attendance_sync.log` di folder proyek (`C:\attendance-sync`) yang berisi catatan aktivitas dan error. Periksa file ini jika Anda mengalami masalah.
*   **Menjalankan di Background**: Untuk menjalankan aplikasi ini secara terus-menerus di *background* (misalnya sebagai service), Anda mungkin perlu menggunakan alat pihak ketiga seperti `NSSM` (Non-Sucking Service Manager) atau mengubah skrip menjadi layanan Windows. Namun, ini di luar cakupan panduan ini.

Dengan panduan ini, Anda seharusnya dapat menginstal dan menjalankan aplikasi `attendancec100` di sistem Windows Anda.
