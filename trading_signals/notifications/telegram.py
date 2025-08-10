import requests
import logging
import time
from typing import List, Optional
from datetime import datetime

from ..config.settings import get_settings
from ..data.models import TradingSignal, SignalType
from .base import NotificationService
from ..ai.llm_analyzer import LLMAnalyzer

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
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M")
        
        # Categorize actionable signals
        buy_signals = [s for s in signals if "BUY" in s.reason]
        sell_signals = [s for s in signals if "SELL" in s.reason]
        
        lines = [f"🚨 <b>TRADING ALERT - {timestamp}</b>"]
        lines.append("")
        
        if buy_signals:
            lines.append("🟢 <b>BUY SIGNALS:</b>")
            for signal in buy_signals:
                lines.append(f"  🟢 <b>{signal.symbol}</b> ${signal.current_price:,.2f}")
                lines.append(f"     Stop: ${signal.advisory_stop_loss:,.2f}")
                lines.append(f"     └─ Entry Signal: Market Psychology")
            lines.append("")
        
        if sell_signals:
            lines.append("🔴 <b>SELL SIGNALS:</b>")
            for signal in sell_signals:
                # Extract profit info if available
                profit_info = ""
                if "profit" in signal.reason:
                    import re
                    profit_match = re.search(r'([+-]?\d+\.\d+)%', signal.reason)
                    if profit_match:
                        profit_info = f" (+{profit_match.group(1)}%)"
                
                lines.append(f"  🔴 <b>{signal.symbol}</b> ${signal.current_price:,.2f}{profit_info}")
                lines.append(f"     └─ Exit Signal: Market Psychology")
            lines.append("")
        
        lines.append("⚡ <b>ACTION REQUIRED</b> ⚡")
        
        # Add LLM analysis if available
        ai_analysis = self.llm_analyzer.enhance_signal_report(signals)
        if ai_analysis:
            lines.append(ai_analysis)
        
        lines.append("🤖 Bitriel Market Psychology Engine")
        
        return "\n".join(lines)