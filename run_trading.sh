#!/bin/bash
# Wrapper script to run trading signals with proper configuration

# Load environment variables
source .env

# Function to run trading signals
run_signals() {
    docker run --rm \
        -e TELEGRAM_BOT_TOKEN="$TELEGRAM_BOT_TOKEN" \
        -e TELEGRAM_CHAT_ID="$TELEGRAM_CHAT_ID" \
        -e LOG_LEVEL="${LOG_LEVEL:-INFO}" \
        -e TEST_MODE="${TEST_MODE:-false}" \
        -v "$(pwd)/config/config.yaml:/app/config/config.yaml:ro" \
        trading-signals:latest \
        python -m trading_signals "$@"
}

# Parse command
case "$1" in
    "test")
        echo "🧪 Running in test mode..."
        run_signals --test
        ;;
    "telegram-test")
        echo "📱 Testing Telegram connection..."
        run_signals --test-telegram
        ;;
    "daily")
        echo "📊 Sending daily report..."
        run_signals --daily-report
        ;;
    "compact")
        echo "📈 Sending compact report..."
        run_signals --compact-report
        ;;
    "status")
        if [ -z "$2" ]; then
            echo "❌ Please provide a symbol. Example: ./run_trading.sh status SPY"
            exit 1
        fi
        echo "🔍 Checking status for $2..."
        run_signals --status "$2"
        ;;
    "symbol")
        if [ -z "$2" ]; then
            echo "❌ Please provide a symbol. Example: ./run_trading.sh symbol BTC-USD"
            exit 1
        fi
        echo "📊 Analyzing $2..."
        run_signals --symbol "$2"
        ;;
    "overview")
        echo "🌍 Generating market overview..."
        run_signals --market-overview
        ;;
    "watchlist")
        if [ -z "$2" ]; then
            echo "❌ Please provide symbols. Example: ./run_trading.sh watchlist AAPL,MSFT,GOOGL"
            exit 1
        fi
        echo "👁 Adding to watchlist: $2"
        run_signals --watchlist "$2"
        ;;
    "help")
        echo "Trading Signals Runner"
        echo "====================="
        echo ""
        echo "Usage: ./run_trading.sh [command] [options]"
        echo ""
        echo "Commands:"
        echo "  (no command)     - Run full signal analysis"
        echo "  test            - Run in test mode (no Telegram)"
        echo "  telegram-test   - Test Telegram connection"
        echo "  daily           - Send daily report"
        echo "  compact         - Send compact report"
        echo "  status SYMBOL   - Check status for specific symbol"
        echo "  symbol SYMBOL   - Analyze specific symbol"
        echo "  overview        - Show market overview"
        echo "  watchlist LIST  - Add symbols to watchlist"
        echo "  help            - Show this help message"
        echo ""
        echo "Examples:"
        echo "  ./run_trading.sh"
        echo "  ./run_trading.sh test"
        echo "  ./run_trading.sh symbol BTC-USD"
        echo "  ./run_trading.sh status SPY"
        echo "  ./run_trading.sh watchlist AAPL,MSFT,GOOGL"
        ;;
    *)
        echo "📊 Running full signal analysis..."
        run_signals
        ;;
esac