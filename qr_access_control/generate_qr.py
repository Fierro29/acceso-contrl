"""
Genera QR codes de prueba para el sistema de control de accesos.
Instala: pip install qrcode pillow --break-system-packages
"""

import qrcode
import os

QR_CODES = [
    ("QR-ADMIN-001", "Carlos García - Administrador"),
    ("QR-EMP-002", "María López - Empleada"),
    ("QR-EMP-003", "Juan Martínez - Empleado"),
    ("QR-SEC-004", "Ana Rodríguez - Seguridad"),
    ("QR-VISITANTE-999", "QR de visitante NO registrado"),
]

os.makedirs("qr_codes", exist_ok=True)

for code, label in QR_CODES:
    qr = qrcode.QRCode(version=1, error_correction=qrcode.constants.ERROR_CORRECT_L, box_size=10, border=4)
    qr.add_data(code)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    filename = f"qr_codes/{code}.png"
    img.save(filename)
    print(f"✅ Generado: {filename} → {label}")

print("\n🎉 QR codes guardados en la carpeta 'qr_codes/'")
print("📋 Muéstralos en pantalla y escanéalos con el sistema")
