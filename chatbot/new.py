from datetime import datetime
from flask import Flask, jsonify, redirect, render_template_string, request, url_for


app = Flask(__name__)


LANGUAGES = {
    "es": "Espanol",
    "en": "English",
    #"fr": "Francais",
    "de": "Deutsch",
    #"it": "Italiano",
    #"pt": "Portugues",
    #"nl": "Nederlands",
    #"ca": "Catala",
    #"eu": "Euskara",
    #"gl": "Galego",
    #"ja": "Japanese",
    #"zh": "Chinese",
}

TEXTS = {
    "es": {
        "title": "MVP de gestion de visitantes",
        "subtitle": "Demo basada en QR, registro, NDA, notificaciones y directorio.",
        "language": "Idioma",
        "scan_qr": "Escanear QR",
        "employee_search": "Buscar empleado",
        "guided_flow": "Arbol guiado",
        "register": "Registro",
        "resources": "Mapa y recursos",
        "alerts": "Alertas",
        "qr_hint": "Introduce un codigo QR como QR-ANA o QR-CARLOS.",
        "employee_hint": "Busca por nombre o departamento.",
        "guided_hint": "Selecciona el motivo de la visita.",
        "name": "Nombre",
        "company": "Empresa",
        "host": "Anfitrion",
        "signature": "Firma digital aceptada",
        "nda": "NDA firmado",
        "briefing": "Briefing de acceso completado",
        "submit": "Enviar",
        "notify": "Notificar",
    },
    "en": {
        "title": "Visitor management MVP",
        "subtitle": "Demo powered by QR, registration, NDA, notifications and directory.",
        "language": "Language",
        "scan_qr": "Scan QR",
        "employee_search": "Find employee",
        "guided_flow": "Guided tree",
        "register": "Registration",
        "resources": "Map and resources",
        "alerts": "Alerts",
        "qr_hint": "Type a QR code like QR-ANA or QR-CARLOS.",
        "employee_hint": "Search by name or department.",
        "guided_hint": "Choose the reason for the visit.",
        "name": "Name",
        "company": "Company",
        "host": "Host",
        "signature": "Digital signature accepted",
        "nda": "NDA signed",
        "briefing": "Access briefing completed",
        "submit": "Submit",
        "notify": "Notify",
    },
}

EMPLOYEES = [
    {"id": 1, "name": "Ana Gomez", "department": "Ventas", "slack": "@ana", "teams": "Ana Gomez"},
    {"id": 2, "name": "Carlos Ruiz", "department": "IT", "slack": "@carlos", "teams": "Carlos Ruiz"},
    {"id": 3, "name": "Laura Martin", "department": "Legal", "slack": "@laura", "teams": "Laura Martin"},
    {"id": 4, "name": "Miguel Torres", "department": "Operaciones", "slack": "@miguel", "teams": "Miguel Torres"},
]

QR_ACCESS = {
    "QR-ANA": {"employee_id": 1, "access": "directo", "room": "Sala Norte"},
    "QR-CARLOS": {"employee_id": 2, "access": "directo", "room": "Lab 2"},
    "QR-LAURA": {"employee_id": 3, "access": "limitado", "room": "Sala Legal"},
}

GUIDED_REASONS = {
    "reunion": {"host_department": "Ventas", "notify": True, "access": "normal"},
    "entrevista": {"host_department": "RRHH", "notify": True, "access": "normal"},
    "proveedor": {"host_department": "Operaciones", "notify": True, "access": "limitado"},
    "auditoria": {"host_department": "Legal", "notify": True, "access": "limitado"},
}

MAP_INFO = {
    "reception": "Planta 0, entrada principal",
    "rooms": ["Sala Norte", "Sala Sur", "Lab 2", "Sala Legal"],
    "hours": "Lunes a Viernes, 08:00 - 18:00",
    "directory": EMPLOYEES,
}

VISITS = []
ALERTS = []


def get_lang():
    code = request.args.get("lang", "es").lower()
    return code if code in TEXTS else "en"


