'''
from flask import Flask, render_template, request, jsonify
import sqlite3
from datetime import datetime

app = Flask(__name__)

# -------------------------
# CREAR BASE DE DATOS
# -------------------------
def init_db():
    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS usuarios (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            qr TEXT UNIQUE,
            nombre TEXT,
            rol TEXT
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS accesos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            qr TEXT,
            fecha TEXT,
            estado TEXT
        )
    """)

    conn.commit()
    conn.close()

# -------------------------
# RUTA PRINCIPAL
# -------------------------
@app.route("/")
def index():
    return render_template("index.html")

# -------------------------
# VALIDAR QR
# -------------------------
@app.route("/validar", methods=["POST"])
def validar():
    data = request.json
    qr_data = data.get("qr").strip().upper()

    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()

    cursor.execute("SELECT nombre, rol FROM usuarios WHERE qr=?", (qr_data,))
    result = cursor.fetchone()

    fecha = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    if result:
        nombre, rol = result
        estado = "OK"
        mensaje = f"{nombre} ({rol})"

    else:
        estado = "ERROR"
        mensaje = "Acceso denegado - QR no registrado"
        rol = "NINGUNO"

    cursor.execute(
        "INSERT INTO accesos (qr, fecha, estado) VALUES (?, ?, ?)",
        (qr_data, fecha, estado)
    )

    conn.commit()
    conn.close()

    return jsonify({
        "status": estado,
        "mensaje": mensaje,
        "rol": rol
    })

# -------------------------
# REGISTRAR NUEVO USUARIO
# -------------------------
@app.route("/registrar", methods=["POST"])
def registrar():
    data = request.json
    qr = data.get("qr").strip().upper()
    nombre = data.get("nombre")
    rol = data.get("rol")

    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()

    try:
        cursor.execute(
            "INSERT INTO usuarios (qr, nombre, rol) VALUES (?, ?, ?)",
            (qr, nombre, rol)
        )
        conn.commit()
        mensaje = "Usuario registrado correctamente"
        estado = "OK"
    except:
        mensaje = "Ese QR ya está registrado"
        estado = "ERROR"

    conn.close()

    return jsonify({
        "status": estado,
        "mensaje": mensaje
    })

# -------------------------
# INICIO
# -------------------------
if __name__ == "__main__":
    init_db()

    # Usuario de prueba
    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()

    try:
        cursor.execute(
            "INSERT INTO usuarios (qr, nombre, rol) VALUES (?, ?, ?)",
            ("ACCESO_PERMITIDO_123", "ALVARO", "JEFE")
        )
        conn.commit()
    except:
        pass

    conn.close()

    app.run(debug=True)
    '''

from flask import Flask, render_template, request, jsonify
import sqlite3
from datetime import datetime

app = Flask(__name__)

# -------------------------
# CREAR BASE DE DATOS
# -------------------------
def init_db():
    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS usuarios (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            qr TEXT UNIQUE,
            nombre TEXT
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS accesos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            qr TEXT,
            fecha TEXT,
            estado TEXT
        )
    """)

    conn.commit()
    conn.close()

# -------------------------
# RUTA PRINCIPAL
# -------------------------
@app.route("/")
def index():
    return render_template("index.html")

# -------------------------
# VALIDAR QR
# -------------------------
@app.route("/validar", methods=["POST"])
def validar():
    data = request.json
    qr_data = data.get("qr").strip().upper()

    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()

    cursor.execute("SELECT nombre FROM usuarios WHERE qr=?", (qr_data,))
    result = cursor.fetchone()

    fecha = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    if result:
        estado = "OK"
        mensaje = f"Acceso concedido: {result[0]}"
        existe = True
    else:
        estado = "ERROR"
        mensaje = "Acceso denegado - QR no registrado"
        existe = False

    cursor.execute(
        "INSERT INTO accesos (qr, fecha, estado) VALUES (?, ?, ?)",
        (qr_data, fecha, estado)
    )

    conn.commit()
    conn.close()

    return jsonify({
        "status": estado,
        "mensaje": mensaje,
        "existe": existe
    })

# -------------------------
# REGISTRAR NUEVO USUARIO
# -------------------------
@app.route("/registrar", methods=["POST"])
def registrar():
    data = request.json
    qr = data.get("qr").strip().upper()
    nombre = data.get("nombre")

    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()

    try:
        cursor.execute(
            "INSERT INTO usuarios (qr, nombre) VALUES (?, ?)",
            (qr, nombre)
        )
        conn.commit()
        mensaje = "Usuario registrado correctamente"
        estado = "OK"
    except:
        mensaje = "Ese QR ya está registrado"
        estado = "ERROR"

    conn.close()

    return jsonify({
        "status": estado,
        "mensaje": mensaje
    })

# -------------------------
# INICIO
# -------------------------
if __name__ == "__main__":
    init_db()

    # Usuario de prueba
    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()

    try:
        cursor.execute(
            "INSERT INTO usuarios (qr, nombre) VALUES (?, ?)",
            ("ACCESO_PERMITIDO_123", "Alvaro")
        )
        conn.commit()
    except:
        pass

    conn.close()

    app.run(debug=True)
    