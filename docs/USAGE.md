# Detailed Usage Guide

Complete usage instructions for all modes of the trading bot.

---

## GUI Mode

### Launch

```bash
python cli.py --gui
# or
python cli.py -g
# or
python gui.py
```

### Interface Layout

1. **Market Info**
   - Current price for the selected symbol
   - Available USDT balance
   - Connection status
   - **Refresh** button to update price and balance

2. **Place Order**
   - Symbol (e.g. BTCUSDT)
   - Side: BUY / SELL
   - Order Type: MARKET / LIMIT / STOP-LIMIT
   - Quantity
   - Limit Price (shown for LIMIT and STOP-LIMIT)
   - Stop Price (shown for STOP-LIMIT)

3. **Validation Status**
   - Updates as you change inputs
   - Green: checks OK
   - Red: warnings (e.g. insufficient balance, invalid price)
   - Place Order disabled when critical checks fail

4. **Order Response**
   - Scrollable log with order results

### Workflow

1. Add credentials in `.env`.
2. Run the GUI.
3. Click **Refresh** to load price and balance.
4. Choose symbol, side, and order type.
5. Fill quantity (and price fields when needed).
6. Check the validation section.
7. Click **Place Order**.
8. View the result in the log area.

### Tips

- Ensure market data is loaded before relying on validation.
- For LIMIT/STOP-LIMIT, price fields appear when you change order type.
- If balance is low but you still want to proceed, you may be prompted to confirm.

---

## Interactive Mode

### Launch

```bash
python cli.py --interactive
# or
python cli.py -i
```

### Flow

1. **Credentials** — Uses `.env` / env vars; prompts if missing.
2. **Symbol** — e.g. BTCUSDT (with validation).
3. **Market data** — Fetches price and balance.
4. **Side** — Choose BUY or SELL.
5. **Order type** — Choose MARKET, LIMIT, or STOP-LIMIT.
6. **Quantity** — Enter amount (hints for minimum).
7. **Price** — For LIMIT/STOP-LIMIT.
8. **Stop price** — For STOP-LIMIT.
9. **Confirmation** — Yes/No.
10. **Result** — Success or error message.
11. **Place another?** — Yes to start again, No to exit.

### Input Hints

During entry you see:

- Minimum quantity for 100 USDT notional
- Notional value
- Whether balance is enough
- Price constraints for BUY/SELL and stop/limit
- Max affordable quantity

### Example Session

```
Trading Symbol (e.g., BTCUSDT) [BTCUSDT]: BTCUSDT
ℹ Current BTCUSDT price: $66,906.80
ℹ Minimum quantity (for 100 USDT notional): ~0.001495

Order Side: 1. BUY  2. SELL
Select option (1-2) [1]: 1

Order Type: 1. MARKET  2. LIMIT  3. STOP-LIMIT
Select option (1-3) [1]: 2

Quantity (min: ~0.001495 for 100 USDT notional) [0.002]: 0.002
✓ Notional value: 133.81 USDT (meets minimum requirement)

Limit Price (USDT) (min: $66,906.80 - must be ≥ current price): 67000
...
```

---

## Command-Line Mode

### Syntax

```bash
python cli.py <SYMBOL> <SIDE> <ORDER_TYPE> <QUANTITY> [--price PRICE] [--stop-price STOP_PRICE] [--api-key KEY] [--api-secret SECRET]
```

### Examples

#### Market Order

```bash
python cli.py BTCUSDT BUY MARKET 0.002
```

- Uses current market price to compute notional.
- Minimum notional: 100 USDT.

#### Limit Order

```bash
python cli.py BTCUSDT SELL LIMIT 0.002 --price 67000
```

- BUY limit: price ≤ current market.
- SELL limit: price ≥ current market.

#### Stop-Limit Order

```bash
python cli.py BTCUSDT BUY STOP-LIMIT 0.002 --price 65000 --stop-price 66000
```

- BUY stop-limit: stop price ≥ current market; stop price ≥ limit price.
- SELL stop-limit: stop price ≤ current market; stop price ≤ limit price.

#### Using CLI Credentials

```bash
python cli.py BTCUSDT BUY MARKET 0.002 --api-key "key" --api-secret "secret"
```

### Output

1. **Order Request Summary** — Symbol, side, type, quantity, prices.
2. **Market Data** — Current price and balance (when available).
3. **Validation Warnings** (if any) — Notional, balance, price rules.
4. **Order Response** — Order ID, status, executed quantity, price.
5. **Result** — Success or error message.

---

## Order Type Reference

### MARKET

- **Execution:** Immediate at best available price.
- **Fields:** Symbol, Side, Quantity.
- **Constraints:** Notional ≥ 100 USDT; for BUY, order value ≤ balance.

### LIMIT

- **Execution:** When market reaches or improves on limit price.
- **Fields:** Symbol, Side, Quantity, Price.
- **Constraints:**  
  - BUY: price ≤ current market.  
  - SELL: price ≥ current market.  
  - Notional ≥ 100 USDT.

### STOP-LIMIT

- **Execution:** Stop price triggers; then limit order is placed.
- **Fields:** Symbol, Side, Quantity, Price, Stop Price.
- **Constraints:**  
  - BUY: stop price ≥ current market; stop price ≥ limit price.  
  - SELL: stop price ≤ current market; stop price ≤ limit price.  
  - Notional ≥ 100 USDT.

---

## Validation Rules Summary

| Rule | Description |
|------|-------------|
| **Min notional** | quantity × price ≥ 100 USDT |
| **Balance** | For BUY, order value ≤ available USDT |
| **BUY limit** | Limit price ≤ current market price |
| **SELL limit** | Limit price ≥ current market price |
| **BUY stop** | Stop price ≥ current market |
| **SELL stop** | Stop price ≤ current market |
| **BUY stop-limit** | Stop price ≥ limit price |
| **SELL stop-limit** | Stop price ≤ limit price |

---

## Common Scenarios

### First-Time Setup

1. Register on [Binance Futures Testnet](https://testnet.binancefuture.com/).
2. Create API keys in API Management.
3. `cp .env.example .env` and add the keys.
4. `pip install -r requirements.txt`.

### Placing a Small Test Order

```bash
python cli.py BTCUSDT BUY MARKET 0.002
```

Use 0.002 or more for BTC to meet the 100 USDT minimum.

### Checking Balance Before Trading

Use the GUI or interactive mode and click **Refresh** or let it load; balance is shown in the Market Info section.

### Automating Orders (Scripts)

```bash
#!/bin/bash
export BINANCE_API_KEY="..."
export BINANCE_API_SECRET="..."
python cli.py BTCUSDT BUY LIMIT 0.002 --price 60000
```

---

## Log Files

Logs are stored in `logs/trading_bot_YYYYMMDD_HHMMSS.log` and include:

- Start and finish of requests
- Request parameters (no secrets)
- HTTP status and response
- Validation and runtime errors