def t(lang, key):
    return TEXTS[lang].get(key, key)


def find_employee(employee_id):
    return next((item for item in EMPLOYEES if item["id"] == employee_id), None)


def notify_host(employee, channel, message):
    return {
        "status": "sent",
        "channel": channel,
        "target": employee[channel],
        "message": message,
        "timestamp": datetime.now().isoformat(timespec="seconds"),
    }


HTML = """
<!doctype html>
<html lang="{{ lang }}">
<head>
  <meta charset="utf-8">
  <title>{{ t("title") }}</title>
  <style>
    body { font-family: Arial, sans-serif; background: #f4f7fb; color: #1f2a37; margin: 0; }
    .wrap { max-width: 1100px; margin: 0 auto; padding: 24px; }
    .hero { background: #0f4c81; color: white; border-radius: 16px; padding: 24px; margin-bottom: 20px; }
    .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 16px; }
    .card { background: white; border-radius: 14px; padding: 18px; box-shadow: 0 6px 20px rgba(0,0,0,0.08); }
    h1, h2, h3, p { margin-top: 0; }
    input, select, button, textarea {
      width: 100%; padding: 10px; margin: 6px 0 12px;
      border: 1px solid #c9d3df; border-radius: 8px; box-sizing: border-box;
    }
    button { background: #0f4c81; color: white; border: none; cursor: pointer; font-weight: bold; }
    button:hover { background: #0c3d67; }
    .pill { display: inline-block; background: #e8f1fb; color: #0f4c81; padding: 6px 10px; border-radius: 999px; margin: 4px 6px 0 0; }
    .result { background: #f8fafc; border-left: 4px solid #0f4c81; padding: 12px; margin-top: 12px; }
    .small { font-size: 0.92rem; color: #556273; }
    ul { padding-left: 18px; }
  </style>
</head>
<body>
  <div class="wrap">
    <div class="hero">
      <h1>{{ t("title") }}</h1>
      <p>{{ t("subtitle") }}</p>
      <form method="get" action="/">
        <label>{{ t("language") }}</label>
        <select name="lang" onchange="this.form.submit()">
          {% for code, label in languages.items() %}
            <option value="{{ code }}" {% if code == lang %}selected{% endif %}>{{ code.upper() }} - {{ label }}</option>
          {% endfor %}
        </select>
      </form>
      <div>
        {% for code in languages.keys() %}
          <span class="pill">{{ code.upper() }}</span>
        {% endfor %}
      </div>
    </div>

    <div class="grid">
      <div class="card">
        <h2>{{ t("scan_qr") }}</h2>
        <p class="small">{{ t("qr_hint") }}</p>
        <form method="post" action="/scan-qr?lang={{ lang }}">
          <input name="qr_code" placeholder="QR-ANA" required>
          <button type="submit">{{ t("submit") }}</button>
        </form>
        {% if qr_result %}
          <div class="result">
            <strong>{{ qr_result.message }}</strong>
            <div>{{ qr_result.details }}</div>
          </div>
        {% endif %}
      </div>

      <div class="card">
        <h2>{{ t("guided_flow") }}</h2>
        <p class="small">{{ t("guided_hint") }}</p>
        <form method="post" action="/guided-checkin?lang={{ lang }}">
          <select name="reason" required>
            <option value="reunion">Reunion</option>
            <option value="entrevista">Entrevista</option>
            <option value="proveedor">Proveedor</option>
            <option value="auditoria">Auditoria</option>
          </select>
          <input name="visitor_name" placeholder="{{ t('name') }}" required>
          <button type="submit">{{ t("notify") }}</button>
        </form>
        {% if guided_result %}
          <div class="result">
            <strong>{{ guided_result.message }}</strong>
            <div>{{ guided_result.details }}</div>
          </div>
        {% endif %}
      </div>

      <div class="card">
        <h2>{{ t("employee_search") }}</h2>
        <p class="small">{{ t("employee_hint") }}</p>
        <form method="get" action="/">
          <input type="hidden" name="lang" value="{{ lang }}">
          <input name="search" value="{{ search }}" placeholder="Ana / IT / Legal">
          <button type="submit">{{ t("submit") }}</button>
        </form>
        {% if search_results %}
          <ul>
            {% for employee in search_results %}
              <li>{{ employee.name }} - {{ employee.department }} - Slack {{ employee.slack }} - Teams {{ employee.teams }}</li>
            {% endfor %}
          </ul>
        {% endif %}
      </div>

      <div class="card">
        <h2>{{ t("register") }}</h2>
        <form method="post" action="/register-visit?lang={{ lang }}">
          <input name="name" placeholder="{{ t('name') }}" required>
          <input name="company" placeholder="{{ t('company') }}" required>
          <select name="host_id" required>
            <option value="">{{ t("host") }}</option>
            {% for employee in employees %}
              <option value="{{ employee.id }}">{{ employee.name }} - {{ employee.department }}</option>
            {% endfor %}
          </select>
          <label><input type="checkbox" name="signature" value="yes"> {{ t("signature") }}</label>
          <label><input type="checkbox" name="nda" value="yes"> {{ t("nda") }}</label>
          <label><input type="checkbox" name="briefing" value="yes"> {{ t("briefing") }}</label>
          <button type="submit">{{ t("submit") }}</button>
        </form>
        {% if register_result %}
          <div class="result">
            <strong>{{ register_result.message }}</strong>
            <div>{{ register_result.details }}</div>
          </div>
        {% endif %}
      </div>

      <div class="card">
        <h2>{{ t("resources") }}</h2>
        <p><strong>Recepcion:</strong> {{ map_info.reception }}</p>
        <p><strong>Horario:</strong> {{ map_info.hours }}</p>
        <p><strong>Salas:</strong></p>
        <ul>
          {% for room in map_info.rooms %}
            <li>{{ room }}</li>
          {% endfor %}
        </ul>
      </div>

      <div class="card">
        <h2>{{ t("alerts") }}</h2>
        <form method="post" action="/alert?lang={{ lang }}">
          <input name="visitor_name" placeholder="{{ t('name') }}" required>
          <input name="photo_url" placeholder="https://foto-ejemplo.local/visitante.jpg" required>
          <select name="channel">
            <option value="slack">Slack</option>
            <option value="teams">Teams</option>
          </select>
          <textarea name="message" placeholder="Persona no identificada en recepcion" required></textarea>
          <button type="submit">{{ t("submit") }}</button>
        </form>
        {% if alert_result %}
          <div class="result">
            <strong>{{ alert_result.message }}</strong>
            <div>{{ alert_result.details }}</div>
          </div>
        {% endif %}
      </div>
    </div>
  </div>
</body>
</html>
"""


