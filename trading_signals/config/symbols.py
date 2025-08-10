from typing import Dict
from .settings import get_settings, SymbolConfig


def get_symbols_config() -> Dict[str, SymbolConfig]:
    """Get the configured symbols and their settings."""
    settings = get_settings()
    return settings.symbols_config


def get_symbol_names() -> list[str]:
    """Get list of configured symbol tickers."""
    return list(get_symbols_config().keys())


def get_trailing_stop_percent(symbol: str) -> float:
    """Get trailing stop percentage for a specific symbol."""
    symbols = get_symbols_config()
    if symbol not in symbols:
        raise ValueError(f"Symbol {symbol} not found in configuration")
    return symbols[symbol].trailing_stop_percent