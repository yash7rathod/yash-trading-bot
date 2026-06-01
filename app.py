"""
Flask Web Dashboard for Binance Futures Testnet Trading Bot.
Provides a browser-based UI to place MARKET, LIMIT, and STOP_LIMIT orders.
"""

from __future__ import annotations

import json
import os
import sys
from datetime import datetime

from flask import Flask, jsonify, render_template, request
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

from bot.client import create_client
from bot.orders import place_order
from bot.logging_config import get_logger, setup_logging

setup_logging()
logger = get_logger(__name__)

app = Flask(__name__)

# In-memory order history (resets on restart)
order_history: list[dict] = []


@app.route("/")
def index():
    """Serve the main dashboard page."""
    return render_template("index.html")


@app.route("/api/place-order", methods=["POST"])
def api_place_order():
    """
    Place a trading order via the API.
    
    Expected JSON body:
        {
            "symbol": "BTCUSDT",
            "side": "BUY",
            "order_type": "MARKET",
            "quantity": "0.01",
            "price": null,
            "stop_price": null
        }
    """
    try:
        data = request.get_json()
        if not data:
            return jsonify({"success": False, "error": "No JSON data provided"}), 400

        symbol = data.get("symbol", "").strip().upper()
        side = data.get("side", "").strip().upper()
        order_type = data.get("order_type", "").strip().upper()
        quantity = str(data.get("quantity", "")).strip()
        price = str(data.get("price", "")).strip() if data.get("price") else None
        stop_price = str(data.get("stop_price", "")).strip() if data.get("stop_price") else None

        logger.info(
            "Web API order request | symbol=%s | side=%s | type=%s | qty=%s",
            symbol, side, order_type, quantity,
        )

        client = create_client()
        result = place_order(
            client=client,
            symbol=symbol,
            side=side,
            order_type=order_type,
            quantity=quantity,
            price=price,
            stop_price=stop_price,
        )

        # Add to history
        history_entry = {
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "symbol": symbol,
            "side": side,
            "order_type": order_type,
            "quantity": quantity,
            "price": price or "Market",
            "stop_price": stop_price or "-",
            "order_id": result.get("orderId", "N/A"),
            "status": result.get("status", "N/A"),
            "avg_price": result.get("avgPrice", "N/A"),
            "success": True,
        }
        order_history.insert(0, history_entry)

        logger.info("Order placed successfully | orderId=%s", result.get("orderId"))
        return jsonify({"success": True, "result": result, "history_entry": history_entry})

    except EnvironmentError as exc:
        logger.error("Environment error: %s", str(exc))
        return jsonify({"success": False, "error": f"API credentials missing: {exc}"}), 400

    except ValueError as exc:
        logger.error("Validation error: %s", str(exc))
        return jsonify({"success": False, "error": f"Validation error: {exc}"}), 400

    except Exception as exc:
        logger.exception("Unexpected error: %s", str(exc))
        error_msg = str(exc)
        # Extract clean Binance error message
        if "APIError" in error_msg:
            try:
                parts = error_msg.split("): ", 1)
                if len(parts) > 1:
                    error_msg = parts[1]
            except Exception:
                pass
        
        # Add failed order to history
        order_history.insert(0, {
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "symbol": data.get("symbol", "?").upper(),
            "side": data.get("side", "?").upper(),
            "order_type": data.get("order_type", "?").upper(),
            "quantity": data.get("quantity", "?"),
            "price": data.get("price") or "Market",
            "stop_price": data.get("stop_price") or "-",
            "order_id": "N/A",
            "status": "FAILED",
            "avg_price": "N/A",
            "success": False,
            "error": error_msg,
        })
        
        return jsonify({"success": False, "error": error_msg}), 500


@app.route("/api/history", methods=["GET"])
def api_history():
    """Return the in-memory order history."""
    return jsonify(order_history[:50])  # Latest 50 orders


@app.route("/api/health", methods=["GET"])
def health():
    """Health check endpoint for deployment platforms."""
    return jsonify({
        "status": "ok",
        "timestamp": datetime.now().isoformat(),
        "bot": "Binance Futures Testnet Trading Bot",
    })


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    debug = os.environ.get("FLASK_DEBUG", "false").lower() == "true"
    app.run(host="0.0.0.0", port=port, debug=debug)
