# Panduan Menjalankan `attendancec100` di Background Windows

Aplikasi `attendancec100` dirancang untuk berjalan secara terus-menerus. Untuk memastikan aplikasi ini berjalan tanpa gangguan dan tanpa menampilkan jendela konsol di Windows, Anda dapat menggunakan salah satu dari dua metode di bawah ini.

## Pendahuluan

*   **Menjalankan di Background**: Aplikasi berjalan tanpa menampilkan jendela command prompt/PowerShell yang dapat mengganggu pekerjaan Anda.
*   **Sebagai Windows Service (dengan NSSM)**: Ini adalah metode yang paling *robust* dan disarankan untuk operasi jangka panjang. Aplikasi akan berjalan otomatis saat Windows boot, dapat diatur untuk *restart* otomatis jika *crash*, dan dikelola melalui `services.msc`.
*   **Tanpa Jendela Konsol (Melalui Command Prompt/PowerShell)**: Ini adalah metode yang lebih sederhana untuk menjalankan aplikasi di *background* selama sesi Windows Anda. Jika Anda *log off* atau me-restart komputer, aplikasi tidak akan berjalan otomatis.

## 1. Versi: Menggunakan NSSM (Non-Sucking Service Manager)

Metode ini akan menginstal `attendancec100` sebagai *Windows Service*, menjadikannya sangat andal dan mudah dikelola.

### Prasyarat

