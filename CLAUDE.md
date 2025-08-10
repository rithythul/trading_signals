# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Development Commands

### Running the Trading System
```bash
# Full signal analysis (production)
python -m trading_signals

# Test mode (no Telegram notifications)
python -m trading_signals --test

# Test Telegram connection
python -m trading_signals --test-telegram

# Analyze specific symbol
python -m trading_signals --symbol BTC-USD

# Generate daily report
python -m trading_signals --daily-report

# Check symbol status
python -m trading_signals --status SPY
```

### Docker Operations
```bash
# Build container
docker-compose build

# Run one-shot analysis
docker-compose --profile oneshot up trading-signals-oneshot

# Run continuous service (hourly)
docker-compose up -d trading-signals

# Run daily reporter (7 AM and 9 PM)
docker-compose --profile reporter up -d trading-signals-reporter

# Start Ollama for AI analysis
docker-compose up -d ollama
```

### Testing
```bash
# Run all tests
python -m pytest tests/

# Run specific test module
python -m pytest tests/test_signals/test_psychology.py

# Run with verbose output
python -m pytest tests/ -v
```

### Linting and Code Quality
```bash
# Run type checking (if mypy is installed)
mypy trading_signals/

# Basic Python syntax check
python -m py_compile trading_signals/**/*.py
```

## Architecture Overview

### Core System: Pure Market Observation
This trading system operates in **pure observation mode** - it generates BUY/SELL/HOLD signals without maintaining position state. The system analyzes 13 assets (9 cryptocurrencies, 3 ETFs, 1 stock) using the Bitriel Market Psychology Engine.

### Key Components

#### 1. Bitriel Market Psychology Engine (`trading_signals/signals/psychology.py`)
- **Core Algorithm**: Detects Fear-to-Greed transitions (BUY signals) and Greed-to-Fear transitions (SELL signals)
- **Fear-to-Greed Detection**: Panic volume (1.5x average) + absorption wick (>40% of candle range) + price confirmation
- **Greed-to-Fear Detection**: Price decline + rejection wick + near recent highs
- **Time Horizon Classification**: Automatically classifies signals as Short-term (1-7 days), Medium-term (1-8 weeks), or Long-term (3-12 months) based on asset volatility and market conditions

#### 2. AI-Enhanced Analysis (`trading_signals/ai/llm_analyzer.py`)
- **Local LLM Integration**: Uses Ollama with Qwen2.5-coder:7b model for market insights
- **Structured Analysis**: Generates Market Sentiment, Trading Recommendations, and Risk & Timing analysis
- **Docker Integration**: Automatically detects Docker environment and connects to `trading-ollama:11434` service

#### 3. Signal Generation Pipeline (`trading_signals/signals/generator.py`)
- **Multi-Asset Processing**: Handles different data frequencies (crypto: 1h intervals, traditional: 1d intervals)
- **Yahoo Finance Integration**: Fetches real-time market data with automatic retry logic
- **Technical Indicators**: SMA20, volume analysis, momentum calculations

#### 4. Telegram Integration (`trading_signals/notifications/telegram.py`)
- **Smart Alert Filtering**: Only sends actionable BUY/SELL signals, ignores HOLD states
- **Professional Formatting**: Structured messages with clean hierarchy and proper spacing
- **Interactive Commands**: Supports `/status`, `/help`, `/portfolio`, `/performance`, `/explain [SYMBOL]`
- **AI Analysis Integration**: Embeds LLM insights directly in alert messages

### Signal Flow Architecture
```
Market Data (Yahoo Finance) 
    ↓
Psychology Engine Analysis (Fear/Greed Detection)
    ↓
Signal Classification (BUY/SELL/HOLD + Time Horizon)
    ↓
AI Enhancement (LLM Analysis)
    ↓
Telegram Notification (If Actionable)
```

### Configuration System
- **Asset Configuration**: `config/config.yaml` defines 13 monitored assets with individual trailing stop percentages
- **Psychology Parameters**: Volume factor (1.5x), wick percentage (40%), profit targets
- **Environment Variables**: Telegram credentials, log levels, test mode flags

### Data Models (`trading_signals/data/models.py`)
- **CandleData**: OHLCV data with wick calculation methods
- **MarketData**: Container with candles, SMA20, volume SMA20
- **TradingSignal**: Signal output with type, price, stop loss, reason, timestamp
- **SignalType Enum**: HOLD, ALERT (BUY/SELL are determined by reason text)

### State Management
- **Pure Observation**: No position tracking or state persistence
- **Signal Generation**: Stateless analysis based purely on market data
- **Cache-Free**: Each analysis is independent with no memory between runs

### Docker Services
- **trading-signals**: Main service (hourly analysis)
- **trading-signals-oneshot**: Single execution
- **trading-signals-reporter**: Daily reports at 7 AM and 9 PM
- **ollama**: Local LLM service for AI analysis

### Testing Strategy
- **Unit Tests**: Psychology engine logic testing with mocked market data
- **Integration Tests**: End-to-end signal generation workflows  
- **Mock Framework**: Uses unittest.mock for external dependencies (Yahoo Finance, Telegram)

### Error Handling Patterns
- **Graceful Degradation**: System continues without AI analysis if Ollama unavailable
- **Retry Logic**: 3-attempt retry for data fetching with exponential backoff
- **Safe Parsing**: Bounds checking and null protection throughout
- **Exception Specificity**: Catches specific exception types rather than broad Exception

### Production Considerations
- **24/7 Crypto Monitoring**: Handles different market hours for crypto vs traditional assets
- **Telegram Rate Limits**: Built-in retry logic for API calls
- **Log Rotation**: Configurable log file sizes and backup counts
- **Resource Management**: Docker memory limits and restart policies

## Important Notes

### When Working with Signals
- Always use `PYTHONPATH=. python -m trading_signals` to ensure proper module imports
- Test mode (`--test`) prevents actual Telegram notifications
- The system expects Telegram credentials in environment variables or `.env` file

### When Modifying the Psychology Engine
- Never break the core Fear-to-Greed / Greed-to-Fear detection logic
- Test changes with `python -m pytest tests/test_signals/test_psychology.py`
- Time horizon classification depends on asset volatility - preserve the logic in `_get_time_horizon()`

### When Updating Docker Configuration
- The Ollama service must be available for AI analysis to work
- Use `trading-ollama:11434` hostname within Docker network
- Fallback to `localhost:11434` for local development

### Environment Variables Required
```bash
TELEGRAM_BOT_TOKEN=your_bot_token_here
TELEGRAM_CHAT_ID=your_chat_id_here
LOG_LEVEL=INFO  # Optional, defaults to INFO
TEST_MODE=false  # Optional, defaults to false
```