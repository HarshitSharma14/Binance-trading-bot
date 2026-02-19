#!/usr/bin/env python3
"""Interactive CLI interface for the trading bot."""

import os
import sys
from typing import Optional, Tuple

# Try to load .env file if python-dotenv is available
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

from bot.client import BinanceFuturesClient
from bot.orders import OrderManager
from bot.logging_config import setup_logging
from bot.validators import ValidationError


logger = setup_logging()


def print_header(title: str):
    """Print a formatted header."""
    print("\n" + "=" * 60)
    print(f"  {title}")
    print("=" * 60 + "\n")


def print_success(message: str):
    """Print a success message."""
    print(f"\n✓ {message}\n")


def print_error(message: str):
    """Print an error message."""
    print(f"\n✗ {message}\n")


def print_info(message: str):
    """Print an info message."""
    print(f"ℹ {message}")


def get_input(prompt: str, default: Optional[str] = None) -> str:
    """
    Get user input with optional default value.
    
    Args:
        prompt: Prompt text
        default: Default value if user presses Enter
        
    Returns:
        User input or default value
    """
    if default:
        full_prompt = f"{prompt} [{default}]: "
    else:
        full_prompt = f"{prompt}: "
    
    value = input(full_prompt).strip()
    return value if value else (default or "")


def get_choice(prompt: str, choices: list, default: Optional[str] = None) -> str:
    """
    Get user choice from a list of options.
    
    Args:
        prompt: Prompt text
        choices: List of choice strings
        default: Default choice index (0-based)
        
    Returns:
        Selected choice
    """
    print(f"\n{prompt}")
    for i, choice in enumerate(choices, 1):
        marker = "→" if default and i == default + 1 else " "
        print(f"  {marker} {i}. {choice}")
    
    while True:
        try:
            choice_input = input(f"\nSelect option (1-{len(choices)})" + 
                                (f" [{default + 1}]" if default is not None else "") + ": ").strip()
            
            if not choice_input and default is not None:
                return choices[default]
            
            choice_num = int(choice_input)
            if 1 <= choice_num <= len(choices):
                return choices[choice_num - 1]
            else:
                print_error(f"Please enter a number between 1 and {len(choices)}")
        except ValueError:
            print_error("Please enter a valid number")
        except KeyboardInterrupt:
            print("\n\nOperation cancelled.")
            sys.exit(0)


def validate_and_get_input(
    prompt: str,
    validator_func,
    error_msg: str,
    default: Optional[str] = None
) -> str:
    """
    Get and validate user input.
    
    Args:
        prompt: Prompt text
        validator_func: Validation function
        error_msg: Error message to display
        default: Default value
        
    Returns:
        Validated input
    """
    while True:
        try:
            value = get_input(prompt, default)
            if not value:
                print_error("This field is required")
                continue
            validator_func(value)
            return value
        except ValidationError as e:
            print_error(f"{error_msg}: {e}")
        except KeyboardInterrupt:
            print("\n\nOperation cancelled.")
            sys.exit(0)


def get_api_credentials() -> Tuple[str, str]:
    """Get API credentials from environment or prompt user."""
    api_key = os.getenv("BINANCE_API_KEY")
    api_secret = os.getenv("BINANCE_API_SECRET")
    
    if not api_key or not api_secret:
        print_header("API Credentials Required")
        print_info("API credentials not found in environment variables.")
        print_info("Please enter your Binance Futures Testnet credentials.\n")
        
        api_key = input("API Key: ").strip()
        api_secret = input("API Secret: ").strip()
        
        if not api_key or not api_secret:
            print_error("API credentials are required.")
            sys.exit(1)
    
    return api_key, api_secret


