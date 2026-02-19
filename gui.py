#!/usr/bin/env python3
"""Lightweight GUI for Binance Futures Testnet Trading Bot."""

import os
import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
from typing import Optional

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

from bot.client import BinanceFuturesClient
from bot.orders import OrderManager
from bot.logging_config import setup_logging
from bot.validators import ValidationError, validate_order_inputs


logger = setup_logging()


class TradingBotGUI:
    """Lightweight GUI for placing orders on Binance Futures Testnet."""

    def __init__(self):
        try:
            self.root = tk.Tk()
            self.root.title("Binance Futures Testnet - Trading Bot")
            self.root.geometry("480x620")
            self.root.resizable(True, True)
            self.root.minsize(400, 500)

            self.client: Optional[BinanceFuturesClient] = None
            self.order_manager: Optional[OrderManager] = None
            self._current_price: Optional[float] = None
            self._account_balance: Optional[float] = None

            self._build_ui()
            self._connect()
        except Exception as e:
            logger.exception("Error initializing GUI")
            if hasattr(self, 'root'):
                messagebox.showerror("Initialization Error", f"Failed to initialize GUI: {e}")
            raise

    def _build_ui(self):
        """Build the GUI layout."""
        # Main container
        main = ttk.Frame(self.root, padding="10")
        main.pack(fill=tk.BOTH, expand=True)

        # Title
        title = ttk.Label(main, text="Binance Futures Testnet", font=("", 16, "bold"))
        title.pack(pady=(0, 5))

        subtitle = ttk.Label(main, text="Trading Bot", font=("", 12))
        subtitle.pack(pady=(0, 15))

        # Market info frame
        info_frame = ttk.LabelFrame(main, text="Market Info", padding="5")
        info_frame.pack(fill=tk.X, pady=(0, 10))

        self.price_label = ttk.Label(info_frame, text="Price: --")
        self.price_label.pack(anchor=tk.W)

        self.balance_label = ttk.Label(info_frame, text="Balance: --")
        self.balance_label.pack(anchor=tk.W)

        self.status_label = ttk.Label(info_frame, text="Status: Connecting...", foreground="gray")
        self.status_label.pack(anchor=tk.W, pady=(5, 0))

        # Order form frame
        form_frame = ttk.LabelFrame(main, text="Place Order", padding="10")
        form_frame.pack(fill=tk.X, pady=(0, 10))

        # Symbol
        ttk.Label(form_frame, text="Symbol:").grid(row=0, column=0, sticky=tk.W, pady=2)
        self.symbol_var = tk.StringVar(value="BTCUSDT")
        self.symbol_entry = ttk.Entry(form_frame, textvariable=self.symbol_var, width=15)
        self.symbol_entry.grid(row=0, column=1, sticky=tk.W, pady=2, padx=(10, 0))
        ttk.Button(form_frame, text="Refresh", command=self._refresh_market_data, width=8).grid(
            row=0, column=2, padx=(10, 0)
        )

        # Side
        ttk.Label(form_frame, text="Side:").grid(row=1, column=0, sticky=tk.W, pady=2)
        self.side_var = tk.StringVar(value="BUY")
        side_combo = ttk.Combobox(form_frame, textvariable=self.side_var, values=["BUY", "SELL"], width=12, state="readonly")
        side_combo.grid(row=1, column=1, sticky=tk.W, pady=2, padx=(10, 0))

        # Order Type
        ttk.Label(form_frame, text="Order Type:").grid(row=2, column=0, sticky=tk.W, pady=2)
        self.order_type_var = tk.StringVar(value="MARKET")
        type_combo = ttk.Combobox(form_frame, textvariable=self.order_type_var, values=["MARKET", "LIMIT", "STOP-LIMIT"], width=12, state="readonly")
        type_combo.grid(row=2, column=1, sticky=tk.W, pady=2, padx=(10, 0))
        type_combo.bind("<<ComboboxSelected>>", self._on_order_type_change)

        # Quantity
        ttk.Label(form_frame, text="Quantity:").grid(row=3, column=0, sticky=tk.W, pady=2)
        self.quantity_var = tk.StringVar(value="0.002")
        ttk.Entry(form_frame, textvariable=self.quantity_var, width=15).grid(row=3, column=1, sticky=tk.W, pady=2, padx=(10, 0))

        # Price (for LIMIT and STOP-LIMIT)
        self.price_label_widget = ttk.Label(form_frame, text="Limit Price:")
        self.price_label_widget.grid(row=4, column=0, sticky=tk.W, pady=2)
        self.price_var = tk.StringVar(value="")
        self.price_entry = ttk.Entry(form_frame, textvariable=self.price_var, width=15)
        self.price_entry.grid(row=4, column=1, sticky=tk.W, pady=2, padx=(10, 0))

        # Stop Price (for STOP-LIMIT)
        self.stop_price_label_widget = ttk.Label(form_frame, text="Stop Price:")
        self.stop_price_label_widget.grid(row=5, column=0, sticky=tk.W, pady=2)
        self.stop_price_var = tk.StringVar(value="")
        self.stop_price_entry = ttk.Entry(form_frame, textvariable=self.stop_price_var, width=15)
        self.stop_price_entry.grid(row=5, column=1, sticky=tk.W, pady=2, padx=(10, 0))

        self._update_price_fields_visibility()

        # Validation warnings frame
        self.warnings_frame = ttk.LabelFrame(form_frame, text="Validation Status", padding="5")
        self.warnings_frame.grid(row=6, column=0, columnspan=3, sticky=tk.EW, pady=(10, 0))
        
        self.warnings_label = ttk.Label(self.warnings_frame, text="Enter order details to see validation status...", foreground="gray", wraplength=400)
        self.warnings_label.pack(anchor=tk.W)

        # Place Order button
        self.place_btn = ttk.Button(form_frame, text="Place Order", command=self._place_order)
        self.place_btn.grid(row=7, column=1, sticky=tk.W, pady=(15, 0), padx=(10, 0))
        
        # Bind validation triggers
        self.quantity_var.trace('w', lambda *args: self._validate_order())
        self.price_var.trace('w', lambda *args: self._validate_order())
        self.stop_price_var.trace('w', lambda *args: self._validate_order())
        self.side_var.trace('w', lambda *args: self._validate_order())
        self.order_type_var.trace('w', lambda *args: self._validate_order())
        self.symbol_var.trace('w', lambda *args: self._validate_order())

        # Output log
        log_frame = ttk.LabelFrame(main, text="Order Response", padding="5")
        log_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 10))

        self.log_text = scrolledtext.ScrolledText(log_frame, height=12, width=55, state=tk.DISABLED, wrap=tk.WORD)
        self.log_text.pack(fill=tk.BOTH, expand=True)

    def _on_order_type_change(self, event=None):
        """Show/hide price fields based on order type."""
        self._update_price_fields_visibility()
        self._validate_order()

    def _update_price_fields_visibility(self):
        """Update visibility of price and stop price fields."""
        order_type = self.order_type_var.get()
        if order_type == "MARKET":
            self.price_label_widget.grid_remove()
            self.price_entry.grid_remove()
            self.stop_price_label_widget.grid_remove()
            self.stop_price_entry.grid_remove()
        elif order_type == "LIMIT":
            self.price_label_widget.grid(row=4, column=0, sticky=tk.W, pady=2)
            self.price_entry.grid(row=4, column=1, sticky=tk.W, pady=2, padx=(10, 0))
            self.stop_price_label_widget.grid_remove()
            self.stop_price_entry.grid_remove()
        else:  # STOP-LIMIT
            self.price_label_widget.grid(row=4, column=0, sticky=tk.W, pady=2)
            self.price_entry.grid(row=4, column=1, sticky=tk.W, pady=2, padx=(10, 0))
            self.stop_price_label_widget.grid(row=5, column=0, sticky=tk.W, pady=2)
            self.stop_price_entry.grid(row=5, column=1, sticky=tk.W, pady=2, padx=(10, 0))

    def _connect(self):
        """Connect to API using credentials from environment."""
        api_key = os.getenv("BINANCE_API_KEY")
        api_secret = os.getenv("BINANCE_API_SECRET")

        if not api_key or not api_secret:
            self._set_status("Error: Set BINANCE_API_KEY and BINANCE_API_SECRET in .env", error=True)
            self._log("API credentials not found. Create .env file with BINANCE_API_KEY and BINANCE_API_SECRET.")
            self._log("The GUI will still open, but you need credentials to place orders.")
            return

        try:
            self.client = BinanceFuturesClient(api_key, api_secret)
            self.order_manager = OrderManager(self.client)
            self._set_status("Connected to Binance Futures Testnet")
            # Try to refresh market data, but don't fail if it doesn't work
            try:
                self._refresh_market_data()
            except Exception as e:
                self._log(f"Could not fetch initial market data: {e}")
        except Exception as e:
            self._set_status(f"Connection failed: {e}", error=True)
            self._log(f"Connection error: {e}")
            self._log("The GUI is still functional. Check your credentials and try refreshing.")

    def _refresh_market_data(self):
        """Fetch and display current price and balance."""
        if not self.client:
            return

        symbol = self.symbol_var.get().strip().upper() or "BTCUSDT"
        self.symbol_var.set(symbol)

        try:
            price = self.client.get_ticker_price(symbol)
            balance = self.client.get_account_balance()

            if price:
                self.price_label.config(text=f"Current {symbol} Price: ${price:,.2f}")
                self._current_price = price
            else:
                self.price_label.config(text=f"Price: Could not fetch")
                self._current_price = None

            if balance is not None:
                self.balance_label.config(text=f"Available Balance: ${balance:,.2f}")
                self._account_balance = balance
            else:
                self.balance_label.config(text="Balance: Could not fetch")
                self._account_balance = None
            
            # Trigger validation after fetching data
            self._validate_order()
        except Exception as e:
            self._log(f"Could not fetch market data: {e}")
            self._current_price = None
            self._account_balance = None

    def _set_status(self, text: str, error: bool = False):
        """Update status label."""
        self.status_label.config(text=f"Status: {text}", foreground="red" if error else "gray")

    def _log(self, message: str):
        """Append message to log area."""
        self.log_text.config(state=tk.NORMAL)
        self.log_text.insert(tk.END, message + "\n")
        self.log_text.see(tk.END)
        self.log_text.config(state=tk.DISABLED)

    def _validate_order(self):
        """Real-time validation of order parameters."""
        warnings = []
        success_messages = []
        
        try:
            symbol = self.symbol_var.get().strip().upper() or "BTCUSDT"
            side = self.side_var.get()
            order_type = self.order_type_var.get()
            quantity_str = self.quantity_var.get().strip()
            price_str = self.price_var.get().strip() or None
            stop_price_str = self.stop_price_var.get().strip() or None
            
            if not quantity_str:
                self.warnings_label.config(text="Enter quantity to validate order...", foreground="gray")
                return
            
            # Parse values
            try:
                qty_val = float(quantity_str)
            except ValueError:
                self.warnings_label.config(text="⚠ Invalid quantity format", foreground="red")
                return
            
            # Calculate notional value
            if order_type == "MARKET":
                if self._current_price:
                    notional = qty_val * self._current_price
                    price_for_notional = self._current_price
                else:
                    self.warnings_label.config(text="⚠ Fetch market data to validate", foreground="orange")
                    return
            elif order_type in ["LIMIT", "STOP-LIMIT"]:
                if not price_str:
                    self.warnings_label.config(text="⚠ Limit price required for LIMIT/STOP-LIMIT orders", foreground="red")
                    return
                try:
                    price_val = float(price_str)
                    notional = qty_val * price_val
                    price_for_notional = price_val
                except ValueError:
                    self.warnings_label.config(text="⚠ Invalid price format", foreground="red")
                    return
            else:
                return
            
            # Check notional value
            if notional < 100:
                warnings.append(f"⚠ Notional value (${notional:,.2f}) below minimum (100 USDT)")
                if self._current_price:
                    min_qty = 100 / price_for_notional
                    warnings.append(f"   Minimum quantity: ~{min_qty:.6f}")
            else:
                success_messages.append(f"✓ Notional: ${notional:,.2f} USDT (meets minimum)")
            
            # Check balance for BUY orders
            if side == "BUY" and self._account_balance is not None:
                if notional > self._account_balance:
                    warnings.append(f"⚠ Order value (${notional:,.2f}) exceeds balance (${self._account_balance:,.2f})")
                    max_qty = self._account_balance / price_for_notional
                    warnings.append(f"   Maximum quantity: ~{max_qty:.6f}")
                else:
                    remaining = self._account_balance - notional
                    success_messages.append(f"✓ Sufficient balance (remaining: ${remaining:,.2f})")
            
            # Check price constraints for LIMIT orders
            if order_type == "LIMIT" and self._current_price and price_str:
                try:
                    price_val = float(price_str)
                    if side == "BUY":
                        if price_val > self._current_price:
                            warnings.append(f"⚠ Limit price (${price_val:,.2f}) > current (${self._current_price:,.2f})")
                            warnings.append("   BUY limit must be ≤ current price")
                        else:
                            success_messages.append("✓ Price constraint OK")
                    else:  # SELL
                        if price_val < self._current_price:
                            warnings.append(f"⚠ Limit price (${price_val:,.2f}) < current (${self._current_price:,.2f})")
                            warnings.append("   SELL limit must be ≥ current price")
                        else:
                            success_messages.append("✓ Price constraint OK")
                except ValueError:
                    pass
            
            # Check STOP-LIMIT constraints
            if order_type == "STOP-LIMIT" and price_str and stop_price_str and self._current_price:
                try:
                    price_val = float(price_str)
                    stop_val = float(stop_price_str)
                    
                    # Check stop vs current price
                    if side == "BUY":
                        if stop_val < self._current_price:
                            warnings.append(f"⚠ Stop price (${stop_val:,.2f}) < current (${self._current_price:,.2f})")
                            warnings.append("   BUY stop must be ≥ current price")
                        if stop_val < price_val:
                            warnings.append("⚠ Stop price < limit price (should be ≥)")
                    else:  # SELL
                        if stop_val > self._current_price:
                            warnings.append(f"⚠ Stop price (${stop_val:,.2f}) > current (${self._current_price:,.2f})")
                            warnings.append("   SELL stop must be ≤ current price")
                        if stop_val > price_val:
                            warnings.append("⚠ Stop price > limit price (should be ≤)")
                    
                    if not any("Stop price" in w for w in warnings):
                        success_messages.append("✓ Stop price constraints OK")
                except ValueError:
                    pass
            
            # Update warnings display
            if warnings:
                warning_text = "\n".join(warnings)
                self.warnings_label.config(text=warning_text, foreground="red")
                self.place_btn.config(state=tk.DISABLED)
            elif success_messages:
                success_text = "\n".join(success_messages)
                self.warnings_label.config(text=success_text, foreground="green")
                self.place_btn.config(state=tk.NORMAL)
            else:
                self.warnings_label.config(text="Enter order details to validate...", foreground="gray")
                self.place_btn.config(state=tk.NORMAL)
                
        except Exception as e:
            self.warnings_label.config(text=f"Validation error: {e}", foreground="red")
            logger.exception("Error in validation")

    def _place_order(self):
        """Place the order (runs in main thread - quick operations)."""
        if not self.order_manager:
            messagebox.showerror("Error", "Not connected. Check API credentials.")
            return

        symbol = self.symbol_var.get().strip().upper()
        side = self.side_var.get()
        order_type = self.order_type_var.get()
        quantity = self.quantity_var.get().strip()
        price = self.price_var.get().strip() or None
        stop_price = self.stop_price_var.get().strip() or None

        # Final validation before placing
        try:
            validate_order_inputs(symbol, side, order_type, quantity, price, stop_price)
        except ValidationError as e:
            messagebox.showerror("Validation Error", str(e))
            self._log(f"Validation Error: {e}")
            return
        
        # Check warnings one more time
        warnings_text = self.warnings_label.cget("text")
        if warnings_text and "⚠" in warnings_text and "Order value" in warnings_text:
            if not messagebox.askyesno("Warning", 
                    "Your order exceeds available balance. Do you want to proceed anyway?"):
                return

        self.place_btn.config(state=tk.DISABLED, text="Placing...")
        self.root.update()

        def _do_place():
            try:
                response = self.order_manager.place_order(
                    symbol=symbol,
                    side=side,
                    order_type=order_type,
                    quantity=quantity,
                    price=price,
                    stop_price=stop_price
                )
                formatted = self.order_manager.format_order_response(response)
                # Use a proper callback function instead of lambda
                def on_success():
                    self._on_order_success(formatted, response)
                self.root.after(0, on_success)
            except Exception as e:
                error_msg = str(e)
                logger.exception("Error placing order in thread")
                # Use a proper callback function instead of lambda
                def on_error():
                    self._on_order_error(error_msg)
                self.root.after(0, on_error)

        import threading
        thread = threading.Thread(target=_do_place, daemon=True)
        thread.start()
        
        # Add a timeout safeguard to reset button if thread hangs (30 seconds max)
        timeout_count = [0]
        def check_thread():
            timeout_count[0] += 1
            if thread.is_alive():
                if timeout_count[0] < 30:  # 30 second timeout
                    self.root.after(1000, check_thread)
                else:
                    # Timeout - reset button
                    self.place_btn.config(state=tk.NORMAL, text="Place Order")
                    self._log("⚠ Order placement timed out after 30 seconds")
                    messagebox.showerror("Timeout", "Order placement timed out. Please check your connection and try again.")
            # If thread finished but button still says "Placing...", reset it
            elif self.place_btn.cget("text") == "Placing...":
                self.place_btn.config(state=tk.NORMAL, text="Place Order")
                self._log("⚠ Order placement completed but callback may have failed")
        self.root.after(1000, check_thread)

    def _on_order_success(self, formatted: str, response: dict):
        """Handle successful order placement."""
        try:
            self.place_btn.config(state=tk.NORMAL, text="Place Order")
            self._log("=" * 50)
            self._log(formatted)
            status = response.get("status", "").upper()
            if status in ["NEW", "FILLED", "PARTIALLY_FILLED"]:
                messagebox.showinfo("Success", "Order placed successfully!")
            else:
                messagebox.showinfo("Order Placed", f"Order status: {status}")
            self._refresh_market_data()
        except Exception as e:
            logger.exception("Error in _on_order_success callback")
            # Fallback: at least reset the button
            try:
                self.place_btn.config(state=tk.NORMAL, text="Place Order")
                self._log(f"Error displaying success: {e}")
            except:
                pass

    def _on_order_error(self, error_msg: str):
        """Handle order placement error."""
        try:
            self.place_btn.config(state=tk.NORMAL, text="Place Order")
            messagebox.showerror("Order Error", error_msg)
            self._log(f"Error: {error_msg}")
        except Exception as e:
            logger.exception("Error in _on_order_error callback")
            # Fallback: at least reset the button
            try:
                self.place_btn.config(state=tk.NORMAL, text="Place Order")
            except:
                pass

    def run(self):
        """Start the GUI main loop."""
        self.root.mainloop()


def main():
    """Entry point for GUI."""
    try:
        app = TradingBotGUI()
        app.run()
    except Exception as e:
        print(f"Error starting GUI: {e}")
        import traceback
        traceback.print_exc()
        input("Press Enter to exit...")


if __name__ == "__main__":
    main()
