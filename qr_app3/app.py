from flask import Flask, render_template, request, jsonify
from supabase import create_client, Client
from datetime import datetime

app = Flask(__name__)

# ──────────────────────────────────────────
# ⚠️  PON AQUÍ TUS CREDENCIALES
# ──────────────────────────────────────────
SUPABASE_URL = "https://fbjowekacbxgwersnash.supabase.co"
SUPABASE_KEY = "sb_publishable_64DhNKQas50LD6K9rfjKlA_R93XYu2_"  # <-- tu anon key completa

sb: Client = create_client(SUPABASE_URL, SUPABASE_KEY)

# ──────────────────────────────────────────
# RUTA PRINCIPAL
# ──────────────────────────────────────────
@app.route("/")
def index():
    return render_template("index.html")

# ──────────────────────────────────────────
# VALIDAR QR
# ──────────────────────────────────────────
@app.route("/validar", methods=["POST"])
def validar():
    data = request.json
    qr_data = data.get("qr").strip().upper()

    # Buscar el QR en la tabla usuarios
    resultado = (
        sb.table("usuarios")
        .select("nombre, rol")
        .eq("qr", qr_data)
        .execute()
    )

    if resultado.data:
        nombre = resultado.data[0]["nombre"]
        rol    = resultado.data[0]["rol"]
        estado = "OK"
        mensaje = f"Acceso concedido: {nombre} ({rol})"
        existe  = True
    else:
        nombre = None
        rol    = "NINGUNO"
        estado = "ERROR"
        mensaje = "Acceso denegado - QR no registrado"
        existe  = False

    # Guardar el intento en la tabla accesos
    sb.table("accesos").insert({
        "qr":     qr_data,
        "nombre": nombre,
        "estado": estado,
        "fecha":  datetime.now().isoformat()
    }).execute()

    return jsonify({
        "status":  estado,
        "mensaje": mensaje,
        "rol":     rol,
        "existe":  existe
    })

# ──────────────────────────────────────────
# REGISTRAR NUEVO USUARIO
# ──────────────────────────────────────────
@app.route("/registrar", methods=["POST"])
def registrar():
    data   = request.json
    qr     = data.get("qr").strip().upper()
    nombre = data.get("nombre")
    rol    = data.get("rol", "USUARIO")

    try:
        sb.table("usuarios").insert({
            "qr":     qr,
            "nombre": nombre,
            "rol":    rol
        }).execute()
        mensaje = f"Usuario '{nombre}' registrado correctamente"
        estado  = "OK"
    except Exception as e:
        mensaje = "Ese QR ya está registrado"
        estado  = "ERROR"

    return jsonify({
        "status":  estado,
        "mensaje": mensaje
    })

# ──────────────────────────────────────────
# VER HISTORIAL DE ACCESOS
# ──────────────────────────────────────────
@app.route("/historial", methods=["GET"])
def historial():
    resultado = (
        sb.table("accesos")
        .select("*")
        .order("fecha", desc=True)
        .limit(50)
        .execute()
    )
    return jsonify(resultado.data)

# ──────────────────────────────────────────
# VER USUARIOS REGISTRADOS
# ──────────────────────────────────────────
@app.route("/usuarios", methods=["GET"])
def usuarios():
    resultado = (
        sb.table("usuarios")
        .select("*")
        .order("created_at", desc=True)
        .execute()
    )
    return jsonify(resultado.data)

# ──────────────────────────────────────────
# INICIO
# ──────────────────────────────────────────
if __name__ == "__main__":
    print("✅ Conectado a Supabase")
    print("🚀 Servidor iniciado en http://localhost:5000")
    app.run(debug=True)