def interactive_order_placement():
    """Interactive order placement flow."""
    print_header("Binance Futures Testnet Trading Bot")
    print("Welcome! This interactive mode will guide you through placing an order.\n")
    
    # Get API credentials
    api_key, api_secret = get_api_credentials()
    
    # Initialize client and order manager
    try:
        client = BinanceFuturesClient(api_key, api_secret)
        order_manager = OrderManager(client)
        print_success("Connected to Binance Futures Testnet")
    except Exception as e:
        print_error(f"Failed to initialize client: {e}")
        sys.exit(1)
    
    # Get order details
    print_header("Order Details")
    
    # Symbol
    from bot.validators import validate_symbol
    symbol = validate_and_get_input(
        "Trading Symbol (e.g., BTCUSDT)",
        validate_symbol,
        "Invalid symbol",
        "BTCUSDT"
    ).upper()
    
    # Fetch current market price and account balance for guidance
    try:
        current_price = client.get_ticker_price(symbol)
        account_balance = client.get_account_balance()
        
        if current_price:
            print_info(f"Current {symbol} price: ${current_price:,.2f}")
            min_quantity = max(0.0001, 100 / current_price)  # Minimum for 100 USDT notional
            print_info(f"Minimum quantity (for 100 USDT notional): ~{min_quantity:.6f}")
        else:
            current_price = None
            print_info("Could not fetch current price. Using default guidance.")
        
        if account_balance is not None:
            print_info(f"Available USDT balance: ${account_balance:,.2f}")
        else:
            account_balance = None
            print_info("Could not fetch account balance.")
    except Exception as e:
        current_price = None
        account_balance = None
        logger.warning(f"Could not fetch price/balance: {e}")
    
    # Side
    side = get_choice("Order Side", ["BUY", "SELL"], default=0)
    
    # Order Type
    order_type = get_choice(
        "Order Type",
        ["MARKET", "LIMIT", "STOP-LIMIT"],
        default=0
    )
    
    # Quantity with guidance
    from bot.validators import validate_quantity
    if current_price:
        suggested_qty = max(0.002, (100 / current_price) * 1.1)  # 10% buffer
        qty_hint = f" (min: ~{100/current_price:.6f} for 100 USDT notional)"
    else:
        suggested_qty = "0.002"
        qty_hint = " (minimum notional: 100 USDT)"
    
    quantity = validate_and_get_input(
        f"Quantity{qty_hint}",
        validate_quantity,
        "Invalid quantity",
        str(suggested_qty)
    )
    
    # Show notional value and balance check
    if current_price:
        try:
            qty_val = float(quantity)
            notional = qty_val * current_price
            
            if notional < 100:
                print_info(f"⚠ Warning: Notional value ({notional:.2f} USDT) is below minimum (100 USDT)")
                print_info(f"   Consider increasing quantity to at least {100/current_price:.6f}")
            else:
                print_info(f"✓ Notional value: {notional:.2f} USDT (meets minimum requirement)")
            
            # Check balance for BUY orders
            if side == "BUY" and account_balance is not None:
                if notional > account_balance:
                    print_info(f"⚠ Warning: Order value ({notional:.2f} USDT) exceeds available balance (${account_balance:,.2f})")
                    print_info(f"   Maximum quantity you can afford: ~{account_balance/current_price:.6f}")
                else:
                    remaining = account_balance - notional
                    print_info(f"✓ Sufficient balance. Remaining after order: ${remaining:,.2f}")
        except:
            pass
    
    # Price (for LIMIT and STOP-LIMIT) with guidance
    price = None
    if order_type in ["LIMIT", "STOP-LIMIT"]:
        from bot.validators import validate_price
        
        if current_price:
            if order_type == "LIMIT":
                if side == "BUY":
                    price_hint = f" (max: ${current_price:,.2f} - must be ≤ current price)"
                else:  # SELL
                    price_hint = f" (min: ${current_price:,.2f} - must be ≥ current price)"
            else:  # STOP-LIMIT
                if side == "BUY":
                    price_hint = f" (limit price, typically < stop price, current: ${current_price:,.2f})"
                else:  # SELL
                    price_hint = f" (limit price, typically > stop price, current: ${current_price:,.2f})"
        else:
            price_hint = ""
        
        price = validate_and_get_input(
            f"Limit Price (USDT){price_hint}",
            validate_price,
            "Invalid price"
        )
        
        # Show notional value and balance check for LIMIT orders
        if order_type == "LIMIT" and current_price:
            try:
                qty_val = float(quantity)
                price_val = float(price)
                notional = qty_val * price_val
                
                if notional < 100:
                    print_info(f"⚠ Warning: Notional value ({notional:.2f} USDT) is below minimum (100 USDT)")
                else:
                    print_info(f"✓ Notional value: {notional:.2f} USDT (meets minimum requirement)")
                
                # Check price constraints
                if side == "BUY":
                    if price_val > current_price:
                        print_info(f"⚠ WARNING: Limit price (${price_val:,.2f}) exceeds current price (${current_price:,.2f})")
                        print_info(f"   For BUY limit orders, price must be ≤ current market price")
                        print_info(f"   Order may be rejected by exchange")
                    else:
                        print_info(f"✓ Price constraint OK: Limit price ≤ current price")
                else:  # SELL
                    if price_val < current_price:
                        print_info(f"⚠ WARNING: Limit price (${price_val:,.2f}) is below current price (${current_price:,.2f})")
                        print_info(f"   For SELL limit orders, price must be ≥ current market price")
                        print_info(f"   Order may be rejected by exchange")
                    else:
                        print_info(f"✓ Price constraint OK: Limit price ≥ current price")
                
                # Check balance for BUY orders
                if side == "BUY" and account_balance is not None:
                    if notional > account_balance:
                        print_info(f"⚠ Warning: Order value ({notional:.2f} USDT) exceeds available balance (${account_balance:,.2f})")
                        print_info(f"   Maximum quantity you can afford: ~{account_balance/price_val:.6f}")
                        print_info(f"   Order will FAIL due to insufficient balance")
                    else:
                        remaining = account_balance - notional
                        print_info(f"✓ Sufficient balance. Remaining after order: ${remaining:,.2f}")
            except:
                pass
    
    # Stop Price (for STOP-LIMIT) with guidance
    stop_price = None
    if order_type == "STOP-LIMIT":
        from bot.validators import validate_stop_price
        
        if current_price:
            if side == "BUY":
                stop_hint = f" (min: ${current_price:,.2f} - must be ≥ current price for BUY stop)"
                print_info(f"\nStop Price: Activates when price reaches this level (≥ ${current_price:,.2f})")
            else:  # SELL
                stop_hint = f" (max: ${current_price:,.2f} - must be ≤ current price for SELL stop)"
                print_info(f"\nStop Price: Activates when price reaches this level (≤ ${current_price:,.2f})")
        else:
            stop_hint = ""
            print_info("\nStop Price: The price at which the stop order becomes active.")
        
        stop_price = validate_and_get_input(
            f"Stop Price (USDT){stop_hint}",
            validate_stop_price,
            "Invalid stop price"
        )
        
        # Additional validation hint for stop vs limit price relationship and balance check
        if price and stop_price:
            try:
                price_val = float(price)
                stop_val = float(stop_price)
                qty_val = float(quantity)
                notional = qty_val * price_val
                
                # Check stop price vs current price constraints
                if current_price:
                    if side == "BUY":
                        if stop_val < current_price:
                            print_info(f"⚠ WARNING: Stop price (${stop_val:,.2f}) is below current price (${current_price:,.2f})")
                            print_info(f"   For BUY stop-limit, stop price must be ≥ current market price")
                            print_info(f"   Order may be rejected by exchange")
                        else:
                            print_info(f"✓ Stop price constraint OK: Stop price ≥ current price")
                    else:  # SELL
                        if stop_val > current_price:
                            print_info(f"⚠ WARNING: Stop price (${stop_val:,.2f}) exceeds current price (${current_price:,.2f})")
                            print_info(f"   For SELL stop-limit, stop price must be ≤ current market price")
                            print_info(f"   Order may be rejected by exchange")
                        else:
                            print_info(f"✓ Stop price constraint OK: Stop price ≤ current price")
                
                # Check stop vs limit price relationship
                if side == "BUY":
                    if stop_val < price_val:
                        print_info("⚠ WARNING: For BUY stop-limit, stop price should be ≥ limit price")
                        print_info("   Order may be rejected by exchange")
                    else:
                        print_info("✓ Stop/Limit price relationship OK")
                else:  # SELL
                    if stop_val > price_val:
                        print_info("⚠ WARNING: For SELL stop-limit, stop price should be ≤ limit price")
                        print_info("   Order may be rejected by exchange")
                    else:
                        print_info("✓ Stop/Limit price relationship OK")
                
                # Check balance for BUY orders
                if side == "BUY" and account_balance is not None:
                    if notional > account_balance:
                        print_info(f"⚠ Warning: Order value ({notional:.2f} USDT) exceeds available balance (${account_balance:,.2f})")
                        print_info(f"   Maximum quantity you can afford: ~{account_balance/price_val:.6f}")
                        print_info(f"   Order will FAIL due to insufficient balance")
                    else:
                        remaining = account_balance - notional
                        print_info(f"✓ Sufficient balance. Remaining after order: ${remaining:,.2f}")
            except:
                pass
    
    # Confirm order
    print_header("Order Confirmation")
    print(f"Symbol: {symbol}")
    print(f"Side: {side}")
    print(f"Order Type: {order_type}")
    print(f"Quantity: {quantity}")
    if price:
        print(f"Price: {price}")
    if stop_price:
        print(f"Stop Price: {stop_price}")
    
    confirm = get_choice("\nConfirm order placement?", ["Yes", "No"], default=0)
    
    if confirm == "No":
        print_info("Order cancelled by user.")
        return
    
    # Place order
    print_header("Placing Order")
    try:
        response = order_manager.place_order(
            symbol=symbol,
            side=side,
            order_type=order_type,
            quantity=quantity,
            price=price,
            stop_price=stop_price
        )
        
        # Display response
        formatted_response = order_manager.format_order_response(response)
        print(formatted_response)
        
        # Success message
        status = response.get("status", "").upper()
        if status in ["NEW", "FILLED", "PARTIALLY_FILLED"]:
            print_success("Order placed successfully!")
        else:
            print(f"\n⚠ Order status: {status}")
        
        logger.info("Order placement completed successfully")
        
    except ValidationError as e:
        print_error(f"Validation Error: {e}")
        logger.error(f"Validation error: {e}")
    except ValueError as e:
        print_error(f"API Error: {e}")
        logger.error(f"API error: {e}")
    except Exception as e:
        print_error(f"Unexpected Error: {e}")
        logger.exception("Unexpected error occurred")


def main():
    """Main entry point for interactive mode."""
    try:
        interactive_order_placement()
        
        # Ask if user wants to place another order
        while True:
            another = get_choice("\nPlace another order?", ["Yes", "No"], default=1)
            if another == "No":
                print("\nThank you for using the Trading Bot!\n")
                break
            print("\n" + "-" * 60 + "\n")
            interactive_order_placement()
            
    except KeyboardInterrupt:
        print("\n\nOperation cancelled. Goodbye!\n")
        sys.exit(0)
    except Exception as e:
        print_error(f"Unexpected error: {e}")
        logger.exception("Unexpected error in interactive mode")
        sys.exit(1)


if __name__ == "__main__":
    main()
