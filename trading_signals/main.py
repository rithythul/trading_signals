#!/usr/bin/env python3
"""
Trading Signals - Main Application Entry Point

This module provides the main entry point for the trading signals system.
It orchestrates data fetching, signal generation, and notifications.
"""

import sys
import argparse
import logging
from typing import Optional

from .utils.logging import setup_logging, get_logger
from .config.settings import get_settings
from .signals.generator import SignalGenerator
from .notifications.telegram import TelegramNotifier
from .ai.llm_analyzer import LLMAnalyzer

logger = get_logger(__name__)


def main():
    """Main application entry point."""
    parser = argparse.ArgumentParser(description="Trading Signals Generator")
    parser.add_argument(
        "--test", 
        action="store_true", 
        help="Run in test mode (no Telegram notifications)"
    )
    parser.add_argument(
        "--symbol", 
        type=str, 
        help="Generate signal for specific symbol only"
    )
    parser.add_argument(
        "--status", 
        type=str, 
        help="Show status for specific symbol"
    )
    parser.add_argument(
        "--test-telegram", 
        action="store_true", 
        help="Test Telegram connection and send test message"
    )
    parser.add_argument(
        "--config-test", 
        action="store_true", 
        help="Test configuration loading"
    )
    parser.add_argument(
        "--daily-report",
        action="store_true",
        help="Send comprehensive daily report to Telegram"
    )
    parser.add_argument(
        "--compact-report",
        action="store_true", 
        help="Send compact status report to Telegram"
    )
    parser.add_argument(
        "--market-overview",
        action="store_true",
        help="Display comprehensive market overview"
    )
    parser.add_argument(
        "--watchlist",
        type=str,
        help="Comma-separated list of symbols to add to watchlist"
    )
    
    args = parser.parse_args()
    
    # Set up logging first
    setup_logging()
    
    try:
        # Override test mode if specified
        settings = get_settings()
        if args.test:
            settings.test_mode = True
            logger.info("Running in TEST MODE - Telegram notifications disabled")
        
        # Handle specific commands
        if args.config_test:
            return test_configuration()
        
        if args.test_telegram:
            return test_telegram_connection()
        
        if args.status:
            return show_symbol_status(args.status.upper())
        
        if args.symbol:
            return generate_single_signal(args.symbol.upper())
        
        if args.daily_report:
            return send_daily_report()
            
        if args.compact_report:
            return send_compact_report()
        
        if args.market_overview:
            return show_market_overview()
        
        if args.watchlist:
            return update_watchlist(args.watchlist)
        
        # Default: generate all signals
        return generate_all_signals()
        
    except KeyboardInterrupt:
        logger.info("Application interrupted by user")
        return 0
    except Exception as e:
        logger.error(f"Unexpected error: {e}", exc_info=True)
        return 1


def generate_all_signals() -> int:
    """Generate signals for all configured symbols."""
    logger.info("Starting trading signals generation for all symbols")
    
    try:
        # Initialize components
        signal_generator = SignalGenerator()
        telegram_notifier = TelegramNotifier()
        
        # Generate signals
        signals = signal_generator.generate_all_signals()
        
        if not signals:
            logger.warning("No signals were generated")
            return 1
        
        # Format report
        report = signal_generator.format_signals_report(signals)
        
        # Output to console
        print("\n" + "="*60)
        print("TRADING SIGNALS REPORT")
        print("="*60)
        print(report)
        print("="*60)
        
        # Send notifications
        if telegram_notifier.send_signals(signals):
            logger.info("Successfully sent Telegram notifications")
        else:
            logger.warning("Failed to send Telegram notifications")
        
        logger.info("Trading signals generation completed successfully")
        return 0
        
    except Exception as e:
        logger.error(f"Error generating signals: {e}", exc_info=True)
        return 1


def send_daily_report() -> int:
    """Send comprehensive daily report to Telegram."""
    logger.info("Generating daily report")
    
    try:
        signal_generator = SignalGenerator()
        telegram_notifier = TelegramNotifier()
        
        # Generate signals
        signals = signal_generator.generate_all_signals()
        
        if not signals:
            logger.warning("No signals available for daily report")
            return 1
        
        # Create enhanced daily report
        message = _format_daily_report(signals)
        
        if telegram_notifier.send_message(message):
            logger.info("Daily report sent successfully")
            print("✅ Daily report sent to Telegram")
            return 0
        else:
            logger.error("Failed to send daily report")
            return 1
            
    except Exception as e:
        logger.error(f"Error sending daily report: {e}", exc_info=True)
        return 1


