import logging
import math
from flask import Flask, render_template
from flask_socketio import SocketIO, emit
from cache import MemoryCache

ROWS = 60
COLS = 100
STATS_KEY = "grid_stats"
grid = [[0 for _ in range(COLS)] for _ in range(ROWS)]
cache = MemoryCache()

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger("collaborative-grid")
app = Flask(__name__)
app.config["SECRET_KEY"] = "collaborative-grid-lab2"
socketio = SocketIO(app, cors_allowed_origins="*", async_mode="threading")


def active_cells():
    return [{"row": r, "col": c} for r in range(ROWS) for c in range(COLS) if grid[r][c]]


def calculate_stats():
    logger.info("ÐŸÐµÑ€ÐµÑ€Ð°Ñ…ÑƒÐ½Ð¾Ðº ÑÑ‚Ð°Ñ‚Ð¸ÑÑ‚Ð¸ÐºÐ¸ Ð¿Ð¾Ð»Ñ")
    total = ROWS * COLS
    active = sum(sum(row) for row in grid)
    inactive = total - active
    entropy = 0.0
    for value in (active, inactive):
        if value:
            probability = value / total
            entropy -= probability * math.log2(probability)
    return {"total": total, "active": active, "inactive": inactive, "fill_percent": round(active / total * 100, 2), "entropy": round(entropy, 4)}


def get_stats():
    return cache.get_or_set(STATS_KEY, calculate_stats)


def refresh_stats():
    return cache.set(STATS_KEY, calculate_stats())


cache.set(STATS_KEY, calculate_stats())


@app.get("/")
def index():
    return render_template("index.html")


@socketio.on("connect")
def handle_connect():
    emit("state_init", {"rows": ROWS, "cols": COLS, "active": active_cells(), "stats": get_stats()})


@socketio.on("toggle_cell")
def handle_toggle_cell(payload):
    row = payload.get("row") if isinstance(payload, dict) else None
    col = payload.get("col") if isinstance(payload, dict) else None
    if not isinstance(row, int) or not isinstance(col, int) or row < 0 or row >= ROWS or col < 0 or col >= COLS:
        emit("server_error", {"message": "ÐÐµÐºÐ¾Ñ€ÐµÐºÑ‚Ð½Ñ– ÐºÐ¾Ð¾Ñ€Ð´Ð¸Ð½Ð°Ñ‚Ð¸ ÐºÐ»Ñ–Ñ‚Ð¸Ð½ÐºÐ¸."})
        return
    grid[row][col] = 0 if grid[row][col] else 1
    stats = refresh_stats()
    emit("cell_updated", {"row": row, "col": col, "state": grid[row][col]}, broadcast=True)
    emit("stats_updated", stats, broadcast=True)


if __name__ == "__main__":
    socketio.run(app, host="127.0.0.1", port=5000, debug=True, allow_unsafe_werkzeug=True)

