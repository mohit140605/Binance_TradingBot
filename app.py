"""
app.py — Flask web server for the Binance Futures Testnet Trading Bot.

Endpoints
---------
GET  /              Serves the single-page UI
GET  /api/status    Returns connection status (200 OK or 503 with error)
POST /api/order     Places an order; body: { symbol, side, order_type, quantity, price? }

Run:
    python app.py
Then open http://localhost:8080 in your browser.
"""

import logging
import os
import sys

from dotenv import load_dotenv
from flask import Flask, jsonify, render_template, request

from binance_client import (
    FuturesClient,
    OrderAPIError,
    OrderNetworkError,
    OrderValidationError,
)

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------
logging.basicConfig(
    filename="mybot.log",
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
)
log = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# App + client setup
# ---------------------------------------------------------------------------
load_dotenv()

app = Flask(__name__)

api_key    = os.getenv("BINANCE_API_KEY")
api_secret = os.getenv("BINANCE_API_SECRET")

_client: FuturesClient | None = None
_client_error: str | None = None

if not api_key or not api_secret:
    _client_error = "BINANCE_API_KEY and BINANCE_API_SECRET are not set in .env"
    log.error(_client_error)
else:
    try:
        _client = FuturesClient(api_key, api_secret, testnet=True)
    except Exception as exc:
        _client_error = str(exc)
        log.error("Failed to initialise FuturesClient: %s", exc)


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@app.get("/")
def index():
    return render_template("index.html")


@app.get("/api/status")
def status():
    if _client is None:
        return jsonify({"connected": False, "error": _client_error}), 503
    return jsonify({"connected": True})


@app.post("/api/order")
def place_order():
    data = request.get_json(force=True, silent=True) or {}

    symbol     = str(data.get("symbol", "")).strip().upper()
    side       = str(data.get("side", "")).strip().upper()
    order_type = str(data.get("order_type", "")).strip().upper()
    price_raw  = data.get("price")

    # --- Parse quantity ---
    try:
        quantity = float(data.get("quantity", 0))
    except (TypeError, ValueError):
        return jsonify({"success": False, "error": "quantity must be a number."}), 400

    # --- Parse price (optional) ---
    price: float | None = None
    if price_raw not in (None, "", "0", 0):
        try:
            price = float(price_raw)
        except (TypeError, ValueError):
            return jsonify({"success": False, "error": "price must be a number."}), 400

    if _client is None:
        return jsonify({"success": False, "error": _client_error}), 503

    try:
        order = _client.place_order(
            symbol=symbol,
            side=side,
            order_type=order_type,
            quantity=quantity,
            price=price,
        )
    except OrderValidationError as exc:
        return jsonify({"success": False, "error": str(exc), "type": "validation"}), 400
    except OrderAPIError as exc:
        return jsonify({
            "success":    False,
            "error":      str(exc),
            "error_code": exc.error_code,
            "type":       "api",
        }), 400
    except OrderNetworkError as exc:
        return jsonify({"success": False, "error": str(exc), "type": "network"}), 503

    # Surface the most useful fields
    result = {
        "orderId":      order.get("orderId"),
        "symbol":       order.get("symbol"),
        "side":         order.get("side"),
        "type":         order.get("type"),
        "status":       order.get("status"),
        "origQty":      order.get("origQty"),
        "executedQty":  order.get("executedQty"),
        "price":        order.get("price"),
        "avgPrice":     order.get("avgPrice"),
        "timeInForce":  order.get("timeInForce"),
        "updateTime":   order.get("updateTime"),
    }
    return jsonify({"success": True, "order": result})


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    if _client_error and _client is None:
        print(f"[ERROR] {_client_error}")
        sys.exit(1)
    print("\n🚀 Starting Binance Futures Testnet Bot")
    print("📡 Open http://localhost:8080 in your browser\n")
    app.run(host="127.0.0.1", port=8080, debug=False)
