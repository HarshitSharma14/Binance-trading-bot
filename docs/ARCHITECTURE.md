# Architecture & Code Structure

This document explains how the trading bot is organized and how data flows through the system.

---

## Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                     USER INTERFACES                               │
├───────────────┬───────────────────────┬──────────────────────────┤
│     CLI       │  Interactive CLI      │         GUI               │
│  (cli.py)     │  (cli_interactive.py) │      (gui.py)             │
└───────┬───────┴───────────┬───────────┴──────────────┬────────────┘
        │                   │                          │
        └───────────────────┼──────────────────────────┘
                            │
                            ▼
        ┌───────────────────────────────────────────┐
        │           OrderManager (orders.py)          │
        │  - place_order()                           │
        │  - format_order_response()                 │
        └───────────────────┬───────────────────────┘
                            │
        ┌───────────────────┼───────────────────────┐
        │                   │                       │
        ▼                   ▼                       ▼
┌───────────────┐   ┌───────────────┐   ┌───────────────────────┐
│  Validators   │   │    Client     │   │   Logging Config      │
│ (validators)  │   │  (client.py)  │   │  (logging_config.py)  │
└───────────────┘   └───────┬───────┘   └───────────────────────┘
                           │
                           ▼
                ┌──────────────────────┐
                │  Binance Futures API │
                │  testnet.binance... │
                └─────────────────────┘
```

---

## Module Descriptions

### 1. `bot/client.py` — Binance API Client

**Responsibility:** HTTP communication with Binance Futures Testnet API.

**Key components:**

- **`BinanceFuturesClient`**
  - `BASE_URL`: `https://testnet.binancefuture.com`
  - `_generate_signature()` — HMAC-SHA256 for signed requests
  - `_request()` — HTTP GET/POST with error handling

- **Public methods:**
  - `get_ticker_price(symbol)` — Current market price
  - `get_account_balance()` — USDT balance
  - `place_market_order(symbol, side, quantity)`
  - `place_limit_order(symbol, side, quantity, price)`
  - `place_stop_limit_order(symbol, side, quantity, price, stop_price)`

**Request flow:** Parameters → URL encode → Add timestamp → Sign → POST/GET → Parse JSON.

---

### 2. `bot/validators.py` — Input Validation

**Responsibility:** Validate and normalize user input before sending to the API.

**Functions:**

| Function | Purpose |
|----------|---------|
| `validate_symbol()` | Format symbol (e.g. BTCUSDT) |
| `validate_side()` | BUY or SELL |
| `validate_order_type()` | MARKET, LIMIT, STOP-LIMIT |
| `validate_quantity()` | Positive number |
| `validate_price()` | Positive price |
| `validate_stop_price()` | Positive stop price |
| `validate_order_inputs()` | Full order validation |

**Errors:** `ValidationError` for invalid input.

---

### 3. `bot/orders.py` — Order Management

**Responsibility:** Orchestrate validation and order placement.

**`OrderManager`:**

- `place_order()` — Validates → calls correct client method → returns API response
- `format_order_response()` — Formats response for display (e.g. orderId, status, price)

**Order routing:**

- MARKET → `client.place_market_order()`
- LIMIT → `client.place_limit_order()`
- STOP-LIMIT → `client.place_stop_limit_order()`

---

### 4. `bot/logging_config.py` — Logging

**Responsibility:** Centralized logging setup.

- Creates `logs/` directory
- Timestamped log files: `trading_bot_YYYYMMDD_HHMMSS.log`
- File handler (DEBUG) + console handler (INFO)
- Used by all modules via `logging.getLogger("trading_bot")`

---

### 5. `cli.py` — Command-Line Entry Point

**Responsibility:** Parse arguments and delegate to the correct interface.

**Flow:**
1. Parse args (`--gui`, `--interactive`, or positional)
2. Load credentials from env/CLI
3. For GUI: call `gui.main()`
4. For interactive: call `cli_interactive.main()`
5. For direct: create client → `OrderManager.place_order()` → print result

**Validation before placing:** Uses market price and balance to print warnings (notional, balance, price rules).

---

### 6. `cli_interactive.py` — Interactive CLI

**Responsibility:** Step-by-step ordering flow.

**Flow:**
1. Credentials (env or prompt)
2. Symbol
3. Fetch price and balance
4. Side (menu)
5. Order type (menu)
6. Quantity (with validation)
7. Price and stop price (when needed)
8. Confirmation
9. Place order → show result
10. Optionally place another order

**Helpers:**
- `get_input()`, `get_choice()`, `validate_and_get_input()`
- `print_header()`, `print_success()`, `print_error()`, `print_info()`

---

### 7. `gui.py` — Graphical Interface

**Responsibility:** Tkinter-based GUI for placing orders.

**Components:**
- Market info (price, balance)
- Order form (symbol, side, type, quantity, price fields)
- Validation status panel
- Order response log
- Place Order button

**Order placement:**
- `_place_order()` runs validation and starts a background thread
- Thread calls API → uses `root.after()` to update UI in main thread
- Success/error callbacks reset button and log result
- Timeout check resets button after ~30 seconds if no response

**Validation:** `_validate_order()` runs when inputs change, updates status panel, enables/disables Place Order button.

---

## Data Flow: Placing an Order

1. User enters data (GUI / interactive / CLI).
2. Validation: `validate_order_inputs()` checks format and required fields.
3. `OrderManager.place_order()` receives validated data.
4. Client chooses method: market, limit, or stop-limit.
5. Client builds params and signs the request.
6. HTTP POST to Binance.
7. Parse response and return to caller.
8. UI (GUI/CLI) shows response and updates state.

---

## Error Handling

| Layer | Behavior |
|-------|----------|
| **Validators** | Raise `ValidationError` |
| **Client** | Raises `ValueError` (API) or `requests.RequestException` (network) |
| **OrderManager** | Re-raises exceptions from validation and client |
| **CLI** | Catches, prints message, exits |
| **Interactive** | Catches, prints message, may retry |
| **GUI** | Catches, shows dialog, resets button |

---

## Security Notes

- API secret used only for signing requests
- Credentials via `.env` or environment variables
- Testnet only — no real funds
- Logs do not include API secret