1.  **Python 3.x dan Dependensi**: Pastikan Python 3.x terinstal dan semua dependensi (dari `requirements.txt`) telah terinstal di lingkungan Python Anda.
2.  **Aplikasi `attendancec100`**: Pastikan folder `attendancec100` (misalnya di `C:\attendance-sync`) sudah berisi semua file aplikasi (`main.py`, `attendance_downloader.py`, dll.).
3.  **NSSM**: Unduh NSSM dari situs resminya: [nssm.cc](https://nssm.cc/).
    *   Ekstrak file ZIP ke lokasi yang mudah diakses, misalnya `C:
ssm`.
    *   Tambahkan path ke `nssm.exe` ke *Environment Variables* PATH sistem Anda, atau salin `nssm.exe` ke `C:\Windows\System32`. Ini akan memungkinkan Anda menjalankan `nssm` dari mana saja di Command Prompt.

### Konfigurasi Environment Variables Permanen

Sebelum menginstal layanan, sangat disarankan untuk mengatur semua *environment variables* yang dibutuhkan aplikasi secara **permanen** di Windows. Ini akan memastikan layanan dapat mengaksesnya.

1.  Tekan `Windows Key + R`, ketik `sysdm.cpl`, lalu tekan `Enter`.
2.  Pergi ke tab **Advanced**.
3.  Klik tombol **Environment Variables...**.
4.  Di bagian "System variables", klik **New...** dan tambahkan variabel berikut satu per satu (gunakan nilai yang benar untuk lingkungan Anda):
    *   `ZKTECO_IP`: `<IP_MESIN_ZKTeco_Anda>` (Contoh: `192.168.1.201`)
    *   `ZKTECO_PORT`: `4370`
    *   `FRAPPE_URL`: `https://erp-latihan.siumang.com`
    *   `FRAPPE_API_KEY`: `f0d8f6b5079f19b`
    *   `FRAPPE_API_SECRET`: `2465b9ce448a10f`
5.  Klik **OK** di semua jendela. **Restart komputer Anda** agar perubahan *environment variables* sistem berlaku untuk layanan.

### Instalasi Layanan Menggunakan NSSM

1.  **Buka Command Prompt sebagai Administrator**.
2.  **Instal Layanan**: Jalankan perintah berikut. Ini akan membuka GUI NSSM.
    ```cmd
    nssm install AttendanceC100Sync
    ```
    (Ganti `AttendanceC100Sync` dengan nama layanan yang Anda inginkan)

3.  **Konfigurasi GUI NSSM**:
    *   **Tab Application**:
        *   **Path**: Isi dengan path lengkap ke `pythonw.exe` atau `python.exe` Anda. Contoh: `C:\Users\YourUser\AppData\Local\Programs\Python\Python310\pythonw.exe`
            *   Gunakan `pythonw.exe` jika Anda tidak ingin ada jendela konsol sama sekali.
            *   Gunakan `python.exe` jika Anda ingin *logging* tetap ditampilkan di jendela konsol tersembunyi (berguna untuk *debugging*).
        *   **Startup directory**: Isi dengan path ke folder aplikasi `attendancec100` Anda. Contoh: `C:\attendance-sync`
        *   **Arguments**: `main.py`
    *   **Tab Details**:
        *   Anda bisa mengisi "Display name" dan "Description" untuk layanan Anda agar lebih mudah diidentifikasi di `services.msc`.
    *   **Tab Log On**: Pilih akun pengguna yang akan menjalankan layanan (misalnya "Local System account" atau akun dengan hak akses yang diperlukan).
    *   **Tab I/O**: (Opsional) Anda bisa mengkonfigurasi file *redirect* untuk *stdout* dan *stderr* di sini jika Anda ingin output console disimpan ke file tertentu.
    *   **Tab Restart**: Konfigurasi bagaimana layanan harus berperilaku jika aplikasi *crash* (misalnya, *restart* otomatis).
    *   **Tab Environment**: (Opsional, jika Anda tidak mengatur *environment variables* secara permanen) Anda bisa menambahkan *environment variables* di sini, satu per baris (`VARIABLE=VALUE`). Namun, **mengatur secara permanen via System Properties lebih disarankan** karena lebih bersih.
    
4.  **Instal Layanan**: Klik tombol **Install Service**.

### Manajemen Layanan

Setelah instalasi berhasil, Anda bisa mengelola layanan melalui Command Prompt (sebagai Administrator) atau melalui *Services Manager* (`services.msc`).

*   **Memulai Layanan**: `net start AttendanceC100Sync`
*   **Menghentikan Layanan**: `net stop AttendanceC100Sync`
*   **Me-restart Layanan**: `net restart AttendanceC100Sync`
*   **Menghapus Layanan**: `nssm remove AttendanceC100Sync` (akan meminta konfirmasi)

## 2. Versi: Menjalankan Tanpa Jendela Konsol (Melalui Command Prompt/PowerShell)

Metode ini lebih cepat untuk disiapkan tetapi kurang tangguh dibandingkan *Windows Service*. Aplikasi akan berhenti jika Anda menutup jendela Command Prompt/PowerShell yang menjalankannya, atau jika Anda *log off*.

### Prasyarat

1.  **Python 3.x dan Dependensi**: Pastikan Python 3.x terinstal dan semua dependensi telah terinstal.
2.  **Aplikasi `attendancec100`**: Pastikan folder aplikasi ada (misalnya `C:\attendance-sync`).

### Konfigurasi Environment Variables Sementara

Buka Command Prompt atau PowerShell, lalu atur *environment variables* untuk sesi tersebut:

#### Untuk Command Prompt (`cmd.exe`):

```cmd
cd C:\attendance-sync
set ZKTECO_IP=<IP_MESIN_ZKTeco_Anda>
set ZKTECO_PORT=4370
set FRAPPE_URL=https://erp-latihan.siumang.com
set FRAPPE_API_KEY=f0d8f6b5079f19b
set FRAPPE_API_SECRET=2465b9ce448a10f
```

#### Untuk PowerShell:

```powershell
Set-Location C:\attendance-sync
$env:ZKTECO_IP="<IP_MESIN_ZKTeco_Anda>"
$env:ZKTECO_PORT="4370"
$env:FRAPPE_URL="https://erp-latihan.siumang.com"
$env:FRAPPE_API_KEY="f0d8f6b5079f19b"
$env:FRAPPE_API_SECRET="2465b9ce448a10f"
```
*(Ganti `<IP_MESIN_ZKTeco_Anda>` dengan IP yang benar)*

### Menjalankan Aplikasi Tanpa Jendela Konsol

#### Opsi A: Menggunakan `pythonw.exe` (Disarankan untuk kesederhanaan)

`pythonw.exe` adalah executable Python yang dirancang untuk menjalankan skrip tanpa membuka jendela konsol.

```cmd
# Dari Command Prompt atau PowerShell (setelah mengatur environment variables sementara)
pythonw main.py
```

#### Opsi B: Menggunakan VBScript (Untuk Python biasa)

Anda bisa membuat file VBScript kecil untuk menjalankan `python.exe` secara tersembunyi.

1.  Buat file baru di folder `C:\attendance-sync` (atau di mana saja) bernama `run_hidden.vbs`.
2.  Isi dengan konten berikut:
    ```vbs
    Set WshShell = CreateObject("WScript.Shell")
    ' Ganti "python.exe" dengan path lengkap jika tidak ada di PATH
    ' Ganti "main.py" dengan nama script python Anda
    WshShell.Run "python.exe main.py", 0, false
    Set WshShell = Nothing
    ```
3.  Jalankan VBScript (setelah mengatur *environment variables* sementara):
    ```cmd
    wscript.exe run_hidden.vbs
    ```
    Aplikasi akan berjalan di *background* tanpa jendela konsol.

**Catatan**: Jika Anda ingin menghentikan aplikasi yang berjalan dengan metode ini, Anda harus mencari proses Python-nya di Task Manager dan menghentikannya secara manual.

Dengan salah satu metode ini, Anda dapat menjalankan aplikasi `attendancec100` secara efektif di *background* pada sistem Windows Anda.
