# Binance Futures Testnet Trading Bot

A Python CLI app that places **MARKET** and **LIMIT** orders (plus Stop-Market / Stop-Limit) on the **Binance Futures Testnet (USDT-M)**.

Testnet base URL: `https://testnet.binancefuture.com`

---

## Project Structure

```
trading_bot/
├── bot/
│   ├── client.py          # Binance REST client — signing, retries, error handling
│   ├── orders.py          # Order placement logic and result parsing
│   ├── validators.py      # Input validation
│   ├── config.py          # All tunables (URL, timeout, retries) via env vars
│   └── logging_config.py  # Rotating file + console logger
├── cli.py                 # CLI entry point (argparse)
├── logs/
│   ├── trading_bot.log    # Combined log (auto-created on first run)
│   ├── market_order.log   # Sample MARKET order log
│   └── limit_order.log    # Sample LIMIT order log
├── tests/
│   ├── test_validators.py
│   ├── test_client.py
│   └── test_orders.py
├── requirements.txt
└── README.md
```

---

## Setup

### 1. Get Testnet API Credentials

1. Go to [https://testnet.binancefuture.com](https://testnet.binancefuture.com)
2. Log in with your GitHub account
3. Click **API Key** and generate a key pair
4. Save your **API Key** and **Secret Key**

### 2. Install Dependencies

```bash
cd trading_bot
pip install -r requirements.txt
```

### 3. Set Credentials

**Linux / macOS**
```bash
export BINANCE_API_KEY="your_api_key"
export BINANCE_API_SECRET="your_api_secret"
```

**Windows (PowerShell)**
```powershell
$env:BINANCE_API_KEY="your_api_key"
$env:BINANCE_API_SECRET="your_api_secret"
```

If env vars are not set, the CLI will prompt you to enter them interactively.

---

## How to Run

All commands are run from inside the `trading_bot/` directory.

```bash
python cli.py --symbol SYMBOL --side BUY|SELL --type ORDER_TYPE --quantity QTY [--price PRICE] [--stop-price STOP]
```

### MARKET order

```bash
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001
```

### LIMIT order

```bash
python cli.py --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.001 --price 87000
```

### Stop-Market order (bonus)

```bash
python cli.py --symbol ETHUSDT --side BUY --type STOP_MARKET --quantity 0.01 --stop-price 3200
```

### Stop-Limit order (bonus)

```bash
python cli.py --symbol ETHUSDT --side SELL --type STOP --quantity 0.01 --price 3100 --stop-price 3150
```

### Debug logging

```bash
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001 --log-level DEBUG
```

---

## Sample Output

```
==================================================
  ORDER REQUEST SUMMARY
==================================================
  Symbol     : BTCUSDT
  Side       : BUY
  Order Type : MARKET
  Quantity   : 0.001
==================================================

[SUCCESS] Order placed successfully!

--------------------------------------------------
  Order ID    : 3865824691
  Symbol      : BTCUSDT
  Side        : BUY
  Type        : MARKET
  Status      : FILLED
  Orig Qty    : 0.001
  Executed Qty: 0.001
  Avg Price   : 84321.50
--------------------------------------------------
```

---

## Logging

Logs are written to `logs/trading_bot.log` and rotate at 5 MB (3 backups kept).

| Level | What is logged |
|-------|---------------|
| DEBUG | Full request params and raw API response body |
| INFO  | Order intent and result summary |
| ERROR | Validation failures, API errors, network issues |

Sample log files are included in `logs/`:
- `market_order.log` — MARKET BUY on BTCUSDT
- `limit_order.log` — LIMIT SELL on BTCUSDT

---

## Running Tests

```bash
python -m pytest tests/ -v
```

71 tests covering validators, client (mocked HTTP), and order manager.

---

## Supported Order Types

| Type        | Required flags                        |
|-------------|---------------------------------------|
| MARKET      | `--symbol` `--side` `--quantity`      |
| LIMIT       | above + `--price`                     |
| STOP_MARKET | above (no price) + `--stop-price`     |
| STOP        | `--symbol` `--side` `--quantity` `--price` `--stop-price` |

---

## Assumptions

- All orders target **USDT-M Futures Testnet** (`https://testnet.binancefuture.com`)
- LIMIT orders use `timeInForce=GTC`
- Credentials come from env vars `BINANCE_API_KEY` / `BINANCE_API_SECRET`, with interactive fallback
- No position or balance checks — this is an order-placement tool only
- Minimum quantity for BTCUSDT on testnet is `0.001`
