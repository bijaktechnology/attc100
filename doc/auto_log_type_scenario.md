# Skenario Modifikasi `attendancec100`: Otomatisasi Penentuan Log Type

## 1. Situasi Saat Ini
*   Aplikasi `attendancec100` mensinkronkan data finger ke DocType `Employee Checkin` di Frappe/ERPNext.
*   Field `log_type` di `Employee Checkin` seringkali kosong atau hanya diisi berdasarkan status mesin finger (`0` untuk IN, `1` untuk OUT), yang tidak selalu akurat sesuai shift.
*   Penentuan `log_type` yang benar (IN/OUT berdasarkan shift) saat ini mungkin dilakukan oleh scheduler Frappe setelahnya atau secara manual.

## 2. Tujuan Modifikasi
*   Secara otomatis menentukan `log_type` (`IN` atau `OUT`) untuk setiap data finger yang baru disinkronkan ke `Employee Checkin` pada saat sinkronisasi terjadi.
*   Penentuan ini harus menggunakan logika yang lebih cerdas berdasarkan data shift karyawan dan toleransi waktu yang dikonfigurasi.

## 3. Asumsi
*   `attendancec100` adalah aplikasi Python terpisah yang memiliki akses ke database/API Frappe.
*   `Employee Checkin`, `Employee Shift`, dan `Shift Type` adalah DocType standar di Frappe/ERPNext.
*   Koneksi API ke Frappe sudah berfungsi.

## 4. Rencana Aksi dan Logika Detail

Modifikasi akan dilakukan pada file `/Users/user/Projects/attendancec100/frappe_sync_client.py` di dalam kelas `FrappeSyncClient`.

### 4.1. Helper Methods Baru:

**a. `_get_employee_shift_details(self, employee_name, checkin_date)`**
*   **Fungsi:** Mengambil detail shift yang terassign pada karyawan untuk tanggal tertentu dari Frappe.
*   **API Calls:**
    1.  GET `Employee Shift` (filter `employee = employee_name` dan `shift_date = checkin_date`).
    2.  Jika `Employee Shift` ditemukan, ambil `shift_type`.
    3.  GET `Shift Type` (filter `name = shift_type_name`).
    4.  Dari `Shift Type`, ambil `start_time`, `end_time`, `begin_check_in_before_shift_start` (toleransi masuk awal, dalam menit), `allow_check_out_after_shift_end` (toleransi keluar akhir, dalam menit), `allow_late_entry` (toleransi keterlambatan masuk, dalam menit), `allow_early_exit` (toleransi keluar lebih awal, dalam menit).
*   **Output:** Mengembalikan dictionary berisi detail shift dan toleransi, atau `None` jika tidak ditemukan.

**b. `_get_latest_checkin(self, employee_name, checkin_date)`**
*   **Fungsi:** Mengambil catatan `Employee Checkin` terbaru untuk karyawan pada tanggal tertentu.
*   **API Call:** GET `Employee Checkin` (filter `employee = employee_name`, `time LIKE checkin_date%`, `order_by = time desc`, `limit = 1`).
*   **Output:** Mengembalikan record `Employee Checkin` terbaru (dict) atau `None`.

### 4.2. Logika Penentuan `log_type` di `send_checkin_to_frappe`

Ini adalah inti dari modifikasi. Logika ini akan menggantikan atau menjadi prioritas lebih tinggi dari `log_type = "IN" if status == 0 else "OUT"`.

1.  **Dapatkan `checkin_datetime`:** Konversi `timestamp_str` dari data finger ke objek `datetime`.
2.  **Dapatkan `employee_name`:** Seperti yang sudah ada, gunakan `_get_employee_by_device_id`.
3.  **Dapatkan `shift_details`:** Panggil `_get_employee_shift_details(employee_name, checkin_datetime.date())`.
4.  **Dapatkan `latest_checkin`:** Panggil `_get_latest_checkin(employee_name, checkin_datetime.date())`.

