import requests
import logging
import time
from typing import List, Optional
from datetime import datetime

from ..config.settings import get_settings
from ..data.models import TradingSignal, SignalType
from .base import NotificationService
from ..ai.llm_analyzer import LLMAnalyzer
from ..signals.generator import SignalGenerator

logger = logging.getLogger(__name__)


class TelegramNotifier(NotificationService):
    """Telegram bot notification service."""
    
    def __init__(self):
        self.settings = get_settings()
        self.bot_token = self.settings.telegram_bot_token
        self.chat_id = self.settings.telegram_chat_id
        self.parse_mode = self.settings.notification_config.telegram.parse_mode
        self.base_url = f"https://api.telegram.org/bot{self.bot_token}"
        self.llm_analyzer = LLMAnalyzer()
        self._signal_generator = None  # Lazy loading
        
        if not self.bot_token or not self.chat_id:
            logger.warning("Telegram bot token or chat ID not configured")
    
    def send_signals(self, signals: List[TradingSignal]) -> bool:
        """Send trading signals to Telegram - ONLY for BUY/SELL alerts."""
        if not signals:
            return True
        
        # Filter for only actionable signals (BUY/SELL alerts)
        actionable_signals = [s for s in signals if s.signal_type == SignalType.ALERT]
        
        if not actionable_signals:
            logger.info("No actionable signals to send - skipping Telegram notification")
            return True
        
        if self.settings.test_mode:
            logger.info(f"TEST MODE: Would send {len(actionable_signals)} actionable signals to Telegram")
            return True
        
        if not self._is_configured():
            logger.error("Telegram not properly configured")
            return False
        
        message = self._format_alert_message(actionable_signals)
        return self.send_message(message)
    
    def send_message(self, message: str) -> bool:
        """Send a message to Telegram with retry logic."""
        if self.settings.test_mode:
            logger.info(f"TEST MODE: Would send Telegram message: {message}")
            return True
        
        if not self._is_configured():
            logger.error("Telegram not properly configured")
            return False
        
        max_retries = 3
        for attempt in range(max_retries):
            try:
                response = requests.post(
                    f"{self.base_url}/sendMessage",
                    data={
                        "chat_id": self.chat_id,
                        "text": message,
                        "parse_mode": self.parse_mode
                    },
                    timeout=10
                )
                
                if response.status_code == 200:
                    logger.info("Successfully sent Telegram notification")
                    return True
                else:
                    logger.error(f"Telegram API error: {response.status_code} - {response.text}")
                    
            except requests.exceptions.RequestException as e:
                logger.error(f"Telegram request error (attempt {attempt + 1}): {e}")
                
            if attempt < max_retries - 1:
                time.sleep(2 ** attempt)  # Exponential backoff
        
        logger.error(f"Failed to send Telegram message after {max_retries} attempts")
        return False
    
    def test_connection(self) -> bool:
        """Test Telegram bot connection."""
        if not self._is_configured():
            return False
        
        try:
            response = requests.get(f"{self.base_url}/getMe", timeout=10)
            if response.status_code == 200:
                bot_info = response.json()
                logger.info(f"Telegram bot connection successful: {bot_info.get('result', {}).get('username', 'Unknown')}")
                return True
            else:
                logger.error(f"Telegram bot test failed: {response.status_code}")
                return False
                
        except requests.exceptions.RequestException as e:
            logger.error(f"Telegram connection test error: {e}")
            return False
    
    def _is_configured(self) -> bool:
        """Check if Telegram is properly configured."""
        return bool(self.bot_token and self.chat_id)
    
    def _format_signals_message(self, signals: List[TradingSignal]) -> str:
        """Format trading signals into a Telegram message."""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M")
        
        # Categorize signals
        alerts = [s for s in signals if s.signal_type == SignalType.ALERT]
        holds = [s for s in signals if s.signal_type == SignalType.HOLD]
        
        # Further categorize
        buy_signals = [a for a in alerts if "BUY" in a.reason]
        sell_signals = [a for a in alerts if "SELL" in a.reason]
        positions = [h for h in holds if "profitable" in h.reason.lower()]
        monitoring = [h for h in holds if h not in positions]
        
        # Build message
        lines = [f"📊 <b>Trading Signals Report</b>"]
        lines.append(f"⏰ {timestamp}")
        lines.append("")
        
        # Action required section
        if buy_signals or sell_signals:
            lines.append("⚡ <b>ACTION REQUIRED:</b>")
            
            if buy_signals:
                lines.append("\n🟢 <b>BUY SIGNALS:</b>")
                for signal in buy_signals:
                    lines.append(self._format_buy_signal(signal))
            
            if sell_signals:
                lines.append("\n🔴 <b>SELL SIGNALS:</b>")
                for signal in sell_signals:
                    lines.append(self._format_sell_signal(signal))
            
            lines.append("")
        
        # Positions section
        if positions:
            lines.append("📈 <b>OPEN POSITIONS:</b>")
            for signal in positions:
                lines.append(self._format_position_signal(signal))
            lines.append("")
        
        # Monitoring section (compact)
        if monitoring:
            symbols_list = ", ".join([s.symbol for s in monitoring[:10]])
            if len(monitoring) > 10:
                symbols_list += f" +{len(monitoring)-10} more"
            lines.append(f"👁 <b>Monitoring:</b> {symbols_list}")
            lines.append("")
        
        # Summary statistics
        lines.append("📋 <b>Summary:</b>")
        lines.append(f"• Total Assets: {len(signals)}")
        lines.append(f"• Buy Signals: {len(buy_signals)}")
        lines.append(f"• Sell Signals: {len(sell_signals)}")
        lines.append(f"• Active Positions: {len(positions)}")
        lines.append("")
        lines.append("⚡ Powered by Bitriel Market Psychology Engine")
        
        return "\n".join(lines)
    
    def _format_signal_line(self, signal: TradingSignal) -> str:
        """Format a single signal for Telegram."""
        price_str = f"${signal.current_price:.2f}"
        stop_str = f"${signal.advisory_stop_loss:.2f}"
        
        if signal.signal_type == SignalType.ALERT:
            if "BUY" in signal.reason:
                emoji = "🟢"
            elif "SELL" in signal.reason:
                emoji = "🔴"
            else:
                emoji = "🔔"
        else:
            emoji = "⏸"
        
        return f"{emoji} <b>{signal.symbol}</b> {price_str} | Stop: {stop_str} | {signal.reason}"
    
    def _format_buy_signal(self, signal: TradingSignal) -> str:
        """Format a buy signal with actionable information."""
        price_str = f"${signal.current_price:.2f}"
        stop_str = f"${signal.advisory_stop_loss:.2f}"
        risk_pct = (1 - signal.trailing_stop_percent) * 100
        
        return (f"  └─ <b>{signal.symbol}</b> @ {price_str}\n"
                f"      • Stop Loss: {stop_str} (-{risk_pct:.1f}%)\n"
                f"      • Entry Signal: Market Psychology")
    
    def _format_sell_signal(self, signal: TradingSignal) -> str:
        """Format a sell signal with profit information."""
        price_str = f"${signal.current_price:.2f}"
        
        # Extract profit from reason if available
        profit_info = ""
        if "profit" in signal.reason:
            import re
            profit_match = re.search(r'([+-]?\d+\.\d+)%', signal.reason)
            if profit_match:
                profit_info = f" (+{profit_match.group(1)}%)"
        
        return (f"  └─ <b>{signal.symbol}</b> @ {price_str}{profit_info}\n"
                f"      • Exit Signal: Market Psychology")
    
    def _format_position_signal(self, signal: TradingSignal) -> str:
        """Format an open position signal."""
        price_str = f"${signal.current_price:.2f}"
        stop_str = f"${signal.advisory_stop_loss:.2f}"
        
        # Extract profit percentage from reason
        profit_display = ""
        if "(" in signal.reason and ")" in signal.reason:
            import re
            profit_match = re.search(r'\(([+-]?\d+\.\d+)%\)', signal.reason)
            if profit_match:
                profit_pct = float(profit_match.group(1))
                if profit_pct > 0:
                    profit_display = f" 📈 +{profit_pct:.1f}%"
                else:
                    profit_display = f" 📉 {profit_pct:.1f}%"
        
        return f"  • <b>{signal.symbol}</b> @ {price_str}{profit_display} (Stop: {stop_str})"
    
    def send_test_message(self) -> bool:
        """Send a test message to verify Telegram setup."""
        test_msg = f"🧪 Trading Signals Test - {datetime.now().strftime('%H:%M:%S')}"
        return self.send_message(test_msg)
    
    def _format_alert_message(self, signals: List[TradingSignal]) -> str:
        """Format ONLY actionable BUY/SELL signals for immediate alerts."""
        timestamp = datetime.now().strftime("%H:%M")
        
        # Categorize actionable signals
        buy_signals = [s for s in signals if "BUY" in s.reason]
        sell_signals = [s for s in signals if "SELL" in s.reason]
        
        lines = [f"🚨 <b>TRADING ALERT - {timestamp}</b>"]
        lines.append("")
        
        if buy_signals:
            lines.append("🟢 <b>BUY SIGNALS:</b>")
            for signal in buy_signals:
                risk_pct = (1 - signal.trailing_stop_percent) * 100
                time_horizon = self._extract_time_horizon(signal.reason)
                time_emoji = self._get_time_emoji(time_horizon)
                
                lines.append(f"• <b>{signal.symbol}</b> ${signal.current_price:,.2f}")
                lines.append(f"  Stop: ${signal.advisory_stop_loss:,.2f} | {time_emoji} {time_horizon}")
            lines.append("")
        
        if sell_signals:
            lines.append("🔴 <b>SELL SIGNALS:</b>")
            for signal in sell_signals:
                time_horizon = self._extract_time_horizon(signal.reason)
                time_emoji = self._get_time_emoji(time_horizon)
                
                lines.append(f"• <b>{signal.symbol}</b> ${signal.current_price:,.2f}")
                lines.append(f"  {time_emoji} {time_horizon}")
            lines.append("")
        
        # Add LLM analysis if available
        ai_analysis = self.llm_analyzer.enhance_signal_report(signals)
        if ai_analysis:
            lines.append("🤖 <b>AI MARKET ANALYSIS:</b>")
            lines.append("")
            lines.append(ai_analysis)
            lines.append("")
        
        lines.append("⚡ <i>By Bitriel Market Psychology Engine</i>")
        
        return "\n".join(lines)
    
    def _extract_time_horizon(self, reason: str) -> str:
        """Extract time horizon from signal reason."""
        if "Short-term" in reason:
            return "Short"
        elif "Long-term" in reason:
            return "Long"
        elif "Medium-term" in reason:
            return "Med"
        else:
            return "Med"  # Default
    
    def _get_time_emoji(self, time_horizon: str) -> str:
        """Get appropriate emoji for time horizon."""
        time_emojis = {
            "Short": "⚡",   # 1-7 days
            "Med": "📅",     # 1-8 weeks  
            "Long": "🗓️"     # 3-12 months
        }
        return time_emojis.get(time_horizon, "📅")
    
    @property
    def signal_generator(self) -> SignalGenerator:
        """Lazy load signal generator to avoid circular imports."""
        if self._signal_generator is None:
            self._signal_generator = SignalGenerator()
        return self._signal_generator
    
    def handle_command(self, command: str) -> Optional[str]:
        """
        Handle Telegram bot commands.
        
        Args:
            command: Command text (e.g., '/status', '/help')
            
        Returns:
            Response message or None
        """
        try:
            command = command.strip().lower()
            
            if command == '/help' or command == '/start':
                return self._format_help_message()
            elif command == '/status':
                return self._format_status_message()
            elif command == '/portfolio':
                return self._format_portfolio_message()
            elif command == '/performance':
                return self._format_performance_message()
            elif command.startswith('/explain '):
                symbol = command.replace('/explain ', '').upper()
                return self._format_symbol_explanation(symbol)
            elif command == '/risk':
                return self._format_risk_guide()
            elif command == '/next':
                return self._format_next_signals()
            else:
                return "❓ Unknown command. Use /help to see available commands."
                
        except Exception as e:
            logger.error(f"Error handling command '{command}': {e}")
            return "❌ Error processing command. Please try again."
    
    def _format_help_message(self) -> str:
        """Format help/commands message."""
        return """🤖 <b>Bitriel Trading Bot Commands:</b>

📊 <b>Market Commands:</b>
/status - Current market overview
/portfolio - Active positions summary
/next - Upcoming signal opportunities

📈 <b>Analysis Commands:</b>
/explain [SYMBOL] - Explain specific signal
/performance - Track record & statistics
/risk - Position sizing guide

ℹ️ <b>Info:</b>
/help - Show this message

⚡ <i>All signals are observational - no positions tracked automatically</i>"""
    
    def _format_status_message(self) -> str:
        """Format current market status."""
        try:
            # Get all current signals
            signals = self.signal_generator.generate_all_signals()
            
            buy_signals = [s for s in signals if s.is_buy_signal]
            sell_signals = [s for s in signals if s.is_sell_signal]
            crypto_signals = [s for s in signals if s.is_crypto]
            traditional_signals = [s for s in signals if not s.is_crypto]
            
            lines = [f"📊 <b>MARKET STATUS - {datetime.now().strftime('%H:%M')}</b>"]
            lines.append("")
            
            # Active opportunities
            if buy_signals or sell_signals:
                lines.append("🎯 <b>ACTIVE OPPORTUNITIES:</b>")
                for signal in buy_signals:
                    lines.append(f"  🟢 {signal.symbol} @ ${signal.current_price:,.2f} (BUY)")
                for signal in sell_signals:
                    lines.append(f"  🔴 {signal.symbol} @ ${signal.current_price:,.2f} (SELL)")
                lines.append("")
            
            # Market composition
            lines.append("📈 <b>MONITORING:</b>")
            lines.append(f"  • Total Assets: {len(signals)}")
            lines.append(f"  • Crypto: {len(crypto_signals)} | Traditional: {len(traditional_signals)}")
            lines.append(f"  • Active Signals: {len(buy_signals + sell_signals)}")
            lines.append("")
            
            # Top movers - safely extract momentum data
            try:
                momentum_signals = []
                for s in signals:
                    if 'Momentum: ' in s.reason:
                        try:
                            momentum_str = s.reason.split('Momentum: ')[1].split('%')[0]
                            momentum_val = abs(float(momentum_str))
                            momentum_signals.append((s, momentum_val))
                        except (ValueError, IndexError):
                            continue
                
                # Sort by momentum and take top 3
                momentum_signals = sorted(momentum_signals, key=lambda x: x[1], reverse=True)[:3]
                
                if momentum_signals:
                    lines.append("🔥 <b>TOP MOVERS:</b>")
                    for signal, momentum_val in momentum_signals:
                        momentum_str = signal.reason.split('Momentum: ')[1].split('%')[0]
                        lines.append(f"  • {signal.symbol}: {momentum_str}%")
            except Exception as e:
                logger.warning(f"Error calculating top movers: {e}")
            
            return "\n".join(lines)
            
        except Exception as e:
            logger.error(f"Error formatting status: {e}")
            return "❌ Unable to fetch market status. Please try again."
    
    def _format_portfolio_message(self) -> str:
        """Format portfolio overview message."""
        return """💼 <b>PORTFOLIO OVERVIEW</b>

📊 <b>Current Mode:</b> Observation Only
⚡ No positions tracked automatically

🎯 <b>Signal Summary:</b>
Use /status for current opportunities
Use /next for upcoming signals
Use /explain [SYMBOL] for detailed analysis

💡 <b>Risk Management:</b>
• Crypto: 15-25% stop loss
• ETFs: 6-20% stop loss  
• Stocks: 6-25% stop loss

🔍 <b>Next Steps:</b>
Monitor alerts for BUY/SELL signals
Review AI insights for market context"""
    
    def _format_performance_message(self) -> str:
        """Format performance tracking message."""
        timestamp = datetime.now().strftime("%Y-%m-%d")
        
        return f"""📈 <b>PERFORMANCE TRACKING</b>

📅 <b>Period:</b> {timestamp}
🎯 <b>Mode:</b> Signal Generation Only

⚡ <b>Bitriel Psychology Engine:</b>
• Fear/Greed detection active
• Volume surge monitoring
• Price reversal confirmation

📊 <b>Coverage:</b>
• 9 Cryptocurrencies (24/7)
• 3 ETFs (Market hours)
• 1 Stock (Market hours)

💡 <b>Note:</b> Performance tracking available when position management is enabled"""
    
    def _format_symbol_explanation(self, symbol: str) -> str:
        """Format explanation for a specific symbol."""
        try:
            # Get current status for the symbol
            status = self.signal_generator.get_symbol_status(symbol)
            
            if 'error' in status:
                return f"❌ Unable to analyze {symbol}: {status['error']}"
            
            lines = [f"🔍 <b>{symbol} ANALYSIS</b>"]
            lines.append("")
            lines.append(f"💰 <b>Price:</b> ${status['current_price']:,.2f}")
            lines.append(f"📊 <b>Momentum:</b> {status['momentum']:+.1f}%")
            lines.append(f"📈 <b>SMA Position:</b> {status['sma_position']} by {status['sma_distance']:.1f}%")
            lines.append(f"📊 <b>Volume:</b> {status['volume']:,}")
            lines.append("")
            lines.append("💡 <b>Psychology Engine Analysis:</b>")
            lines.append("Monitoring for fear/greed transitions")
            lines.append("Watching volume spikes and price reversals")
            
            return "\n".join(lines)
            
        except Exception as e:
            logger.error(f"Error explaining {symbol}: {e}")
            return f"❌ Unable to analyze {symbol}. Symbol may not be tracked."
    
    def _format_risk_guide(self) -> str:
        """Format risk management guide."""
        return """🛡️ <b>RISK MANAGEMENT GUIDE</b>

📊 <b>Position Sizing by Asset Class:</b>

🟢 <b>LOW RISK (6% stop):</b>
• SPY - S&P 500 ETF
• Conservative allocation

🟡 <b>MEDIUM RISK (10-20% stop):</b>  
• GLD - Gold ETF
• AGQ - Silver ETF
• CDE - Mining stock

🔴 <b>HIGH RISK (15-25% stop):</b>
• BTC-USD, ETH-USD (Major crypto)
• SOL, BNB, DOT (Alt coins)
• SEI, NEAR, MX, LDO (Small caps)

💡 <b>Psychology Engine Stops:</b>
Automatically calculated based on asset volatility
Never risk more than comfortable losing

⚡ <b>Risk Formula:</b>
Position Size = Risk Amount ÷ (Entry - Stop Loss)"""
    
    def _format_next_signals(self) -> str:
        """Format upcoming signals message."""
        timestamp = datetime.now().strftime('%H:%M')
        
        return f"""⏰ <b>NEXT SIGNALS - {timestamp}</b>

🔍 <b>Scanning Schedule:</b>
• Crypto: Continuous (24/7)
• Traditional: Market hours only

🎯 <b>Watch List:</b>
Currently monitoring 13 assets for:
• Volume surge patterns
• Fear/greed transitions  
• Price reversal confirmations

📊 <b>Next Update:</b> ~{timestamp[:-2]}{str(int(timestamp[-2:]) + 15).zfill(2)}
(Updates every ~15 minutes during active periods)

💡 <b>Alert Triggers:</b>
Only BUY/SELL signals sent automatically
Use /status for current market state"""