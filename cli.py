#!/usr/bin/env python3
"""CLI interface for the trading bot."""

import argparse
import os
import sys
from typing import Optional, Tuple

# Try to load .env file if python-dotenv is available
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass  # python-dotenv is optional

from bot.client import BinanceFuturesClient
from bot.orders import OrderManager
from bot.logging_config import setup_logging
from bot.validators import ValidationError


logger = setup_logging()


def get_api_credentials() -> Tuple[str, str]:
    """
    Get API credentials from environment variables or prompt user.
    
    Returns:
        Tuple of (api_key, api_secret)
    """
    api_key = os.getenv("BINANCE_API_KEY")
    api_secret = os.getenv("BINANCE_API_SECRET")
    
    if not api_key or not api_secret:
        print("Warning: API credentials not found in environment variables.")
        print("Please set BINANCE_API_KEY and BINANCE_API_SECRET")
        print("or provide them via command line arguments.")
        sys.exit(1)
    
    return api_key, api_secret


def main():
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        description="Binance Futures Testnet Trading Bot",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # GUI mode
  python cli.py --gui
  
  # Interactive mode (CLI)
  python cli.py --interactive
  
  # Market order
  python cli.py BTCUSDT BUY MARKET 0.002
  
  # Limit order
  python cli.py BTCUSDT SELL LIMIT 0.002 --price 63600
  
  # Stop-Limit order
  python cli.py BTCUSDT BUY STOP-LIMIT 0.002 --price 60000 --stop-price 61000
  
