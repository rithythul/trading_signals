# Bitriel Trading Signals System

An advanced Python-based trading signal generation system powered by the **Bitriel Market Psychology Engine** for detecting emotional shifts in markets. Provides real-time buy/sell/hold signals with Telegram notifications across 13 assets in 3 categories.

## Key Features

- **Bitriel Market Psychology Engine**: Detects fear-to-greed and greed-to-fear transitions
- **13 Assets Monitored**: 9 Cryptocurrencies, 3 ETFs, 1 Stock
- **Smart Telegram Bot**: Interactive commands with formatted reports
- **Automated Trading Signals**: Buy, Sell, and Hold recommendations
- **Advanced Risk Management**: Asset-class optimized trailing stops
- **Docker Deployment**: Production-ready containerized services
- **Multiple Report Types**: Daily, Compact, and Market Overview
- **Easy Management**: Simple `run_trading.sh` script for all operations

## Project Structure

```
trading_signals/        # Core trading application
config/                # Configuration files  
deployment/            # Docker & deployment files
scripts/               # Standalone scripts
utilities/             # Helper tools
tests/                 # Test suite
docs/                  # Documentation
data/                  # Runtime data & logs
```

## Quick Start

### Prerequisites

- Docker and Docker Compose (recommended)
- OR Python 3.11+ with pip
- Telegram Bot Token and Chat ID

### Option 1: Docker Deployment (Recommended)

1. **Clone the repository**:
   ```bash
   git clone <repository-url>
   cd trading_signals
   ```

2. **Configure environment**:
   ```bash
   cp .env.example .env
   # Edit .env with your Telegram credentials
   ```

3. **Build and run**:
   ```bash
   # Build the Docker image
   docker-compose build

   # Run once (test)
   docker-compose --profile oneshot up trading-signals-oneshot

   # Run as continuous service (hourly updates)
   docker-compose up -d trading-signals

   # View logs
   docker-compose logs -f trading-signals
   ```

### Option 2: Local Installation

1. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

2. **Set environment variables**:
   ```bash
   export TELEGRAM_BOT_TOKEN="your_bot_token"
   export TELEGRAM_CHAT_ID="your_chat_id"
   ```

3. **Run the application**:
   ```bash
   python -m trading_signals
   ```

## Telegram Bot Setup

### Creating a Telegram Bot

1. **Open Telegram** and search for `@BotFather`

2. **Create a new bot**:
   - Send `/newbot` to BotFather
   - Choose a name for your bot (e.g., "My Trading Signals")
   - Choose a username (must end with 'bot', e.g., `my_trading_signals_bot`)
   - Save the token you receive (looks like: `1234567890:ABCdefGHIjklMNOpqrsTUVwxyz`)

3. **Configure bot settings** (optional):
   - Send `/mybots` to BotFather
   - Select your bot
   - Edit bot settings as needed

### Getting Your Chat ID

#### Method 1: Using the Bot (Easiest)

1. **Start your bot**:
   - Find your bot in Telegram (search for the username you created)
   - Click "Start" or send `/start`

2. **Get your Chat ID**:
   - Send any message to your bot
   - Open this URL in your browser (replace YOUR_BOT_TOKEN):
     ```
     https://api.telegram.org/botYOUR_BOT_TOKEN/getUpdates
     ```
   - Look for `"chat":{"id":` in the response
   - Your chat ID is the number after `"id":` (can be negative for groups)

#### Method 2: Using IDBot

1. Search for `@userinfobot` in Telegram
2. Send `/start` to the bot
3. The bot will reply with your user ID (this is your chat ID)

#### Method 3: For Group Chats

1. Add your bot to the group
2. Send a message in the group
3. Use the getUpdates URL method above
4. The chat ID will be negative for groups (e.g., `-1001234567890`)

### Testing Your Setup

```bash
# Test Telegram connection
python -m trading_signals --test-telegram

# Should receive a test message in Telegram
```

## Usage Guide

### Basic Commands

```bash
# Generate signals for all configured symbols
python -m trading_signals

# Test mode (console output only, no Telegram)
python -m trading_signals --test

# Analyze specific symbol
python -m trading_signals --symbol BTC-USD

# Check position status
python -m trading_signals --status SPY

# Send daily report
python -m trading_signals --daily-report

# Market overview
python -m trading_signals --market-overview

# Add symbols to watchlist
python -m trading_signals --watchlist "AAPL,MSFT,GOOGL"
```

### Docker Commands

```bash
# One-time analysis
docker-compose --profile oneshot up trading-signals-oneshot

# Continuous monitoring (hourly)
docker-compose up -d trading-signals

# Daily reporter service (9 AM and 9 PM)
docker-compose --profile reporter up -d trading-signals-reporter

# Stop all services
docker-compose down

# View logs
docker-compose logs -f [service-name]

# Run in test mode
docker-compose run --rm trading-signals-oneshot python -m trading_signals --test
```

