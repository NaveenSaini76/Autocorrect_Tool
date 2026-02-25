"""
app.py - Flask Backend for AI Autocorrect Tool
================================================
Run with:  python app.py
The app will be available at http://127.0.0.1:5000
"""

from flask import Flask, render_template, request, jsonify
import sqlite3
import os
from datetime import datetime

from utils.corrector import TextCorrector

# ------------------------------------------------------------------ #
#  App & Corrector Initialization                                     #
# ------------------------------------------------------------------ #

app = Flask(__name__)

# Initialize the AI corrector engine once (expensive on first load)
print("⏳ Loading AI correction models – please wait …")
corrector = TextCorrector()
print("✅ Models loaded. Server is ready!")

# ------------------------------------------------------------------ #
#  SQLite Database Setup                                              #
# ------------------------------------------------------------------ #

DB_PATH = os.path.join(os.path.dirname(__file__), "database.db")


def init_db():
    """Create the corrections history table if it doesn't exist."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS corrections (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            original_text   TEXT    NOT NULL,
            corrected_text  TEXT    NOT NULL,
            num_corrections INTEGER NOT NULL,
            created_at      TEXT    NOT NULL
        )
    """)
    conn.commit()
    conn.close()


init_db()


def save_correction(original: str, corrected: str, num_corrections: int):
    """Persist a correction record to the database."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO corrections (original_text, corrected_text, num_corrections, created_at) VALUES (?, ?, ?, ?)",
        (original, corrected, num_corrections, datetime.now().isoformat()),
    )
    conn.commit()
    conn.close()


# ------------------------------------------------------------------ #
#  Routes                                                             #
# ------------------------------------------------------------------ #


@app.route("/")
def index():
    """Serve the main UI page."""
    return render_template("index.html")


@app.route("/correct", methods=["POST"])
def correct_text():
    """
    AJAX endpoint – receives JSON { "text": "…" }
    Returns corrected text + metadata.
    """
    data = request.get_json(force=True)
    text = data.get("text", "").strip()

    # Validate input
    if not text:
        return jsonify({"error": "Please enter some text to correct."}), 400

    # Run AI correction
    result = corrector.correct(text)

    # Save to database
    save_correction(
        result["original_text"],
        result["corrected_text"],
        result["num_corrections"],
    )

    return jsonify(result)


@app.route("/history", methods=["GET"])
def get_history():
    """Return the last 20 correction records."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM corrections ORDER BY id DESC LIMIT 20")
    rows = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return jsonify(rows)


# ------------------------------------------------------------------ #
#  Entry Point                                                        #
# ------------------------------------------------------------------ #

if __name__ == "__main__":
    app.run(debug=True, port=5000)
