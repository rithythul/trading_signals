from pathlib import Path


def ensure_data_path(data_path: str) -> Path:
    """Ensure the data directory exists and return Path object."""
    path = Path(data_path)
    path.mkdir(parents=True, exist_ok=True)
    return path


def calculate_profit_percent(entry_price: float, current_price: float) -> float:
    """Calculate profit percentage from entry price to current price."""
    if entry_price <= 0:
        return 0.0
    return (current_price - entry_price) / entry_price