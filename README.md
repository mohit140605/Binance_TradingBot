# Binance Futures Testnet Trading Bot (Python)

A Python trading bot for placing **Market** and **Limit** orders on the Binance **Futures Testnet (USDT-M)**. Comes with both a rich **CLI** and a lightweight **web UI**.

---

## Features

- Connects to Binance Futures **Testnet** (paper trading, no real money)
- Supports **BUY** and **SELL** on both **MARKET** and **LIMIT** order types
- **Web UI** — dark trading-terminal interface at `http://localhost:8080`
- **CLI** — styled terminal interface powered by Rich
- Credentials loaded securely from a `.env` file (never hardcoded)
- Input validation before any API call is made
- Structured logging of every request, response, and error to `mybot.log`
- Typed exceptions for validation errors, API errors, and network failures
- Clean two-layer architecture: API layer (`binance_client.py`) + UI layer (`trading_bot.py` / `app.py`)

---

## Project Structure

```
├── binance_client.py   # API layer — Binance client, validation, typed exceptions
├── trading_bot.py      # CLI entry point (Rich TUI)
├── app.py              # Web UI entry point (Flask)
├── templates/
│   └── index.html      # Single-page web UI
├── requirements.txt
├── .env.example        # Credential template
├── .env                # Your real keys (gitignored)
└── mybot.log           # Created at runtime
```

---

## Requirements

- Python 3.10+
- Binance Futures Testnet account and API keys

---

## Setup

### 1. Get Testnet API Keys

1. Go to [testnet.binancefuture.com](https://testnet.binancefuture.com) and log in with GitHub
2. Click your profile → **API Key** → **Generate Key**
3. Copy both the API Key and Secret (the secret is only shown once)
4. Top up testnet USDT from the faucet on the same page

### 2. Configure Credentials

```bash
cp .env.example .env
```

Open `.env` and fill in your keys:

```
BINANCE_API_KEY=your_testnet_api_key_here
BINANCE_API_SECRET=your_testnet_api_secret_here
```

Rules:
- No quotes around values
- No spaces around `=`
- No trailing spaces

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

---

## Running the Bot

### Web UI (recommended)

```bash
python app.py
```

Open **http://localhost:8080** in your browser. You'll see:

- Connection status badge (live check against the testnet)
- BUY / SELL toggle
- MARKET / LIMIT selector — price field appears automatically for LIMIT
- Order result panel with Order ID, status, executed qty, avg price
- Activity log with timestamps

> **macOS note:** Port 5000 is reserved by AirPlay Receiver on macOS Ventura and later. This bot uses port **8080** to avoid that conflict. If 8080 is also taken, disable the conflicting service or change the port in `app.py`.

### CLI

```bash
python trading_bot.py
```

Follow the prompts for symbol, side, order type, quantity, and price (if LIMIT).

---

## Example Order (MARKET BUY)

```
Symbol:    BTCUSDT
Side:      BUY
Type:      MARKET
Quantity:  0.001
```

Expected result: Order ID returned, status `NEW` or `FILLED`.

---

## Logging

All activity is written to `mybot.log` in the project directory:

```
INFO  FuturesClient initialised (testnet=True)
INFO  REQUEST  place_order | params={'symbol': 'BTCUSDT', 'side': 'BUY', ...}
INFO  RESPONSE place_order | response={'orderId': 123456, 'status': 'NEW', ...}
ERROR API ERROR  place_order | status=400 code=-1121 msg=Invalid symbol.
```

---

## Error Handling

| Error type | Cause | Shown as |
|---|---|---|
| Validation Error | Bad parameters (missing price for LIMIT, qty ≤ 0, etc.) | Red panel before API is called |
| Binance API Error | Exchange rejected the order (includes Binance error code) | Red panel with error code |
| Network Error | Timeout, DNS failure, no internet | Red panel with reconnect hint |

---

## Security Notes

- API keys are loaded from `.env` — never commit this file
- `.env` is listed in `.gitignore`
- Use `.env.example` as the template when sharing the project
- These are **testnet keys only** — they have no access to real funds

---

## Dependencies

| Package | Purpose |
|---|---|
| `python-binance` | Binance API client |
| `python-dotenv` | Load credentials from `.env` |
| `rich` | Styled CLI output |
| `flask` | Web UI server |
| `requests` | HTTP transport (also used by python-binance) |

---

> **Disclaimer:** This bot is for educational and paper-trading purposes only. It connects to the Binance Futures **Testnet** and does not interact with real funds. Not financial advice.
