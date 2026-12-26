
import os
from flask import Flask, jsonify, render_template
from app.dashboard import get_security_dashboard_data

app = Flask(__name__)


@app.route("/")
def home():
    return jsonify({
        "application": "SecureFlow",
        "status": "running",
        "security": "under testing"
    })


@app.route("/health")
def health():
    return jsonify({"status": "healthy"}), 200


@app.route("/dashboard")
def dashboard():
    data = get_security_dashboard_data()
    return render_template("dashboard.html", **data)


if __name__ == "__main__":
    host = os.getenv("HOST", "127.0.0.1")
    app.run(host=host, port=5000)