@app.route("/", methods=["GET"])
def index():
    lang = get_lang()
    search = request.args.get("search", "").strip().lower()
    search_results = []

    if search:
        search_results = [
            employee
            for employee in EMPLOYEES
            if search in employee["name"].lower() or search in employee["department"].lower()
        ]

    return render_template_string(
        HTML,
        lang=lang,
        languages=LANGUAGES,
        employees=EMPLOYEES,
        search=search,
        search_results=search_results,
        qr_result=None,
        guided_result=None,
        register_result=None,
        alert_result=None,
        map_info=MAP_INFO,
        t=lambda key: t(lang, key),
    )


@app.route("/scan-qr", methods=["POST"])
def scan_qr():
    lang = get_lang()
    qr_code = request.form["qr_code"].strip().upper()
    match = QR_ACCESS.get(qr_code)

    if not match:
        result = {"message": "QR no reconocido", "details": "El acceso debe pasar por recepcion."}
    else:
        employee = find_employee(match["employee_id"])
        result = {
            "message": "Acceso concedido",
            "details": f"{employee['name']} asignado a {match['room']} con acceso {match['access']}.",
        }

    return render_template_string(
        HTML,
        lang=lang,
        languages=LANGUAGES,
        employees=EMPLOYEES,
        search="",
        search_results=[],
        qr_result=result,
        guided_result=None,
        register_result=None,
        alert_result=None,
        map_info=MAP_INFO,
        t=lambda key: t(lang, key),
    )