def send_compact_report() -> int:
    """Send compact status report to Telegram."""
    logger.info("Generating compact report")
    
    try:
        signal_generator = SignalGenerator()
        telegram_notifier = TelegramNotifier()
        
        # Generate signals
        signals = signal_generator.generate_all_signals()
        
        if not signals:
            logger.warning("No signals available for compact report")
            return 1
        
        # Create compact report
        message = _format_compact_report(signals)
        
        if telegram_notifier.send_message(message):
            logger.info("Compact report sent successfully")
            print("✅ Compact report sent to Telegram")
            return 0
        else:
            logger.error("Failed to send compact report")
            return 1
            
    except Exception as e:
        logger.error(f"Error sending compact report: {e}", exc_info=True)
        return 1


def _format_daily_report(signals) -> str:
    """Format signals into comprehensive daily report."""
    from datetime import datetime
    from .data.models import SignalType
    
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M")
    
    lines = [f"📊 <b>Trading Signals Daily Report - {timestamp}</b>"]
    lines.append(f"📈 <i>Market Psychology Engine Analysis</i>")
    lines.append("")
    
    # Show ALL assets with their individual signals
    lines.append(f"📋 <b>ALL ASSETS ({len(signals)}):</b>")
    lines.append("")
    
    # Group by asset type for better organization
    traditional = [s for s in signals if "-USD" not in s.symbol]
    crypto = [s for s in signals if "-USD" in s.symbol]
    
    if traditional:
        lines.append("📊 <b>STOCKS/ETFs:</b>")
        for signal in traditional:
            emoji = _get_signal_emoji(signal)
            status = _get_signal_status(signal)
            lines.append(f"  {emoji} <b>{signal.symbol}</b> ${signal.current_price:,.2f}")
            lines.append(f"     Stop: ${signal.advisory_stop_loss:,.2f}")
            lines.append(f"     └─ {_format_short_reason(signal)}")
        lines.append("")
    
    if crypto:
        lines.append("🪙 <b>CRYPTOCURRENCIES:</b>")
        for signal in crypto:
            emoji = _get_signal_emoji(signal)
            status = _get_signal_status(signal)
            lines.append(f"  {emoji} <b>{signal.symbol}</b> ${signal.current_price:,.2f}")
            lines.append(f"     Stop: ${signal.advisory_stop_loss:,.2f}")
            lines.append(f"     └─ {_format_short_reason(signal)}")
        lines.append("")
    
    # Summary statistics
    alerts = [s for s in signals if s.signal_type == SignalType.ALERT]
    positions = [s for s in signals if "profitable" in s.reason or "not yet profitable" in s.reason]
    monitoring = [s for s in signals if s.signal_type == SignalType.HOLD and "No entry signal" in s.reason]
    
    lines.append(f"📊 <b>SUMMARY:</b>")
    lines.append(f"  • Total Assets: {len(signals)}")
    lines.append(f"  • 🚨 Active Signals: {len(alerts)}")
    lines.append(f"  • 📈 Open Positions: {len(positions)}")
    lines.append(f"  • ⏳ Monitoring: {len(monitoring)}")
    lines.append("")
    
    # Add LLM market analysis for daily reports
    try:
        llm_analyzer = LLMAnalyzer()
        ai_analysis = llm_analyzer.enhance_signal_report(signals)
        if ai_analysis:
            lines.append(ai_analysis)
    except Exception as e:
        logger.warning(f"LLM analysis failed: {e}")
    
    lines.append(f"🤖 <i>Next report in 12 hours</i>")
    lines.append(f"⚡ Powered by Bitriel Market Psychology Engine")
    
    return "\n".join(lines)


def _get_signal_emoji(signal):
    """Get appropriate emoji for signal type."""
    from .data.models import SignalType
    
    if signal.signal_type == SignalType.ALERT:
        if "BUY" in signal.reason:
            return "🟢"
        elif "SELL" in signal.reason:
            return "🔴"
        else:
            return "🔔"
    else:  # HOLD
        if "profitable" in signal.reason and "not yet" not in signal.reason:
            return "📈"
        elif "not yet profitable" in signal.reason:
            return "📉"
        else:
            return "⏳"


def _get_signal_status(signal):
    """Get signal status text."""
    from .data.models import SignalType
    
    if signal.signal_type == SignalType.ALERT:
        if "BUY" in signal.reason:
            return "BUY SIGNAL"
        elif "SELL" in signal.reason:
            return "SELL SIGNAL"
        else:
            return "ALERT"
    else:  # HOLD
        if "profitable" in signal.reason and "not yet" not in signal.reason:
            return "OPEN POSITION"
        elif "not yet profitable" in signal.reason:
            return "OPEN POSITION"
        else:
            return "MONITORING"


