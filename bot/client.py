"""Binance Futures Testnet API client."""

import hmac
import hashlib
import time
import logging
from typing import Dict, Optional
from urllib.parse import urlencode

import requests


logger = logging.getLogger("trading_bot")


class BinanceFuturesClient:
    """Client for interacting with Binance Futures Testnet API."""
    
    BASE_URL = "https://testnet.binancefuture.com"
    
    def __init__(self, api_key: str, api_secret: str):
        """
        Initialize Binance Futures client.
        
        Args:
            api_key: Binance API key
            api_secret: Binance API secret
        """
        self.api_key = api_key
        self.api_secret = api_secret
        self.session = requests.Session()
        self.session.headers.update({
            "X-MBX-APIKEY": self.api_key,
            "Content-Type": "application/json"
        })
    
    def _generate_signature(self, params: Dict) -> str:
        """
        Generate HMAC SHA256 signature for authenticated requests.
        
        Args:
            params: Request parameters
            
        Returns:
            Signature string
        """
        query_string = urlencode(params)
        signature = hmac.new(
            self.api_secret.encode("utf-8"),
            query_string.encode("utf-8"),
            hashlib.sha256
        ).hexdigest()
        return signature
    
    def _request(
        self,
        method: str,
        endpoint: str,
        params: Optional[Dict] = None,
        signed: bool = False
    ) -> Dict:
        """
        Make HTTP request to Binance API.
        
        Args:
            method: HTTP method (GET, POST, etc.)
            endpoint: API endpoint
            params: Request parameters
            signed: Whether to sign the request
            
        Returns:
            API response as dictionary
            
        Raises:
            requests.RequestException: For network/HTTP errors
            ValueError: For API errors
        """
        if params is None:
            params = {}
        
        url = f"{self.BASE_URL}{endpoint}"
        
        # Add timestamp for signed requests
        if signed:
            params["timestamp"] = int(time.time() * 1000)
            params["signature"] = self._generate_signature(params)
        
        try:
            logger.debug(f"Making {method} request to {endpoint}")
            logger.debug(f"Parameters: {params}")
            
            if method.upper() == "GET":
                response = self.session.get(url, params=params, timeout=10)
            elif method.upper() == "POST":
                response = self.session.post(url, params=params, timeout=10)
            else:
                raise ValueError(f"Unsupported HTTP method: {method}")
            
            logger.debug(f"Response status: {response.status_code}")
            logger.debug(f"Response body: {response.text}")
            
            # Check for errors before raising
            if not response.ok:
                error_msg = f"HTTP {response.status_code}"
                try:
                    error_data = response.json()
                    # Binance API error format
                    if "msg" in error_data:
                        error_msg = error_data["msg"]
                    elif "message" in error_data:
                        error_msg = error_data["message"]
                    elif "code" in error_data:
                        error_msg = f"Code {error_data['code']}: {error_data.get('msg', 'Unknown error')}"
                except:
                    error_msg = response.text or f"HTTP {response.status_code}"
                
                logger.error(f"API error: {error_msg}")
                raise ValueError(f"API error: {error_msg}")
            
            return response.json()
            
        except ValueError:
            # Re-raise ValueError (API errors) as-is
            raise
        except requests.exceptions.Timeout:
            logger.error("Request timeout")
            raise requests.RequestException("Request timeout - please check your connection")
        except requests.exceptions.ConnectionError:
            logger.error("Connection error")
            raise requests.RequestException("Connection error - please check your internet connection")
        except requests.exceptions.RequestException as e:
            logger.error(f"Request error: {e}")
            raise requests.RequestException(f"Request failed: {e}")
    
    def get_exchange_info(self, symbol: str) -> Dict:
        """
        Get exchange information for a symbol.
        
        Args:
            symbol: Trading symbol
            
        Returns:
            Exchange information dictionary
        """
        endpoint = "/fapi/v1/exchangeInfo"
        params = {"symbol": symbol}
        return self._request("GET", endpoint, params)
    
    def get_ticker_price(self, symbol: str) -> Optional[float]:
        """
        Get current ticker price for a symbol.
        
        Args:
            symbol: Trading symbol
            
        Returns:
            Current price as float, or None if error
        """
        try:
            endpoint = "/fapi/v1/ticker/price"
            params = {"symbol": symbol}
            response = self._request("GET", endpoint, params)
            return float(response.get("price", 0))
        except Exception as e:
            logger.warning(f"Could not fetch ticker price: {e}")
            return None
    
    def get_account_balance(self) -> Optional[float]:
        """
        Get USDT balance from futures account.
        
        Returns:
            Available USDT balance as float, or None if error
        """
        try:
            endpoint = "/fapi/v2/balance"
            response = self._request("GET", endpoint, signed=True)
            
            # Find USDT balance
            for asset in response:
                if asset.get("asset") == "USDT":
                    return float(asset.get("availableBalance", 0))
            
            return None
        except Exception as e:
            logger.warning(f"Could not fetch account balance: {e}")
            return None
    
    def place_market_order(
        self,
        symbol: str,
        side: str,
        quantity: float
    ) -> Dict:
        """
        Place a market order.
        
        Args:
            symbol: Trading symbol
            side: Order side (BUY/SELL)
            quantity: Order quantity
            
        Returns:
            Order response dictionary
        """
        endpoint = "/fapi/v1/order"
        # Format quantity as string to avoid precision issues
        quantity_str = f"{quantity:.8f}".rstrip("0").rstrip(".")
        params = {
            "symbol": symbol,
            "side": side,
            "type": "MARKET",
            "quantity": quantity_str
        }
        
        logger.info(f"Placing MARKET order: {symbol} {side} {quantity_str}")
        return self._request("POST", endpoint, params, signed=True)
    
    def place_limit_order(
        self,
        symbol: str,
        side: str,
        quantity: float,
        price: float,
        time_in_force: str = "GTC"
    ) -> Dict:
        """
        Place a limit order.
        
        Args:
            symbol: Trading symbol
            side: Order side (BUY/SELL)
            quantity: Order quantity
            price: Order price
            time_in_force: Time in force (default: GTC - Good Till Cancel)
            
        Returns:
            Order response dictionary
        """
        endpoint = "/fapi/v1/order"
        # Format quantity and price as strings to avoid precision issues
        quantity_str = f"{quantity:.8f}".rstrip("0").rstrip(".")
        price_str = f"{price:.8f}".rstrip("0").rstrip(".")
        params = {
            "symbol": symbol,
            "side": side,
            "type": "LIMIT",
            "quantity": quantity_str,
            "price": price_str,
            "timeInForce": time_in_force
        }
        
        logger.info(f"Placing LIMIT order: {symbol} {side} {quantity_str} @ {price_str}")
        return self._request("POST", endpoint, params, signed=True)
    
    def place_stop_limit_order(
        self,
        symbol: str,
        side: str,
        quantity: float,
        price: float,
        stop_price: float,
        time_in_force: str = "GTC"
    ) -> Dict:
        """
        Place a stop-limit order.
        
        Args:
            symbol: Trading symbol
            side: Order side (BUY/SELL)
            quantity: Order quantity
            price: Limit price (execution price once stop is triggered)
            stop_price: Stop price (price at which stop order becomes active)
            time_in_force: Time in force (default: GTC - Good Till Cancel)
            
        Returns:
            Order response dictionary
        """
        endpoint = "/fapi/v1/order"
        # Format quantity and prices as strings to avoid precision issues
        quantity_str = f"{quantity:.8f}".rstrip("0").rstrip(".")
        price_str = f"{price:.8f}".rstrip("0").rstrip(".")
        stop_price_str = f"{stop_price:.8f}".rstrip("0").rstrip(".")
        params = {
            "symbol": symbol,
            "side": side,
            "type": "STOP",
            "quantity": quantity_str,
            "price": price_str,
            "stopPrice": stop_price_str,
            "timeInForce": time_in_force
        }
        
        logger.info(
            f"Placing STOP-LIMIT order: {symbol} {side} {quantity_str} "
            f"@ {price_str} (stop: {stop_price_str})"
        )
        return self._request("POST", endpoint, params, signed=True)
