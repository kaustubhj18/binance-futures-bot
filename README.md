# 🤖 Binance Futures Testnet Trading Bot

A clean, modular Python trading bot for the **Binance USDT-M Futures Testnet**,
built with `python-binance`, `typer`, `questionary`, and `rich`. Supports
**Market**, **Limit**, and **Stop-Limit** orders through both a direct CLI
interface and a fully guided interactive menu.

> ⚠️ **Testnet only.** This bot is hard-wired to `testnet=True` and the
> Binance Futures Testnet endpoint. It will never touch real funds.

---

## Table of Contents

1. [Architecture Overview](#architecture-overview)
2. [Why This Architecture?](#why-this-architecture)
3. [Installation](#installation)
4. [Configuration](#configuration)
5. [Usage](#usage)
   - [Interactive Mode](#interactive-mode)
   - [Market Order](#market-order)
   - [Limit Order](#limit-order)
   - [Stop-Limit Order](#stop-limit-order)
6. [Project Structure](#project-structure)
7. [Logging](#logging)
8. [Testing Checklist](#testing-checklist)

---

## Architecture Overview

```
trading_bot/
├── cli.py               ← Typer entry point + questionary interactive mode
├── bot/
│   ├── client.py        ← Binance API wrapper (order placement methods)
│   ├── validators.py    ← Pure validation functions (no I/O, no API calls)
│   └── logger.py        ← Structured logging factory (file + stdout)
├── requirements.txt
├── .env.example
└── README.md
```

---

## Why This Architecture?

### Decoupling for maintainability

Each layer has a **single, well-defined responsibility**:

| Module | Responsibility |
|---|---|
| `logger.py` | Structured log configuration — **nothing else** |
| `validators.py` | Pure input validation — no I/O, fully unit-testable in isolation |
| `client.py` | API communication — validation-free, logging-aware |
| `cli.py` | User interface — delegates immediately to the other layers |

This means you can **swap any layer independently**. For example:
- Replace `questionary` with a web form in `cli.py` without touching `client.py`.
- Add a new order type in `client.py` without touching `validators.py`.
- Switch logging backends in `logger.py` without touching anything else.

### Scalability

The `BinanceFuturesClient` class in `client.py` is stateless between calls,
making it trivially safe to run in async workers or a multi-threaded scheduler.
Adding new order types is a single new method with no cross-cutting changes.

The `validators.py` module is **pure functions** — zero side effects, zero
imports from the rest of the project. This makes it suitable for reuse in a
REST API layer, a backtest harness, or a risk engine without modification.

---

## Installation

### 1. Clone the repository

```bash
git clone https://github.com/your-username/binance-futures-bot.git
cd binance-futures-bot
```

### 2. Create and activate a virtual environment

```bash
python -m venv .venv

# macOS / Linux
source .venv/bin/activate

# Windows
.venv\Scripts\activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

---

## Configuration

### 1. Copy the example env file

```bash
cp .env.example .env
```

### 2. Get your Testnet API credentials

1. Visit [https://testnet.binancefuture.com](https://testnet.binancefuture.com).
2. Log in with your GitHub account.
3. Navigate to **API Key** and generate a new key pair.

### 3. Populate your `.env`

```dotenv
BINANCE_API_KEY=your_actual_testnet_api_key
BINANCE_API_SECRET=your_actual_testnet_api_secret
```

> Your `.env` file is listed in `.gitignore` — it will never be committed.

---

## Usage

### Interactive Mode

Run the bot with **no arguments** to launch the guided questionary menu:

```bash
python cli.py
```

You will be prompted step by step for:
- Trading symbol
- Order side (BUY / SELL)
- Order type (MARKET / LIMIT / STOP_LIMIT)
- Quantity
- Price (if applicable)
- Stop price (if applicable)

---

### Market Order

Buy `0.01` BTC at the current market price:

```bash
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01
```

Sell `0.05` ETH at market:

```bash
python cli.py --symbol ETHUSDT --side SELL --type MARKET --quantity 0.05
```

---

### Limit Order

Place a BUY limit for `0.01` BTC at `$90,000`:

```bash
python cli.py \
  --symbol BTCUSDT \
  --side BUY \
  --type LIMIT \
  --quantity 0.01 \
  --price 90000.00
```

---

### Stop-Limit Order

Place a protective SELL stop-limit: trigger at `$88,000`, limit fill at `$87,500`:

```bash
python cli.py \
  --symbol BTCUSDT \
  --side SELL \
  --type STOP_LIMIT \
  --quantity 0.01 \
  --stop-price 88000.00 \
  --price 87500.00
```

Place a BUY stop-limit for a breakout trade: trigger at `$105,000`, limit at `$105,500`:

```bash
python cli.py \
  --symbol BTCUSDT \
  --side BUY \
  --type STOP_LIMIT \
  --quantity 0.005 \
  --stop-price 105000 \
  --price 105500
```

---

## Project Structure

```
trading_bot/
│
├── cli.py
│   Typer application with two operating modes:
│   (1) Direct flags — parse, validate, execute in one call.
│   (2) Interactive — questionary prompts → same validation/execution path.
│   Uses rich to render order confirmations as formatted tables.
│
├── bot/
│   ├── __init__.py
│   │
│   ├── client.py
│   │   BinanceFuturesClient class with:
│   │   • place_market_order()
│   │   • place_limit_order()
│   │   • place_stop_limit_order()
│   │   • get_account_balance()
│   │   All methods log request/response and re-raise exceptions after logging.
│   │
│   ├── validators.py
│   │   Pure validation functions:
│   │   • validate_symbol()          — regex-based USDT-M format check
│   │   • validate_positive_float()  — strict > 0 numeric check
│   │   • validate_side()            — BUY | SELL
│   │   • validate_order_type()      — MARKET | LIMIT | STOP_LIMIT
│   │   • validate_limit_price_present()  — pre-flight for LIMIT orders
│   │   • validate_stop_price_present()   — pre-flight for STOP_LIMIT orders
│   │
│   └── logger.py
│       get_logger(name) factory → attaches FileHandler (DEBUG) +
│       StreamHandler (INFO) with ISO-8601 timestamps.
│       log_request / log_response / log_exception helpers.
│
├── bot_activity.log     ← auto-created on first run
├── requirements.txt
├── .env                 ← your credentials (git-ignored)
├── .env.example         ← committed template
└── README.md
```

---

## Logging

All activity is written to `bot_activity.log` in the project root. The format is:

```
2025-01-15T14:32:01 | DEBUG    | bot.client | REQUEST  ► place_market_order | params={'symbol': 'BTCUSDT', ...}
2025-01-15T14:32:01 | DEBUG    | bot.client | RESPONSE ◄ place_market_order | response={'orderId': 123456, ...}
2025-01-15T14:32:05 | ERROR    | bot.client | EXCEPTION ✖ place_limit_order | status_code=-1121 | message=Invalid symbol.
```

- **DEBUG** entries (request/response) are file-only — they won't clutter your terminal.
- **INFO** and above surface to stdout as well.
- Every Binance API exception includes the Binance `status_code` for fast diagnosis.

---

## Testing Checklist

Run these commands against the testnet to verify all paths work:

| Scenario | Expected Result |
|---|---|
| `python cli.py` (no args) | Interactive menu launches |
| Valid MARKET order | Rich confirmation table |
| Valid LIMIT order | Rich confirmation table |
| Valid STOP_LIMIT order | Rich confirmation table |
| LIMIT without `--price` | `ValueError` — pre-flight catches it |
| STOP_LIMIT without `--stop-price` | `ValueError` — pre-flight catches it |
| Invalid symbol (e.g. `BTC`) | Validation error before API call |
| Missing `.env` credentials | Clear `EnvironmentError` message |
| Bad API key | Binance error code logged + displayed |

---

## License

MIT — use freely, contribute openly.