def _format_short_reason(signal):
    """Format signal reason in a shorter format."""
    from .data.models import SignalType
    import re
    
    reason = signal.reason
    
    # For ALERT signals, keep the full reason but remove "Momentum:"
    if signal.signal_type == SignalType.ALERT:
        if "BUY" in reason or "SELL" in reason:
            # Remove momentum part if present
            if " | Momentum:" in reason:
                reason = reason.split(" | Momentum:")[0]
            return f"<i>SIGNAL</i>: {reason}"
    
    # For HOLD signals
    if "Position not yet profitable" in reason or "profitable" in reason:
        # Extract profit percentage if available
        profit_match = re.search(r'\(([+-]?\d+\.\d+)%\)', reason)
        if profit_match:
            profit = profit_match.group(1)
            return f"<i>Position</i>: {profit}%"
        else:
            return f"<i>Position</i>: 0.0%"
    
    # For monitoring (no entry signal)
    if "No entry signal" in reason:
        # Extract just the technical part without "Momentum:"
        if " | " in reason:
            technical = reason.split(" | ")[1]
            # Remove "Momentum: " prefix
            if technical.startswith("Momentum: "):
                technical = technical[10:]  # Remove "Momentum: "
            return technical
        else:
            return "No entry signal"
    
    # Fallback for any other cases
    return reason


def _format_compact_report(signals) -> str:
    """Format signals into compact report."""
    from datetime import datetime
    from .data.models import SignalType
    
    alerts = [s for s in signals if s.signal_type == SignalType.ALERT]
    holds = [s for s in signals if s.signal_type == SignalType.HOLD]
    positions = [h for h in holds if "profitable" in h.reason or "not yet profitable" in h.reason]
    monitoring = [h for h in holds if h.reason == "No entry signal"]
    
    timestamp = datetime.now().strftime("%H:%M")
    
    lines = [f"📊 <b>Signals Update - {timestamp}</b>"]
    lines.append("")
    
    if alerts:
        lines.append("🚨 <b>ALERTS:</b>")
        for signal in alerts:
            emoji = "🟢" if "BUY" in signal.reason else "🔴"
            reason_short = "BUY Signal" if "BUY" in signal.reason else signal.reason.split(" for ")[1] if " for " in signal.reason else "SELL Signal"
            lines.append(f"  {emoji} <b>{signal.symbol}</b> ${signal.current_price:,.0f} - {reason_short}")
        lines.append("")
    
    if positions:
        pos_summary = []
        for signal in positions:
            if "(" in signal.reason and ")" in signal.reason:
                pct = signal.reason.split("(")[1].split(")")[0]
                pos_summary.append(f"{signal.symbol} ({pct})")
        lines.append(f"📈 <b>POSITIONS:</b> {', '.join(pos_summary)}")
        lines.append("")
    
    lines.append(f"⏳ <b>MONITORING:</b> {len(monitoring)} others")
    lines.append("")
    lines.append("🤖 <i>Auto-generated report</i>")
    lines.append("⚡ Powered by Bitriel Market Psychology Engine")
    
    return "\n".join(lines)


def generate_single_signal(symbol: str) -> int:
    """Generate signal for a specific symbol."""
    logger.info(f"Generating signal for {symbol}")
    
    try:
        signal_generator = SignalGenerator()
        signal = signal_generator.generate_signal_for_symbol(symbol)
        
        if not signal:
            print(f"Failed to generate signal for {symbol}")
            return 1
        
        print(f"\nSignal for {symbol}:")
        print("-" * 40)
        print(signal.format_report())
        print("-" * 40)
        
        return 0
        
    except Exception as e:
        logger.error(f"Error generating signal for {symbol}: {e}", exc_info=True)
        return 1


def show_symbol_status(symbol: str) -> int:
    """Show detailed status for a specific symbol."""
    logger.info(f"Getting status for {symbol}")
    
    try:
        signal_generator = SignalGenerator()
        status = signal_generator.get_symbol_status(symbol)
        
        if 'error' in status:
            print(f"Error getting status for {symbol}: {status['error']}")
            return 1
        
        print(f"\nStatus for {symbol}:")
        print("-" * 40)
        print(f"Position Open: {status['position_open']}")
        if status['position_open']:
            print(f"Entry Price: ${status['entry_price']:.2f}")
            print(f"Current Price: ${status.get('current_price', 'N/A')}")
            print(f"Highest High: ${status['highest_high']:.2f}")
            print(f"Last Higher Low: ${status['last_higher_low']:.2f}")
            if 'profit_percent' in status:
                print(f"Profit: {status['profit_percent']:.2f}%")
        print(f"Last Updated: {status['last_updated']}")
        print("-" * 40)
        
        return 0
        
    except Exception as e:
        logger.error(f"Error getting status for {symbol}: {e}", exc_info=True)
        return 1


