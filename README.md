# Binance Futures Testnet Trading Bot

A production-quality Python CLI trading bot for placing **MARKET**, **LIMIT**, and **STOP_LIMIT** orders on the [Binance Futures Testnet (USDT-M)](https://testnet.binancefuture.com).

---

## Table of Contents

1. [Features](#features)
2. [Project Architecture](#project-architecture)
3. [Prerequisites](#prerequisites)
4. [Installation](#installation)
5. [Environment Setup](#environment-setup)
6. [Usage — Example Commands](#usage--example-commands)
7. [CLI Reference](#cli-reference)
8. [Logging](#logging)
9. [Error Handling](#error-handling)
10. [Assumptions](#assumptions)
11. [Running the Tests](#running-the-tests)

---

## Features

| Feature | Detail |
|---|---|
| MARKET orders | Instant execution at the best available price |
| LIMIT orders | Execute only at the specified price or better |
| STOP_LIMIT orders *(bonus)* | Trigger a limit order when the stop price is hit |
| BUY & SELL | Full directional support |
| Input validation | Symbol, side, type, quantity, price, stop price |
| Structured logging | Rotating file + console handlers with timestamps |
| Exception handling | API errors, network failures, invalid inputs |
| CLI interface | `argparse`-based with inline `--help` |
| `.env` support | Credentials via `python-dotenv` |

---

## Project Architecture

```
trading_bot/
│
├── bot/                        # Core package
│   ├── __init__.py             # Package metadata
│   ├── client.py               # Binance client factory (loads .env, creates Client)
│   ├── orders.py               # Order placement — MARKET / LIMIT / STOP_LIMIT
│   ├── validators.py           # Input validation for all CLI arguments
│   ├── logging_config.py       # Centralized rotating-file + console logger
│   └── cli.py                  # argparse setup + stdout output helpers
│
├── logs/                       # Auto-created at runtime
│   ├── trading_bot.log         # Live rotating log (created on first run)
│   ├── sample_market_order.log # Realistic sample log for a MARKET order
│   └── sample_limit_order.log  # Realistic sample log for a LIMIT order
│
├── .env.example                # Template for environment variables
├── .env                        # Your actual credentials (NOT committed)
├── README.md                   # This file
├── requirements.txt            # Python dependencies
└── main.py                     # Entry point — orchestrates everything
```

### Module Responsibilities

| Module | Responsibility |
|---|---|
| `main.py` | Parses CLI args, creates client, dispatches order, prints result, exits with code |
| `bot/client.py` | Loads `.env`, validates credentials are present, returns authenticated `Client` |
| `bot/orders.py` | One function per order type + a unified `place_order` dispatcher |
| `bot/validators.py` | Pure validation functions returning typed/normalised values or raising `ValueError` |
| `bot/logging_config.py` | Single `setup_logging()` call wires up file + console handlers |
| `bot/cli.py` | `argparse` parser definition + `print_request_summary` / `print_order_result` |

### Data Flow

```
sys.argv
  └─► bot/cli.py (parse_args)
        └─► main.py (print summary)
              └─► bot/client.py (create_client)
                    └─► bot/orders.py (place_order dispatcher)
                          └─► bot/validators.py (validate_all_inputs)
                          └─► python-binance (futures_create_order)
                    └─► main.py (print_order_result / print_error)
```

---

## Prerequisites

- Python **3.9** or later
- A free [Binance Futures Testnet](https://testnet.binancefuture.com) account
- Testnet API Key + Secret (generated in the testnet dashboard)

---

## Installation

```bash
# 1. Clone or download the project
git clone https://github.com/yourname/trading_bot.git
cd trading_bot

# 2. (Recommended) Create a virtual environment
python -m venv .venv
source .venv/bin/activate          # Linux / macOS
# .venv\Scripts\activate           # Windows PowerShell

# 3. Install dependencies
pip install -r requirements.txt
```

---

## Environment Setup

```bash
# 1. Copy the example environment file
cp .env.example .env

# 2. Open .env and fill in your testnet credentials
#    BINANCE_API_KEY=<your_testnet_api_key>
#    BINANCE_API_SECRET=<your_testnet_api_secret>
```

> **Tip:** Get free testnet credentials at  
> **https://testnet.binancefuture.com** → *API Management* → *Create API*

---

## Usage — Example Commands

### MARKET order — BUY 0.01 BTC

```bash
python main.py \
  --symbol BTCUSDT \
  --side BUY \
  --order_type MARKET \
  --quantity 0.01
```

Expected console output:

```
============================================================
         ORDER REQUEST SUMMARY
============================================================
  Symbol     : BTCUSDT
  Side       : BUY
  Order Type : MARKET
  Quantity   : 0.01
============================================================

============================================================
         ORDER RESPONSE
============================================================
  Order ID     : 3256789012
  Status       : FILLED
  Symbol       : BTCUSDT
  Side         : BUY
  Order Type   : MARKET
  Orig Qty     : 0.01
  Executed Qty : 0.01
  Avg Price    : 67854.30
============================================================

  ✅  Order placed successfully!
```

---

### LIMIT order — SELL 0.5 ETH at 3500 USDT

```bash
python main.py \
  --symbol ETHUSDT \
  --side SELL \
  --order_type LIMIT \
  --quantity 0.5 \
  --price 3500
```

---

### STOP_LIMIT order — BUY 0.01 BTC (stop at 68 000, limit at 68 500)

```bash
python main.py \
  --symbol BTCUSDT \
  --side BUY \
  --order_type STOP_LIMIT \
  --quantity 0.01 \
  --price 68500 \
  --stop_price 68000
```

---

### Get help

```bash
python main.py --help
```

---

## CLI Reference

| Argument | Required | Description |
|---|---|---|
| `--symbol` | ✅ | Trading pair (e.g. `BTCUSDT`, `ETHUSDT`) |
| `--side` | ✅ | `BUY` or `SELL` (case-insensitive) |
| `--order_type` | ✅ | `MARKET`, `LIMIT`, or `STOP_LIMIT` |
| `--quantity` | ✅ | Positive decimal (e.g. `0.01`) |
| `--price` | ⚠️ | Required for `LIMIT` / `STOP_LIMIT`; ignored for `MARKET` |
| `--stop_price` | ⚠️ | Required for `STOP_LIMIT` only |

---

## Logging

All activity is written to **`logs/trading_bot.log`** (auto-created on first run) with a rotating strategy (5 MB per file, 5 backups).

Each log line format:

```
YYYY-MM-DDTHH:MM:SS | LEVEL    | logger.name | message
```

| Level | When |
|---|---|
| `INFO` | Order dispatch, validation results, API summary, startup/shutdown |
| `DEBUG` | Full API request params, full API response dict, credential loading |
| `WARNING` | Non-fatal issues (e.g. price provided for MARKET order) |
| `ERROR` | All exceptions — validation, API, network, unexpected |

Sample log files are provided in the `logs/` directory:

- `logs/sample_market_order.log` — successful MARKET BUY on BTCUSDT
- `logs/sample_limit_order.log` — successful LIMIT SELL on ETHUSDT (status `NEW`)

---

## Error Handling

| Error category | How it is handled |
|---|---|
| Missing `.env` / credentials | `EnvironmentError` — clear message with setup instructions |
| Invalid CLI inputs | `ValueError` from validators — specific message per field |
| Binance API rejection | `BinanceAPIException` — HTTP status, error code, message |
| Order-specific rejection | `BinanceOrderException` — code + message |
| Network failure | `ConnectionError` — advises checking connectivity |
| Unexpected exceptions | Caught by bare `Exception` — full traceback in log file |

All failures print a formatted `❌ ORDER FAILED` block to stdout and exit with code `1`.  
Successful orders exit with code `0`.

---

## Assumptions

1. **Testnet only.** The bot targets `https://testnet.binancefuture.com`. Do **not** use real API keys.
2. **USDT-M Futures.** Symbols must be USDT-margined futures pairs (e.g. `BTCUSDT`, `ETHUSDT`).
3. **Leverage & margin.** The bot does not set leverage or margin mode. Use the testnet web UI or API to configure these before placing orders.
4. **`timeInForce=GTC`** is applied to all LIMIT and STOP_LIMIT orders.
5. **Precision.** The bot forwards the quantity and price you supply verbatim. If Binance rejects the order due to precision constraints (e.g. too many decimal places for the symbol), reduce the precision and retry.
6. **Python 3.9+** is required for the `dict` and `list` generic type hints used internally.
7. **One order per invocation.** The bot is a CLI tool, not a daemon. Run it once per order.
8. **Log rotation.** Each log file grows up to 5 MB before being rotated; up to 5 backup files are kept.