5.  **Logika Penentuan:**

    *   **Jika `shift_details` tidak ditemukan:**
        *   `log_type` tidak dapat ditentukan secara cerdas. Fallback ke `log_type = "IN" if status == 0 else "OUT"` dari mesin finger. Log peringatan.
    *   **Jika `shift_details` ditemukan:**
        *   **Hitung Rentang Waktu `IN`:**
            *   `shift_start_dt = checkin_datetime.replace(hour=shift_details['start_time'].hour, minute=shift_details['start_time'].minute, second=shift_details['start_time'].second)`
            *   `earliest_in = shift_start_dt - timedelta(minutes=shift_details['begin_check_in_before_shift_start'])`
            *   `latest_in = shift_start_dt + timedelta(minutes=shift_details['allow_late_entry'])`
        *   **Hitung Rentang Waktu `OUT`:**
            *   `shift_end_dt = checkin_datetime.replace(hour=shift_details['end_time'].hour, minute=shift_details['end_time'].minute, second=shift_details['end_time'].second)`
            *   `earliest_out = shift_end_dt - timedelta(minutes=shift_details['allow_early_exit'])`
            *   `latest_out = shift_end_dt + timedelta(minutes=shift_details['allow_check_out_after_shift_end'])`

        *   **Tentukan `log_type` baru:**
            *   `current_checkin_time = checkin_datetime.time()`
            *   Jika `latest_checkin` adalah `None` (belum ada checkin untuk hari itu) ATAU `latest_checkin['log_type'] == "OUT"` (checkin sebelumnya sudah keluar):
                *   Jika `checkin_datetime` berada dalam rentang `[earliest_in, latest_in]`:
                    *   `log_type = "IN"`
                *   Else if `checkin_datetime` berada dalam rentang `[earliest_out, latest_out]`:
                    *   `log_type = "OUT"` (Ini bisa terjadi jika karyawan lupa IN, atau shift malam)
                *   Else:
                    *   `log_type = "IN"` (Fallback default jika tidak cocok rentang tertentu, asumsikan ini adalah upaya IN)
            *   Jika `latest_checkin['log_type'] == "IN"` (checkin sebelumnya adalah IN):
                *   Jika `checkin_datetime` berada dalam rentang `[earliest_out, latest_out]` atau `checkin_datetime` setelah `latest_in` (sudah lewat waktu IN):
                    *   `log_type = "OUT"`
                *   Else:
                    *   `log_type = "IN"` (Ini mungkin double punch di waktu IN, biarkan sebagai IN atau tentukan `UNKNOWN` untuk ditinjau)

    *   **Penanganan `log_type` saat mengupdate Frappe:**
        *   Gunakan `log_type` yang baru dihitung. Jika `log_type` masih `None` atau tidak bisa ditentukan, gunakan `log_type` dari mesin finger sebagai *fallback*.

### 4.3. Simulasi Perhitungan (Contoh)

**Data Contoh:**
*   **Karyawan:** John Doe (`employee_name`)
*   **Biometric ID:** `12345` (`user_id`)
*   **Tanggal:** `2026-02-25`
*   **Shift Type:** "Reguler Pagi"
    *   `start_time`: `08:00:00`
    *   `end_time`: `17:00:00`
    *   `begin_check_in_before_shift_start`: `30` menit
    *   `allow_late_entry`: `60` menit (toleransi masuk telat)
    *   `allow_early_exit`: `60` menit (toleransi keluar lebih awal)
    *   `allow_check_out_after_shift_end`: `60` menit

**Perhitungan Rentang Waktu:**
*   `shift_start_dt`: `2026-02-25 08:00:00`
*   `shift_end_dt`: `2026-02-25 17:00:00`

*   **Rentang IN:**
    *   `earliest_in = shift_start_dt - 30 menit = 2026-02-25 07:30:00`
    *   `latest_in = shift_start_dt + 60 menit = 2026-02-25 09:00:00`
    *   Rentang IN efektif: `[07:30:00 - 09:00:00]`

*   **Rentang OUT:**
    *   `earliest_out = shift_end_dt - 60 menit = 2026-02-25 16:00:00`
    *   `latest_out = shift_end_dt + 60 menit = 2026-02-25 18:00:00`
    *   Rentang OUT efektif: `[16:00:00 - 18:00:00]`

**Simulasi Checkin Data Finger:**

1.  **Data Finger 1:** `2026-02-25 07:50:00`
    *   `latest_checkin` = `None`.
    *   `07:50:00` berada dalam rentang IN `[07:30:00 - 09:00:00]`.
    *   **Hasil:** `log_type = "IN"`.
    *   (Simpan `Employee Checkin` dengan `log_type = "IN"`)

2.  **Data Finger 2:** `2026-02-25 08:15:00`
    *   `latest_checkin` = `IN` (dari Data Finger 1).
    *   `08:15:00` masih dalam rentang IN `[07:30:00 - 09:00:00]`.
    *   **Hasil:** `log_type = "IN"` (dianggap double punch, tidak mengubah status IN).

3.  **Data Finger 3:** `2026-02-25 16:45:00`
    *   `latest_checkin` = `IN`.
    *   `16:45:00` berada dalam rentang OUT `[16:00:00 - 18:00:00]`.
    *   **Hasil:** `log_type = "OUT"`.
    *   (Simpan `Employee Checkin` dengan `log_type = "OUT"`)

4.  **Data Finger 4 (Karyawan lupa IN):** `2026-02-25 16:30:00`
    *   `latest_checkin` = `None`.
    *   `16:30:00` TIDAK dalam rentang IN. TAPI berada dalam rentang OUT `[16:00:00 - 18:00:00]`.
    *   **Hasil:** `log_type = "OUT"` (Karyawan lupa IN, ini dianggap OUT pertama).

5.  **Data Finger 5 (Diluar rentang):** `2026-02-25 20:00:00`
    *   `latest_checkin` = `OUT` (dari Data Finger 3).
    *   `20:00:00` di luar semua rentang.
    *   **Hasil:** `log_type = "OUT"` (Fallback default jika tidak cocok, atau "UNKNOWN", atau menggunakan status mesin finger). Dalam skenario ini, kita bisa fallback ke mesin finger.