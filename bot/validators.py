"""Input validation utilities."""

import re
from typing import Tuple


class ValidationError(Exception):
    """Custom exception for validation errors."""
    pass


def validate_symbol(symbol: str) -> str:
    """
    Validate trading symbol format.
    
    Args:
        symbol: Trading symbol (e.g., BTCUSDT)
        
    Returns:
        Uppercase symbol
        
    Raises:
        ValidationError: If symbol format is invalid
    """
    if not symbol:
        raise ValidationError("Symbol cannot be empty")
    
    symbol = symbol.upper().strip()
    
    # Basic validation: should be alphanumeric, typically ends with USDT
    if not re.match(r"^[A-Z0-9]+$", symbol):
        raise ValidationError(f"Invalid symbol format: {symbol}")
    
    if len(symbol) < 4:
        raise ValidationError(f"Symbol too short: {symbol}")
    
    return symbol


def validate_side(side: str) -> str:
    """
    Validate order side (BUY/SELL).
    
    Args:
        side: Order side
        
    Returns:
        Uppercase side
        
    Raises:
        ValidationError: If side is invalid
    """
    if not side:
        raise ValidationError("Side cannot be empty")
    
    side = side.upper().strip()
    
    if side not in ["BUY", "SELL"]:
        raise ValidationError(f"Invalid side: {side}. Must be BUY or SELL")
    
    return side


def validate_order_type(order_type: str) -> str:
    """
    Validate order type (MARKET/LIMIT/STOP-LIMIT).
    
    Args:
        order_type: Order type
        
    Returns:
        Uppercase order type
        
    Raises:
        ValidationError: If order type is invalid
    """
    if not order_type:
        raise ValidationError("Order type cannot be empty")
    
    order_type = order_type.upper().strip()
    
    # Handle variations
    if order_type in ["STOP-LIMIT", "STOPLIMIT", "STOP"]:
        order_type = "STOP-LIMIT"
    
    if order_type not in ["MARKET", "LIMIT", "STOP-LIMIT"]:
        raise ValidationError(
            f"Invalid order type: {order_type}. Must be MARKET, LIMIT, or STOP-LIMIT"
        )
    
    return order_type


def validate_quantity(quantity: str) -> float:
    """
    Validate and parse quantity.
    
    Args:
        quantity: Quantity as string
        
    Returns:
        Quantity as float
        
    Raises:
        ValidationError: If quantity is invalid
    """
    if not quantity:
        raise ValidationError("Quantity cannot be empty")
    
    try:
        qty = float(quantity)
        if qty <= 0:
            raise ValidationError(f"Quantity must be positive: {qty}")
        return qty
    except ValueError:
        raise ValidationError(f"Invalid quantity format: {quantity}")


def validate_price(price: str) -> float:
    """
    Validate and parse price.
    
    Args:
        price: Price as string
        
    Returns:
        Price as float
        
    Raises:
        ValidationError: If price is invalid
    """
    if not price:
        raise ValidationError("Price cannot be empty")
    
    try:
        p = float(price)
        if p <= 0:
            raise ValidationError(f"Price must be positive: {p}")
        return p
    except ValueError:
        raise ValidationError(f"Invalid price format: {price}")


def validate_stop_price(stop_price: str) -> float:
    """
    Validate and parse stop price.
    
    Args:
        stop_price: Stop price as string
        
    Returns:
        Stop price as float
        
    Raises:
        ValidationError: If stop price is invalid
    """
    if not stop_price:
        raise ValidationError("Stop price cannot be empty")
    
    try:
        sp = float(stop_price)
        if sp <= 0:
            raise ValidationError(f"Stop price must be positive: {sp}")
        return sp
    except ValueError:
        raise ValidationError(f"Invalid stop price format: {stop_price}")


def validate_order_inputs(
    symbol: str,
    side: str,
    order_type: str,
    quantity: str,
    price: str = None,
    stop_price: str = None
) -> Tuple[str, str, str, float, float, float]:
    """
    Validate all order inputs.
    
    Args:
        symbol: Trading symbol
        side: Order side (BUY/SELL)
        order_type: Order type (MARKET/LIMIT/STOP-LIMIT)
        quantity: Quantity as string
        price: Price as string (required for LIMIT and STOP-LIMIT orders)
        stop_price: Stop price as string (required for STOP-LIMIT orders)
        
    Returns:
        Tuple of validated inputs: (symbol, side, order_type, quantity, price, stop_price)
        
    Raises:
        ValidationError: If any input is invalid
    """
    validated_symbol = validate_symbol(symbol)
    validated_side = validate_side(side)
    validated_order_type = validate_order_type(order_type)
    validated_quantity = validate_quantity(quantity)
    
    validated_price = None
    validated_stop_price = None
    
    if validated_order_type in ["LIMIT", "STOP-LIMIT"]:
        if not price:
            raise ValidationError(f"Price is required for {validated_order_type} orders")
        validated_price = validate_price(price)
    
    if validated_order_type == "STOP-LIMIT":
        if not stop_price:
            raise ValidationError("Stop price is required for STOP-LIMIT orders")
        validated_stop_price = validate_stop_price(stop_price)
    
    return (
        validated_symbol,
        validated_side,
        validated_order_type,
        validated_quantity,
        validated_price,
        validated_stop_price
    )
