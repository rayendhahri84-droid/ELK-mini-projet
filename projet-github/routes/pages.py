"""Sprint 4 — pages HTML rendues avec Jinja2/Bootstrap."""
from flask import Blueprint, render_template

bp = Blueprint("pages", __name__)


@bp.get("/")
def home():
    return render_template("index.html")


@bp.get("/upload")
def upload():
    return render_template("upload.html")


@bp.get("/search")
def search():
    return render_template("search.html")


@bp.get("/history")
def history():
    return render_template("history.html")


@bp.get("/alerts")
def alerts():
    return render_template("alerts.html")


@bp.get("/live")
def live():
    return render_template("live.html")


@bp.get("/kibana")
def kibana():
    return render_template("kibana.html")
