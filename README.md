# Binance Futures Testnet Trading Bot

A Python trading bot for placing **Market**, **Limit**, and **Stop-Limit** orders on Binance Futures Testnet (USDT-M). Designed with clean architecture, validation, logging, and three user interfaces: **GUI**, **Interactive CLI**, and **Command-Line**.

---

## Table of Contents

- [Quick Start](#quick-start)
- [Features](#features)
- [Installation](#installation)
- [Configuration](#configuration)
- [Usage](#usage)
- [Order Types](#order-types)
- [Validation & Warnings](#validation--warnings)
- [Project Structure](#project-structure)
- [Documentation](#documentation)
- [Troubleshooting](#troubleshooting)

---

## Quick Start

```bash
# 1. Install
cd trading_bot
pip install -r requirements.txt

# 2. Configure (create .env with your API credentials)
cp .env.example .env
# Edit .env: add BINANCE_API_KEY and BINANCE_API_SECRET

# 3. Run
python cli.py --gui          # Graphical interface
python cli.py --interactive  # Guided CLI
python cli.py BTCUSDT BUY MARKET 0.002  # Direct command
```

**Get API credentials:** [Binance Futures Testnet](https://testnet.binancefuture.com/) → API Management

---

## Features

| Feature | Description |
|--------|-------------|
| **Order Types** | Market, Limit, Stop-Limit |
| **Sides** | BUY and SELL |
| **GUI** | Tkinter-based graphical interface with real-time validation |
| **Interactive CLI** | Step-by-step guided prompts with menus |
| **Command-Line** | Scriptable mode for automation |
| **Validation** | Notional value, balance, price constraints |
| **Logging** | Timestamped log files for all API activity |
| **Error Handling** | Clear messages for API, network, and validation errors |
| **Credentials** | `.env` file, environment variables, or CLI args |

---

## Installation

### Requirements

- Python 3.8+
- Internet connection
- Binance Futures Testnet account

### Steps

```bash
git clone <repository-url>
cd trading_bot
pip install -r requirements.txt
```

**Dependencies:** `requests`, `python-dotenv` (see `requirements.txt`)

---

## Configuration

### API Credentials

The bot reads credentials in this order: CLI args → environment variables → `.env` file.

**Option 1: `.env` (recommended)**

```bash
cp .env.example .env
```

Edit `.env`:
```
BINANCE_API_KEY=your_api_key_here
BINANCE_API_SECRET=your_api_secret_here
```

**Option 2: Environment variables**

```bash
export BINANCE_API_KEY="your_key"
export BINANCE_API_SECRET="your_secret"
```

**Option 3: CLI arguments**

```bash
python cli.py ... --api-key "your_key" --api-secret "your_secret"
```

---

## Usage

### GUI Mode

```bash
python cli.py --gui
# or
python gui.py
```

- Market info: current price, balance
- Order form: symbol, side, type, quantity, price fields
- Real-time validation and warnings
- Order response log

### Interactive Mode

```bash
python cli.py --interactive
# or
python cli.py -i
```

- Guided prompts
- Menus for side and order type
- Validation hints during input
- Order confirmation before placement
- Option to place multiple orders

### Command-Line Mode

```bash
python cli.py <SYMBOL> <SIDE> <ORDER_TYPE> <QUANTITY> [--price PRICE] [--stop-price STOP_PRICE]
```

**Arguments:**
- `SYMBOL` — e.g. `BTCUSDT`, `ETHUSDT`
- `SIDE` — `BUY` or `SELL`
- `ORDER_TYPE` — `MARKET`, `LIMIT`, or `STOP-LIMIT`
- `QUANTITY` — e.g. `0.002`
- `--price` — Required for LIMIT and STOP-LIMIT
- `--stop-price` — Required for STOP-LIMIT

**Examples:**

```bash
# Market order
python cli.py BTCUSDT BUY MARKET 0.002

# Limit order
python cli.py BTCUSDT SELL LIMIT 0.002 --price 63600

# Stop-Limit order
python cli.py BTCUSDT BUY STOP-LIMIT 0.002 --price 60000 --stop-price 61000
```

---

## Order Types

| Type | Description | Required Fields |
|------|-------------|-----------------|
| **MARKET** | Immediate execution at best price | symbol, side, quantity |
| **LIMIT** | Execute at specified price or better | symbol, side, quantity, price |
| **STOP-LIMIT** | Limit order activated at stop price | symbol, side, quantity, price, stop-price |

**Price rules:**
- BUY limit: price ≤ current market
- SELL limit: price ≥ current market
- BUY stop-limit: stop price ≥ current market
- SELL stop-limit: stop price ≤ current market

---

## Validation & Warnings

Warnings are shown in all modes before placing orders:

| Check | Rule | Action if Failed |
|-------|------|------------------|
| **Minimum Notional** | quantity × price ≥ 100 USDT | Order rejected by exchange |
| **Balance** | Order value ≤ available USDT | "Margin insufficient" error |
| **Price Constraints** | See rules above | Order rejected by exchange |

The bot shows:
- Minimum quantity for 100 USDT notional
- Maximum quantity based on balance
- Price constraint guidance
- Status messages (✓ OK / ⚠ warning)

---

## Project Structure

```
trading_bot/
├── bot/                    # Core package
│   ├── __init__.py
│   ├── client.py           # Binance API client (HTTP, signing)
│   ├── orders.py           # Order placement logic
│   ├── validators.py       # Input validation
│   └── logging_config.py   # Logging setup
├── cli.py                  # CLI entry point (argparse)
├── cli_interactive.py      # Interactive CLI flow
├── gui.py                  # Tkinter GUI
├── .env.example            # Credential template
├── requirements.txt
├── README.md               # This file
└── docs/                   # Additional documentation
    ├── ARCHITECTURE.md      # Code structure & flow
    └── USAGE.md             # Detailed usage guide
```

---

## Documentation

| Document | Description |
|----------|-------------|
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | Code structure, data flow, module responsibilities |
| [docs/USAGE.md](docs/USAGE.md) | Detailed usage for GUI, Interactive, and CLI modes |

---

## Logging

Logs are written to `logs/trading_bot_YYYYMMDD_HHMMSS.log`:

- API requests and responses
- Validation errors
- Exceptions
- Order placement results

---

## Troubleshooting

| Issue | Solution |
|-------|----------|
| "API credentials are required" | Set `.env` or environment variables |
| "Order's notional must be no smaller than 100" | Ensure quantity × price ≥ 100 USDT |
| "Margin is insufficient" | Reduce quantity to fit balance |
| "Limit price can't be lower/higher than..." | Adjust price to match side rules |
| "Connection error" | Check network and firewall |
| GUI not appearing | Run from terminal; check if window is behind others |

---

## Assumptions

- Binance Futures **Testnet only** (do not use production keys)
- USDT-margined (USDT-M) contracts
- Limit orders use GTC (Good Till Cancel) by default
- Minimum notional: 100 USDT per order

---

## License

Provided as-is for evaluation purposes.