def test_telegram_connection() -> int:
    """Test Telegram bot connection."""
    logger.info("Testing Telegram connection")
    
    try:
        telegram_notifier = TelegramNotifier()
        
        if telegram_notifier.test_connection():
            print("✅ Telegram connection successful")
            
            if telegram_notifier.send_test_message():
                print("✅ Test message sent successfully")
                return 0
            else:
                print("❌ Failed to send test message")
                return 1
        else:
            print("❌ Telegram connection failed")
            return 1
            
    except Exception as e:
        logger.error(f"Error testing Telegram: {e}", exc_info=True)
        print(f"❌ Telegram test error: {e}")
        return 1


def test_configuration() -> int:
    """Test configuration loading."""
    logger.info("Testing configuration")
    
    try:
        settings = get_settings()
        
        print("✅ Configuration loaded successfully")
        print(f"Symbols configured: {len(settings.symbols_config)}")
        print(f"Test mode: {settings.test_mode}")
        print(f"Data path: {settings.data_path}")
        print(f"Log level: {settings.log_level}")
        
        if settings.telegram_bot_token and settings.telegram_chat_id:
            print("✅ Telegram credentials configured")
        else:
            print("⚠️  Telegram credentials not configured")
        
        return 0
        
    except Exception as e:
        logger.error(f"Configuration error: {e}", exc_info=True)
        print(f"❌ Configuration error: {e}")
        return 1


def show_market_overview() -> int:
    """Display comprehensive market overview."""
    logger.info("Generating market overview")
    
    try:
        signal_generator = SignalGenerator()
        summary = signal_generator.get_market_summary()
        
        print("\n" + "="*60)
        print("MARKET OVERVIEW")
        print("="*60)
        print(f"Time: {summary['timestamp'].strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"Total Assets Monitored: {summary['total_symbols']}")
        print("\n" + "-"*60)
        
        if summary['alerts']:
            print(f"\n🚨 ALERTS ({len(summary['alerts'])}):\n")
            for signal in summary['alerts']:
                action = "BUY" if "BUY" in signal.reason else "SELL"
                print(f"  [{action}] {signal.symbol}: ${signal.current_price:.2f}")
                print(f"        Stop Loss: ${signal.advisory_stop_loss:.2f}")
                print(f"        {signal.reason}\n")
        
        if summary['positions']:
            print(f"\n📈 OPEN POSITIONS ({len(summary['positions'])}):\n")
            for signal in summary['positions']:
                print(f"  {signal.symbol}: ${signal.current_price:.2f}")
                print(f"        {signal.reason}\n")
        
        print("\n" + "-"*60)
        print("MARKET SENTIMENT:")
        print(f"  Bullish Signals: {summary['statistics']['bullish_count']}")
        print(f"  Bearish Signals: {summary['statistics']['bearish_count']}")
        print(f"  Neutral/Hold: {summary['statistics']['neutral_count']}")
        print("="*60 + "\n")
        
        return 0
        
    except Exception as e:
        logger.error(f"Error generating market overview: {e}", exc_info=True)
        return 1


def update_watchlist(symbols_str: str) -> int:
    """Update watchlist with specified symbols."""
    logger.info(f"Updating watchlist with: {symbols_str}")
    
    try:
        symbols = [s.strip().upper() for s in symbols_str.split(",")]
        
        print(f"\n✅ Added {len(symbols)} symbols to watchlist:")
        for symbol in symbols:
            print(f"  • {symbol}")
        
        print("\n🔔 Note: To permanently add symbols, update config/config.yaml")
        
        # Generate signals for these specific symbols
        signal_generator = SignalGenerator()
        for symbol in symbols:
            signal = signal_generator.generate_signal_for_symbol(symbol)
            if signal:
                print(f"\n{symbol}: {signal.signal_type.value} - {signal.reason}")
        
        return 0
        
    except Exception as e:
        logger.error(f"Error updating watchlist: {e}", exc_info=True)
        return 1


if __name__ == "__main__":
    sys.exit(main())