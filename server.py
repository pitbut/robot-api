"""
GPS Robot API — Render.com  v2
"""
from flask import Flask, jsonify, request
from flask_cors import CORS
from datetime import datetime, timezone

app = Flask(__name__)
CORS(app)

OFFLINE_AFTER_SEC = 10  # считать офлайн если нет данных N секунд

state = {
    "target": {"lat": None, "lon": None, "active": False, "set_at": None},
    "robot":  {"lat": None, "lon": None, "status": "offline",
               "dist": 0, "heading": 0, "fix": False, "updated_at": None},
    "manual": {"cmd": "stop", "updated_at": None}
}

def is_online():
    t = state["robot"]["updated_at"]
    if not t: return False
    last = datetime.fromisoformat(t).replace(tzinfo=timezone.utc)
    now  = datetime.now(timezone.utc)
    return (now - last).total_seconds() < OFFLINE_AFTER_SEC

@app.route("/api/target", methods=["GET"])
def get_target():
    return jsonify(state["target"])

@app.route("/api/target", methods=["POST"])
def set_target():
    data = request.get_json(force=True)
    lat, lon = data.get("lat"), data.get("lon")
    if lat is None or lon is None:
        return jsonify({"error": "нужны lat и lon"}), 400
    state["target"] = {
        "lat": float(lat), "lon": float(lon),
        "active": True, "set_at": datetime.now(timezone.utc).isoformat()
    }
    state["manual"]["cmd"] = "stop"
    return jsonify({"ok": True})

@app.route("/api/target/cancel", methods=["POST"])
def cancel_target():
    state["target"]["active"] = False
    state["robot"]["status"]  = "stopped"
    return jsonify({"ok": True})

@app.route("/api/manual", methods=["POST"])
def set_manual():
    data = request.get_json(force=True)
    cmd = data.get("cmd", "stop")
    if cmd not in ("fwd", "back", "left", "right", "stop"):
        return jsonify({"error": "неверная команда"}), 400
    state["manual"]["cmd"]        = cmd
    state["manual"]["updated_at"] = datetime.now(timezone.utc).isoformat()
    state["target"]["active"] = False
    return jsonify({"ok": True})

@app.route("/api/manual", methods=["GET"])
def get_manual():
    return jsonify(state["manual"])

@app.route("/api/position", methods=["POST"])
def post_position():
    data = request.get_json(force=True)
    state["robot"].update({
        "lat":        data.get("lat"),
        "lon":        data.get("lon"),
        "status":     data.get("status", ""),
        "dist":       data.get("dist", 0),
        "heading":    data.get("heading", 0),
        "fix":        data.get("fix", False),
        "updated_at": datetime.now(timezone.utc).isoformat()
    })
    if data.get("arrived"):
        state["target"]["active"] = False
    return jsonify({"ok": True, "target": state["target"]})

@app.route("/api/position", methods=["GET"])
def get_position():
    return jsonify(state["robot"])

@app.route("/api/status", methods=["GET"])
def get_status():
    online = is_online()
    robot  = dict(state["robot"])
    # Если офлайн — перезаписываем статус
    if not online:
        robot["status"] = "⚫ Офлайн"
        robot["fix"]    = False
    return jsonify({
        "target": state["target"],
        "robot":  robot,
        "manual": state["manual"],
        "online": online
    })

@app.route("/")
def index():
    return "Robot API v2"

if __name__ == "__main__":
    app.run(debug=True)
