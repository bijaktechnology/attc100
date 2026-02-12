Set WshShell = CreateObject("WScript.Shell")
' Menjalankan main_tray.py menggunakan pythonw agar tidak muncul jendela hitam (console)
' Namun tetap ada icon di pojok kanan bawah (System Tray)
WshShell.Run "pythonw.exe main_tray.py", 0, false
Set WshShell = Nothing
