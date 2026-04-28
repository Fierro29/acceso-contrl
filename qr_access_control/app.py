from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import sqlite3
import os
from datetime import datetime

app = Flask(__name__, static_folder='static')
CORS(app)

DB_PATH = 'access_control.db'

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    cursor = conn.cursor()
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            qr_code TEXT UNIQUE NOT NULL,
            name TEXT NOT NULL,
            role TEXT DEFAULT 'Empleado',
            registered_at TEXT NOT NULL,
            access_count INTEGER DEFAULT 0
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS access_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            qr_code TEXT NOT NULL,
            user_name TEXT,
            timestamp TEXT NOT NULL,
            status TEXT NOT NULL,
            notes TEXT
        )
    ''')
    
    # Demo data
    demo_users = [
        ('QR-ADMIN-001', 'Carlos García', 'Administrador'),
        ('QR-EMP-002', 'María López', 'Empleado'),
        ('QR-EMP-003', 'Juan Martínez', 'Empleado'),
        ('QR-SEC-004', 'Ana Rodríguez', 'Seguridad'),
    ]
    
    for qr, name, role in demo_users:
        try:
            cursor.execute(
                'INSERT INTO users (qr_code, name, role, registered_at) VALUES (?, ?, ?, ?)',
                (qr, name, role, datetime.now().isoformat())
            )
        except sqlite3.IntegrityError:
            pass
    
    conn.commit()
    conn.close()
    print("✅ Base de datos inicializada")

@app.route('/')
def index():
    return send_from_directory('static', 'index.html')

@app.route('/api/check', methods=['POST'])
def check_qr():
    data = request.get_json()
    qr_code = data.get('qr_code', '').strip()
    
    if not qr_code:
        return jsonify({'status': 'error', 'message': 'QR vacío'}), 400
    
    conn = get_db()
    cursor = conn.cursor()
    
    user = cursor.execute(
        'SELECT * FROM users WHERE qr_code = ?', (qr_code,)
    ).fetchone()
    
    timestamp = datetime.now().isoformat()
    
    if user:
        # Update access count
        cursor.execute(
            'UPDATE users SET access_count = access_count + 1 WHERE qr_code = ?',
            (qr_code,)
        )
        # Log
        cursor.execute(
            'INSERT INTO access_log (qr_code, user_name, timestamp, status) VALUES (?, ?, ?, ?)',
            (qr_code, user['name'], timestamp, 'GRANTED')
        )
        conn.commit()
        conn.close()
        
        return jsonify({
            'status': 'granted',
            'name': user['name'],
            'role': user['role'],
            'access_count': user['access_count'] + 1,
            'registered_at': user['registered_at'],
            'timestamp': timestamp
        })
    else:
        cursor.execute(
            'INSERT INTO access_log (qr_code, user_name, timestamp, status) VALUES (?, ?, ?, ?)',
            (qr_code, 'DESCONOCIDO', timestamp, 'DENIED')
        )
        conn.commit()
        conn.close()
        
        return jsonify({
            'status': 'denied',
            'qr_code': qr_code,
            'timestamp': timestamp
        })

@app.route('/api/register', methods=['POST'])
def register_user():
    data = request.get_json()
    qr_code = data.get('qr_code', '').strip()
    name = data.get('name', '').strip()
    role = data.get('role', 'Empleado').strip()
    
    if not qr_code or not name:
        return jsonify({'status': 'error', 'message': 'QR y nombre son requeridos'}), 400
    
    conn = get_db()
    cursor = conn.cursor()
    timestamp = datetime.now().isoformat()
    
    try:
        cursor.execute(
            'INSERT INTO users (qr_code, name, role, registered_at) VALUES (?, ?, ?, ?)',
            (qr_code, name, role, timestamp)
        )
        cursor.execute(
            'INSERT INTO access_log (qr_code, user_name, timestamp, status, notes) VALUES (?, ?, ?, ?, ?)',
            (qr_code, name, timestamp, 'REGISTERED', 'Nuevo usuario registrado')
        )
        conn.commit()
        conn.close()
        return jsonify({'status': 'success', 'message': f'Usuario {name} registrado correctamente'})
    except sqlite3.IntegrityError:
        conn.close()
        return jsonify({'status': 'error', 'message': 'Este QR ya está registrado'}), 409

@app.route('/api/history')
def get_history():
    conn = get_db()
    cursor = conn.cursor()
    logs = cursor.execute(
        'SELECT * FROM access_log ORDER BY timestamp DESC LIMIT 50'
    ).fetchall()
    conn.close()
    return jsonify([dict(row) for row in logs])

@app.route('/api/users')
def get_users():
    conn = get_db()
    cursor = conn.cursor()
    users = cursor.execute('SELECT * FROM users ORDER BY name').fetchall()
    conn.close()
    return jsonify([dict(u) for u in users])

@app.route('/api/stats')
def get_stats():
    conn = get_db()
    cursor = conn.cursor()
    
    total_users = cursor.execute('SELECT COUNT(*) FROM users').fetchone()[0]
    total_accesses = cursor.execute("SELECT COUNT(*) FROM access_log WHERE status='GRANTED'").fetchone()[0]
    total_denied = cursor.execute("SELECT COUNT(*) FROM access_log WHERE status='DENIED'").fetchone()[0]
    today = datetime.now().strftime('%Y-%m-%d')
    today_accesses = cursor.execute(
        "SELECT COUNT(*) FROM access_log WHERE timestamp LIKE ? AND status='GRANTED'",
        (f'{today}%',)
    ).fetchone()[0]
    
    conn.close()
    return jsonify({
        'total_users': total_users,
        'total_accesses': total_accesses,
        'total_denied': total_denied,
        'today_accesses': today_accesses
    })

if __name__ == '__main__':
    init_db()
    print("🚀 Servidor iniciado en http://localhost:5000")
    app.run(debug=True, host='0.0.0.0', port=5000)