Environment Variables:
  BINANCE_API_KEY: Your Binance API key
  BINANCE_API_SECRET: Your Binance API secret
        """
    )
    
    parser.add_argument(
        "symbol",
        nargs="?",
        help="Trading symbol (e.g., BTCUSDT)"
    )
    
    parser.add_argument(
        "side",
        nargs="?",
        choices=["BUY", "SELL"],
        help="Order side"
    )
    
    parser.add_argument(
        "order_type",
        nargs="?",
        choices=["MARKET", "LIMIT", "STOP-LIMIT"],
        help="Order type"
    )
    
    parser.add_argument(
        "quantity",
        nargs="?",
        help="Order quantity"
    )
    
    parser.add_argument(
        "--price",
        help="Order price (required for LIMIT and STOP-LIMIT orders)"
    )
    
    parser.add_argument(
        "--stop-price",
        help="Stop price (required for STOP-LIMIT orders)"
    )
    
    parser.add_argument(
        "--interactive",
        "-i",
        action="store_true",
        help="Launch interactive mode"
    )
    
    parser.add_argument(
        "--gui",
        "-g",
        action="store_true",
        help="Launch GUI mode"
    )
    
    parser.add_argument(
        "--api-key",
        help="Binance API key (overrides BINANCE_API_KEY env var)"
    )
    
    parser.add_argument(
        "--api-secret",
        help="Binance API secret (overrides BINANCE_API_SECRET env var)"
    )
    
    args = parser.parse_args()
    
    # Check for GUI mode
    if args.gui:
        from gui import main as gui_main
        gui_main()
        return
    
    # Check for interactive mode
    if args.interactive:
        from cli_interactive import main as interactive_main
        interactive_main()
        return
    
    # Validate required arguments for command-line mode
    if not all([args.symbol, args.side, args.order_type, args.quantity]):
        parser.error("Missing required arguments. Use --interactive for guided mode or provide all required arguments.")
    
    try:
        # Get API credentials
        api_key = args.api_key or os.getenv("BINANCE_API_KEY")
        api_secret = args.api_secret or os.getenv("BINANCE_API_SECRET")
        
        if not api_key or not api_secret:
            print("ERROR: API credentials are required.")
            print("Set BINANCE_API_KEY and BINANCE_API_SECRET environment variables")
            print("or use --api-key and --api-secret arguments.")
            sys.exit(1)
        
        # Initialize client and order manager
        client = BinanceFuturesClient(api_key, api_secret)
        order_manager = OrderManager(client)
        
        # Fetch market data for validation
        current_price = None
        account_balance = None
        
        try:
            current_price = client.get_ticker_price(args.symbol)
            account_balance = client.get_account_balance()
        except Exception as e:
            logger.warning(f"Could not fetch market data: {e}")
        
        # Print order request summary
        print("\n" + "=" * 60)
        print("ORDER REQUEST SUMMARY")
        print("=" * 60)
        print(f"Symbol: {args.symbol}")
        print(f"Side: {args.side}")
        print(f"Order Type: {args.order_type}")
        print(f"Quantity: {args.quantity}")
        if args.price:
            print(f"Price: {args.price}")
        if hasattr(args, 'stop_price') and args.stop_price:
            print(f"Stop Price: {args.stop_price}")
        
        # Show market data and validation warnings
        if current_price:
            print(f"\nCurrent {args.symbol} price: ${current_price:,.2f}")
        
        if account_balance is not None:
            print(f"Available USDT balance: ${account_balance:,.2f}")
        
        # Validate notional value and balance
        warnings = []
        try:
            qty_val = float(args.quantity)
            
            # Calculate notional value
            if args.order_type == "MARKET":
                if current_price:
                    notional = qty_val * current_price
                else:
                    notional = None
            elif args.order_type in ["LIMIT", "STOP-LIMIT"]:
                if args.price:
                    notional = qty_val * float(args.price)
                else:
                    notional = None
            else:
                notional = None
            
            if notional is not None:
                print(f"\nOrder Notional Value: ${notional:,.2f} USDT")
                
                if notional < 100:
                    warnings.append(
                        f"⚠ WARNING: Notional value (${notional:,.2f}) is below minimum (100 USDT)"
                    )
                    if current_price:
                        min_qty = 100 / current_price
                        warnings.append(f"   Minimum quantity required: ~{min_qty:.6f}")
                else:
                    print(f"✓ Notional value meets minimum requirement (100 USDT)")
                
                # Check balance for BUY orders
                if args.side == "BUY" and account_balance is not None:
                    if notional > account_balance:
                        warnings.append(
                            f"⚠ WARNING: Order value (${notional:,.2f}) exceeds available balance (${account_balance:,.2f})"
                        )
                        if args.order_type == "MARKET" and current_price:
                            max_qty = account_balance / current_price
                            warnings.append(f"   Maximum quantity you can afford: ~{max_qty:.6f}")
                        elif args.price:
                            max_qty = account_balance / float(args.price)
                            warnings.append(f"   Maximum quantity you can afford: ~{max_qty:.6f}")
                    else:
                        remaining = account_balance - notional
                        print(f"✓ Sufficient balance. Remaining after order: ${remaining:,.2f}")
            
            # Validate price constraints for LIMIT orders
            if args.order_type == "LIMIT" and args.price and current_price:
                try:
                    price_val = float(args.price)
                    if args.side == "BUY":
                        if price_val > current_price:
                            warnings.append(
                                f"⚠ WARNING: Limit price (${price_val:,.2f}) exceeds current price (${current_price:,.2f})"
                            )
                            warnings.append("   For BUY limit orders, price must be ≤ current market price")
                    else:  # SELL
                        if price_val < current_price:
                            warnings.append(
                                f"⚠ WARNING: Limit price (${price_val:,.2f}) is below current price (${current_price:,.2f})"
                            )
                            warnings.append("   For SELL limit orders, price must be ≥ current market price")
                except (ValueError, TypeError):
                    pass
            
            # Validate STOP-LIMIT price relationship and constraints
            if args.order_type == "STOP-LIMIT" and args.price and hasattr(args, 'stop_price') and args.stop_price:
                try:
                    price_val = float(args.price)
                    stop_val = float(args.stop_price)
                    
                    # Check stop price vs current price
                    if current_price:
                        if args.side == "BUY":
                            if stop_val < current_price:
                                warnings.append(
                                    f"⚠ WARNING: Stop price (${stop_val:,.2f}) is below current price (${current_price:,.2f})"
                                )
                                warnings.append("   For BUY stop-limit, stop price must be ≥ current market price")
                        else:  # SELL
                            if stop_val > current_price:
                                warnings.append(
                                    f"⚠ WARNING: Stop price (${stop_val:,.2f}) exceeds current price (${current_price:,.2f})"
                                )
                                warnings.append("   For SELL stop-limit, stop price must be ≤ current market price")
                    
                    # Check stop vs limit price relationship
                    if args.side == "BUY":
                        if stop_val < price_val:
                            warnings.append("⚠ WARNING: For BUY stop-limit, stop price should be ≥ limit price")
                    else:  # SELL
                        if stop_val > price_val:
                            warnings.append("⚠ WARNING: For SELL stop-limit, stop price should be ≤ limit price")
                except (ValueError, TypeError):
                    pass
        except (ValueError, TypeError) as e:
            logger.warning(f"Could not validate order: {e}")
        
        # Show warnings
        if warnings:
            print("\n" + "=" * 60)
            print("⚠ VALIDATION WARNINGS")
            print("=" * 60)
            for warning in warnings:
                print(warning)
            print("=" * 60)
            print("\n⚠ These warnings may prevent your order from being placed.")
            print("Please review and adjust your order parameters.\n")
        
        print("=" * 60 + "\n")
        
        # Place order
        response = order_manager.place_order(
            symbol=args.symbol,
            side=args.side,
            order_type=args.order_type,
            quantity=args.quantity,
            price=args.price,
            stop_price=getattr(args, 'stop_price', None)
        )
        
        # Display response
        formatted_response = order_manager.format_order_response(response)
        print(formatted_response)
        
        # Success message
        status = response.get("status", "").upper()
        if status in ["NEW", "FILLED", "PARTIALLY_FILLED"]:
            print("\n✓ Order placed successfully!")
        else:
            print(f"\n⚠ Order status: {status}")
        
        logger.info("Order placement completed successfully")
        
    except ValidationError as e:
        print(f"\n✗ Validation Error: {e}")
        logger.error(f"Validation error: {e}")
        sys.exit(1)
    except ValueError as e:
        print(f"\n✗ API Error: {e}")
        logger.error(f"API error: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"\n✗ Unexpected Error: {e}")
        logger.exception("Unexpected error occurred")
        sys.exit(1)


if __name__ == "__main__":
    main()
