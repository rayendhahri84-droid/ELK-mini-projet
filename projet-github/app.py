"""Flask webapp for the ELK mini-project."""
import os

from dotenv import load_dotenv
from flask import Flask, jsonify

from routes.api import bp as api_bp
from routes.auth import bp as auth_bp
from routes.docs import bp as docs_bp
from routes.ml import bp as ml_bp
from routes.pages import bp as pages_bp
from routes.search import bp as search_bp
from routes.upload import bp as upload_bp

load_dotenv()

app = Flask(__name__)
# Force le navigateur a revalider app.js / app.css (evite de servir une
# version en cache apres une mise a jour).
app.config["SEND_FILE_MAX_AGE_DEFAULT"] = 0
app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "dev-only-secret")
app.config["MAX_CONTENT_LENGTH"] = int(os.getenv("MAX_UPLOAD_MB", "100")) * 1024 * 1024

app.register_blueprint(api_bp)
app.register_blueprint(auth_bp)
app.register_blueprint(docs_bp)
app.register_blueprint(search_bp)
app.register_blueprint(upload_bp)
app.register_blueprint(ml_bp)  # page /ml + API detection d'anomalies
app.register_blueprint(pages_bp)  # pages HTML (Sprint 4) — la racine sert l'accueil


@app.get("/health")
def health():
    return jsonify({"status": "healthy"}), 200


# Module H — WebSocket temps réel (flask-sock). Optionnel hors conteneur.
try:
    import json as _json
    import time as _time

    from flask_sock import Sock

    sock = Sock(app)

    @sock.route("/ws/logs")
    def ws_logs(ws):
        from services import es_client, redis_client

        last_id = None
        while True:
            try:
                data = es_client.search_logs(size=5)
                newest = next(iter(data.get("results", [])), None)
                if newest and newest.get("_id") != last_id:
                    last_id = newest.get("_id")
                    redis_client.get_client().incr("live:count")
                    ws.send(_json.dumps(newest, default=str))
            except Exception as exc:
                print(f"WebSocket indisponible : {exc}", flush=True)
            _time.sleep(2)

except ImportError:
    sock = None  # le polling HTTP de la page Live reste fonctionnel


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000, debug=False)
