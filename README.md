# Binance USDT-M Futures Testnet — Order CLI

A production-quality Python CLI for placing **MARKET** and **LIMIT** orders on the
[Binance USDT-M Futures Testnet](https://testnet.binancefuture.com) via the official REST API.

---

## Features

- Place **MARKET** and **LIMIT** orders (BUY / SELL)
- Full input validation with clear error messages
- Structured console output with order summary
- Rotating log file at `logs/app.log` (max 5 MB × 3 backups)
- Clean modular architecture — easy to extend
- Zero external dependencies beyond `httpx` and `python-dotenv`

---

## Project Structure

```
binance_futures_bot/
├── bot/
│   ├── __init__.py
│   ├── client.py          # Binance REST API client (signing, HTTP, error handling)
│   ├── orders.py          # Order construction & execution logic
│   ├── validators.py      # CLI input validation
│   └── logging_config.py  # Logging setup (console + rotating file)
├── logs/
│   └── app.log            # Created automatically on first run
├── cli.py                 # CLI entry point (argparse)
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

---

## Prerequisites

- Python 3.9+
- A [Binance Futures Testnet](https://testnet.binancefuture.com) account with API keys

---

## Setup

### 1. Clone / download the project

```bash
git clone <repo-url>
cd binance_futures_bot
```

### 2. Create and activate a virtual environment (recommended)

```bash
python -m venv .venv
source .venv/bin/activate        # Linux / macOS
.venv\Scripts\activate           # Windows
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure API credentials

```bash
cp .env.example .env
```

Edit `.env` and fill in your Testnet keys:

```
BINANCE_API_KEY=your_testnet_api_key_here
BINANCE_API_SECRET=your_testnet_api_secret_here
```

> **Get keys:** Log in at [testnet.binancefuture.com](https://testnet.binancefuture.com)  
> → Account → API Management → Generate Key

---

## Usage

```
python cli.py --symbol SYMBOL --side BUY|SELL --type MARKET|LIMIT --quantity QTY [--price PRICE]
```

### Arguments

| Argument      | Required             | Description                              |
|---------------|----------------------|------------------------------------------|
| `--symbol`    | Yes                  | Trading pair, e.g. `BTCUSDT`            |
| `--side`      | Yes                  | `BUY` or `SELL`                          |
| `--type`      | Yes                  | `MARKET` or `LIMIT`                      |
| `--quantity`  | Yes                  | Order quantity (base asset)              |
| `--price`     | LIMIT orders only    | Limit price                              |
| `--log-level` | No (default: `INFO`) | `DEBUG` / `INFO` / `WARNING` / `ERROR`  |

---

## Example Commands

```bash
# Market BUY — buy 0.001 BTC at market price
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001

# Market SELL — sell 0.005 ETH at market price
python cli.py --symbol ETHUSDT --side SELL --type MARKET --quantity 0.005

# Limit BUY — buy 0.01 BTC at $60,000
python cli.py --symbol BTCUSDT --side BUY --type LIMIT --quantity 0.01 --price 60000

# Limit SELL — sell 0.1 ETH at $3,200
python cli.py --symbol ETHUSDT --side SELL --type LIMIT --quantity 0.1 --price 3200

# Enable debug logging (shows raw request/response details)
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001 --log-level DEBUG
```

---

## Sample Output

```
────────────────────────────────────────────────────────────
  BINANCE FUTURES TESTNET — ORDER SUMMARY
────────────────────────────────────────────────────────────

  📋  Request
      Symbol   : BTCUSDT
      Side     : BUY
      Type     : MARKET
      Quantity : 0.001

  ✅  Order Placed Successfully

  📄  Response
      Order ID       : 3942108274
      Client OID     : web_abc123def456
      Symbol         : BTCUSDT
      Side           : BUY
      Type           : MARKET
      Status         : FILLED
      Orig Qty       : 0.001
      Executed Qty   : 0.001
      Avg Price      : 67482.10
      Price (set)    : 0
      Time-in-Force  : GTC

────────────────────────────────────────────────────────────
```

---

## Logs

All API requests, responses, and errors are logged to:

```
logs/app.log
```

The file rotates automatically at **5 MB** and keeps **3 backups**:
`app.log`, `app.log.1`, `app.log.2`, `app.log.3`.

---

## Error Handling

| Scenario                     | Behaviour                                        |
|------------------------------|--------------------------------------------------|
| Missing `--price` for LIMIT  | Validation error printed; exits with code `1`   |
| Invalid side / type          | Validation error printed; exits with code `1`   |
| Non-positive quantity        | Validation error printed; exits with code `1`   |
| Binance API error (e.g. -2010)| Error message + Binance code printed            |
| Network / timeout            | Network error message printed                    |
| Missing credentials          | Clear message directing to `.env` setup          |

---

## Extending the Bot

- **New order types** (STOP_MARKET, TAKE_PROFIT, etc.) — add a builder in `bot/orders.py`
- **Position management** — add new methods to `bot/client.py`
- **Async support** — swap `httpx.Client` for `httpx.AsyncClient` in `bot/client.py`

---

## Disclaimer

This tool is for **educational and testing purposes only** on the Binance Futures **Testnet**.
Do not use it with real funds without fully understanding the risks involved in futures trading.