## Configuration

### Symbol Configuration

Edit `config/config.yaml` to customize monitored assets:

```yaml
symbols:
  BTC-USD:
    name: "Bitcoin"
    trailing_stop_percent: 0.85  # 15% stop loss
  SPY:
    name: "S&P 500 ETF"
    trailing_stop_percent: 0.94  # 6% stop loss
```

### Market Psychology Engine

Configure signal generation parameters:

```yaml
psychology_engine:
  profit_target_percent: 0.15  # Target 15% profit
  volume_factor: 1.5           # Panic volume threshold
  wick_percent: 0.4            # Absorption wick threshold
```

### Environment Variables

Key configuration via `.env` file:

```bash
# Required
TELEGRAM_BOT_TOKEN=your_bot_token
TELEGRAM_CHAT_ID=your_chat_id

# Optional
TEST_MODE=false
LOG_LEVEL=INFO
UPDATE_INTERVAL=3600  # seconds between runs
```

## Signal Types

### 1. BUY Signals
- Generated when Market Psychology Engine detects fear-to-greed transition
- Requires: Panic volume, absorption wick, and price confirmation
- Action: Consider entering a position

### 2. SELL Signals
- Generated when profitable position shows weakness
- Requires: 15% minimum profit and market structure break
- Action: Consider exiting position

### 3. HOLD Signals
- Active positions not meeting exit criteria
- Monitoring symbols without entry signals
- No immediate action required

## Architecture

```
trading_signals/
├── config/           # Configuration files
├── data/            # Persistent state storage
├── trading_signals/
│   ├── signals/     # Market Psychology Engine
│   ├── data/        # Yahoo Finance integration
│   ├── notifications/ # Telegram bot
│   └── state/       # Position tracking
├── docker-compose.yml
└── Dockerfile
```

## Deployment Options

### 1. Local Cron Job

```bash
# Add to crontab for hourly execution (weekdays only)
0 * * * 1-5 cd /path/to/trading_signals && python -m trading_signals

# Every 4 hours, 24/7 (for crypto)
0 */4 * * * cd /path/to/trading_signals && python -m trading_signals
```

### 2. Docker Service

Continuous monitoring with automatic restarts:

```bash
# Start service
docker-compose up -d trading-signals

# Auto-starts on system boot if Docker is configured to start on boot
```

### 3. Cloud Deployment

Deploy to any Docker-compatible platform:
- AWS ECS/Fargate
- Google Cloud Run
- Azure Container Instances
- DigitalOcean App Platform

## Monitoring

### Health Checks

The Docker container includes health checks:
```bash
# Check service health
docker-compose ps

# Manual health check
docker exec trading-signals python -m trading_signals --config-test
```

### Logs

```bash
# View logs
docker-compose logs -f trading-signals

# Local logs
tail -f logs/multi_symbol_signals.log
```

## Troubleshooting

### Common Issues

1. **Telegram not receiving messages**:
   - Verify bot token and chat ID
   - Test with: `python -m trading_signals --test-telegram`
   - Check TEST_MODE is set to false

2. **No data for symbol**:
   - Verify symbol format (use Yahoo Finance format)
   - Check internet connectivity
   - Try with known symbol: `python -m trading_signals --symbol SPY`

3. **Docker permission issues**:
   ```bash
   # Fix data directory permissions
   sudo chown -R $USER:$USER ./data ./logs
   ```

4. **Missing dependencies**:
   ```bash
   pip install --upgrade -r requirements.txt
   ```

## Security Best Practices

1. **Never commit `.env` file** - Use `.env.example` as template
2. **Secure your Telegram bot** - Set bot privacy settings in BotFather
3. **Use read-only mounts** for config in Docker
4. **Regularly update dependencies**
5. **Monitor logs for anomalies**

## Contributing

1. Fork the repository
2. Create feature branch
3. Make changes and test
4. Submit pull request

## License

MIT License - See LICENSE file for details

## Support

For issues, questions, or suggestions:
- Open an issue on GitHub
- Check existing documentation
- Review logs for error details

## Asset Coverage

### Cryptocurrencies (24/7)
- BTC-USD (Bitcoin)
- ETH-USD (Ethereum)
- SOL-USD (Solana)
- BNB-USD (Binance Coin)
- DOT-USD (Polkadot)
- SEI-USD (Sei Network)
- NEAR-USD (NEAR Protocol)
- MX-USD (MX Token)
- LDO-USD (Lido DAO)

### ETFs
- SPY (S&P 500 ETF)
- GLD (Gold ETF)
- AGQ (Silver ETF)

### Stocks
- CDE (Coeur Mining Inc)

## Disclaimer

This software is for educational purposes only. Trading involves risk of loss. Always do your own research and consider consulting with a financial advisor before making investment decisions.

---
*⚡ Powered by Bitriel Market Psychology Engine*