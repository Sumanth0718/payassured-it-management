"""Vercel entry point for the frontend and the existing Flask API."""
from pathlib import Path

from flask import Flask, send_from_directory
from werkzeug.middleware.dispatcher import DispatcherMiddleware

from backend.app import app as api

app = Flask(__name__, static_folder=None)
frontend = Path(__file__).parent / "frontend"


@app.get("/")
def index():
    return send_from_directory(frontend, "index.html")


@app.get("/style.css")
@app.get("/app.js")
def assets():
    from flask import request
    return send_from_directory(frontend, request.path.lstrip("/"))


app.wsgi_app = DispatcherMiddleware(app.wsgi_app, {"/api": api})
