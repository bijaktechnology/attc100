import base64
import struct

# Data PNG 64x64 solid
BLUE_PNG_B64 = "iVBORw0KGgoAAAANSUhEUgAAAEAAAABACAYAAACqaXHeAAAABmJLR0QA/wD/AP+gvaeTAAAACXBIWXMAAAsTAAALEwEAmpwYAAAAB3RJTUUH6AMHEBMAKy93XQAAADNJREFUeNrtzQENAAAIw6Bv/6KdYQ9IQFXSmsmSJUuWLFmyZMmSJUuWLFmyZMmSJUuWvFmChgEBBm9m9AAAAABJRU5ErkJggg=="
YELLOW_PNG_B64 = "iVBORw0KGgoAAAANSUhEUgAAAEAAAABACAYAAACqaXHeAAAABmJLR0QA/wD/AP+gvaeTAAAACXBIWXMAAAsTAAALEwEAmpwYAAAAB3RJTUUH6AMHEBYALv7q6QAAADNJREFUeNrtzQENAAAIw6Bf/6KdYQ9IQFXSmsmSJUuWLFmyZMmSJUuWLFmyZMmSJUuWvFnCigEBR7G9XAAAAABJRU5ErkJggg=="

def create_real_ico(png_b64, filename):
    png_data = base64.b64decode(png_b64)
    size = len(png_data)
    
    # ICO Header (6 bytes)
    # Reserved (2), Type (2), Count (2)
    header = struct.pack('<HHH', 0, 1, 1)
    
    # ICONDIRENTRY (16 bytes)
    # Width (1), Height (1), ColorCount (1), Reserved (1), Planes (2), BPP (2), BytesInRes (4), ImageOffset (4)
    # Offset is 22 because header(6) + entry(16) = 22
    entry = struct.pack('<BBBBHHII', 64, 64, 0, 0, 1, 32, size, 22)
    
    with open(filename, 'wb') as f:
        f.write(header)
        f.write(entry)
        f.write(png_data)

def create_icons():
    try:
        # Create PNGs for Tray Icon
        with open("icon_blue.png", "wb") as f:
            f.write(base64.b64decode(BLUE_PNG_B64))
        with open("icon_yellow.png", "wb") as f:
            f.write(base64.b64decode(YELLOW_PNG_B64))
        
        # Create VALID ICO for Windows EXE
        create_real_ico(BLUE_PNG_B64, "icon_blue.ico")
            
        print("SUCCESS: Valid Windows Icons generated (Blue & Yellow).")
    except Exception as e:
        print(f"ERROR: {e}")

if __name__ == "__main__":
    create_icons()
