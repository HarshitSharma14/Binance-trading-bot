"""Order placement logic."""

import logging
from typing import Dict, Optional

from .client import BinanceFuturesClient
from .validators import ValidationError, validate_order_inputs


logger = logging.getLogger("trading_bot")


class OrderManager:
    """Manages order placement operations."""
    
    def __init__(self, client: BinanceFuturesClient):
        """
        Initialize OrderManager.
        
        Args:
            client: Binance Futures client instance
        """
        self.client = client
    
    def place_order(
        self,
        symbol: str,
        side: str,
        order_type: str,
        quantity: str,
        price: Optional[str] = None,
        stop_price: Optional[str] = None
    ) -> Dict:
        """
        Place an order on Binance Futures Testnet.
        
        Args:
            symbol: Trading symbol (e.g., BTCUSDT)
            side: Order side (BUY/SELL)
            order_type: Order type (MARKET/LIMIT/STOP-LIMIT)
            quantity: Order quantity as string
            price: Order price as string (required for LIMIT and STOP-LIMIT orders)
            stop_price: Stop price as string (required for STOP-LIMIT orders)
            
        Returns:
            Order response dictionary
            
        Raises:
            ValidationError: If input validation fails
            ValueError: If API call fails
            requests.RequestException: If network error occurs
        """
        try:
            # Validate inputs
            (
                validated_symbol,
                validated_side,
                validated_order_type,
                validated_quantity,
                validated_price,
                validated_stop_price
            ) = validate_order_inputs(symbol, side, order_type, quantity, price, stop_price)
            
            logger.info(
                f"Order request: {validated_symbol} {validated_side} "
                f"{validated_order_type} Qty: {validated_quantity}"
                + (f" Price: {validated_price}" if validated_price else "")
                + (f" Stop Price: {validated_stop_price}" if validated_stop_price else "")
            )
            
            # Place order based on type
            if validated_order_type == "MARKET":
                response = self.client.place_market_order(
                    validated_symbol,
                    validated_side,
                    validated_quantity
                )
            elif validated_order_type == "LIMIT":
                response = self.client.place_limit_order(
                    validated_symbol,
                    validated_side,
                    validated_quantity,
                    validated_price
                )
            elif validated_order_type == "STOP-LIMIT":
                response = self.client.place_stop_limit_order(
                    validated_symbol,
                    validated_side,
                    validated_quantity,
                    validated_price,
                    validated_stop_price
                )
            else:
                raise ValueError(f"Unsupported order type: {validated_order_type}")
            
            logger.info(f"Order placed successfully: {response.get('orderId')}")
            return response
            
        except ValidationError as e:
            logger.error(f"Validation error: {e}")
            raise
        except Exception as e:
            logger.error(f"Error placing order: {e}")
            raise
    
    def format_order_response(self, response: Dict) -> str:
        """
        Format order response for display.
        
        Args:
            response: Order response dictionary from API
            
        Returns:
            Formatted string
        """
        lines = [
            "=" * 60,
            "ORDER RESPONSE",
            "=" * 60,
            f"Order ID: {response.get('orderId', 'N/A')}",
            f"Symbol: {response.get('symbol', 'N/A')}",
            f"Side: {response.get('side', 'N/A')}",
            f"Type: {response.get('type', 'N/A')}",
            f"Status: {response.get('status', 'N/A')}",
            f"Quantity: {response.get('origQty', 'N/A')}",
            f"Executed Quantity: {response.get('executedQty', '0')}",
        ]
        
        if response.get('price'):
            lines.append(f"Price: {response.get('price', 'N/A')}")
        
        if response.get('stopPrice'):
            lines.append(f"Stop Price: {response.get('stopPrice', 'N/A')}")
        
        if response.get('avgPrice'):
            lines.append(f"Average Price: {response.get('avgPrice', 'N/A')}")
        
        if response.get('updateTime'):
            lines.append(f"Update Time: {response.get('updateTime', 'N/A')}")
        
        lines.append("=" * 60)
        
        return "\n".join(lines)