@app.route("/guided-checkin", methods=["POST"])
def guided_checkin():
    lang = get_lang()
    reason = request.form["reason"]
    visitor_name = request.form["visitor_name"].strip()
    flow = GUIDED_REASONS[reason]
    host = next((emp for emp in EMPLOYEES if emp["department"] == flow["host_department"]), None)

    message = f"Visitante {visitor_name} esperando por motivo: {reason}."
    details = "No se encontro anfitrion."
    if host:
        sent = notify_host(host, "slack", message)
        details = f"Se notifico a {host['name']} por Slack ({sent['target']}). Acceso {flow['access']}."

    result = {"message": "Flujo guiado procesado", "details": details}

    return render_template_string(
        HTML,
        lang=lang,
        languages=LANGUAGES,
        employees=EMPLOYEES,
        search="",
        search_results=[],
        qr_result=None,
        guided_result=result,
        register_result=None,
        alert_result=None,
        map_info=MAP_INFO,
        t=lambda key: t(lang, key),
    )


@app.route("/register-visit", methods=["POST"])
def register_visit():
    lang = get_lang()
    host = find_employee(int(request.form["host_id"]))
    visit = {
        "name": request.form["name"].strip(),
        "company": request.form["company"].strip(),
        "host": host["name"] if host else "Sin asignar",
        "signed_at": datetime.now().isoformat(timespec="seconds"),
        "signature": request.form.get("signature") == "yes",
        "nda": request.form.get("nda") == "yes",
        "briefing": request.form.get("briefing") == "yes",
        "access": "limitado" if request.form.get("nda") == "yes" else "temporal",
    }
    VISITS.append(visit)

    notification = notify_host(host, "teams", f"{visit['name']} ha completado su registro.")
    result = {
        "message": "Visitante registrado",
        "details": (
            f"{visit['name']} de {visit['company']} con anfitrion {visit['host']}. "
            f"Firma={visit['signature']}, NDA={visit['nda']}, briefing={visit['briefing']}. "
            f"Aviso enviado por Teams a {notification['target']}."
        ),
    }

    return render_template_string(
        HTML,
        lang=lang,
        languages=LANGUAGES,
        employees=EMPLOYEES,
        search="",
        search_results=[],
        qr_result=None,
        guided_result=None,
        register_result=result,
        alert_result=None,
        map_info=MAP_INFO,
        t=lambda key: t(lang, key),
    )


@app.route("/alert", methods=["POST"])
def alert():
    lang = get_lang()
    alert_event = {
        "visitor_name": request.form["visitor_name"].strip(),
        "photo_url": request.form["photo_url"].strip(),
        "channel": request.form["channel"],
        "message": request.form["message"].strip(),
        "created_at": datetime.now().isoformat(timespec="seconds"),
    }
    ALERTS.append(alert_event)

    result = {
        "message": "Alerta enviada",
        "details": (
            f"{alert_event['visitor_name']} reportado por {alert_event['channel']} "
            f"con foto {alert_event['photo_url']}."
        ),
    }

    return render_template_string(
        HTML,
        lang=lang,
        languages=LANGUAGES,
        employees=EMPLOYEES,
        search="",
        search_results=[],
        qr_result=None,
        guided_result=None,
        register_result=None,
        alert_result=result,
        map_info=MAP_INFO,
        t=lambda key: t(lang, key),
    )


@app.route("/api/visits", methods=["GET"])
def api_visits():
    return jsonify(VISITS)


@app.route("/api/alerts", methods=["GET"])
def api_alerts():
    return jsonify(ALERTS)


@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok", "visits": len(VISITS), "alerts": len(ALERTS)})


if __name__ == "__main__":
    app.run(debug=True, port=5000)
