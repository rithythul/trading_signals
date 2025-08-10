import logging
from typing import List, Optional, Dict, Any
from datetime import datetime
from collections import defaultdict

from ..config.settings import get_settings
from ..config.symbols import get_symbols_config, get_trailing_stop_percent
from ..data.fetcher import DataFetcher
from ..data.models import TradingSignal, SignalType
from .psychology import MarketPsychologyEngine

logger = logging.getLogger(__name__)


class SignalGenerator:
    """Main signal generation orchestrator."""
    
    def __init__(self):
        self.settings = get_settings()
        self.data_fetcher = DataFetcher()
        self.psychology_engine = MarketPsychologyEngine()
    
    def generate_all_signals(self) -> List[TradingSignal]:
        """
        Generate signals for all configured symbols.
        
        Returns:
            List of TradingSignal objects
        """
        signals = []
        symbols_config = get_symbols_config()
        
        logger.info(f"Generating signals for {len(symbols_config)} symbols")
        
        for symbol in symbols_config.keys():
            signal = self.generate_signal_for_symbol(symbol)
            if signal:
                signals.append(signal)
        
        logger.info(f"Generated {len(signals)} signals")
        return signals
    
    def generate_signal_for_symbol(self, symbol: str, include_technicals: bool = True) -> Optional[TradingSignal]:
        """
        Generate signal for a single symbol.
        
        Args:
            symbol: Stock symbol to analyze
            
        Returns:
            TradingSignal object or None if failed
        """
        try:
            logger.info(f"Generating signal for {symbol}")
            
            # Fetch market data
            market_data = self.data_fetcher.fetch_market_data(symbol)
            if not market_data:
                logger.warning(f"Failed to fetch data for {symbol}")
                return None
            
            # Get trailing stop percentage
            try:
                trailing_stop_percent = get_trailing_stop_percent(symbol)
            except ValueError as e:
                logger.error(f"Configuration error for {symbol}: {e}")
                return None
            
            # Get current price
            current_price = market_data.current_candle.close
            
            # Calculate advisory stop loss
            advisory_stop_loss = current_price * trailing_stop_percent
            
            # Analyze with Market Psychology Engine
            signal_type, reason = self.psychology_engine.analyze_symbol(market_data)
            
            # Add technical indicators context if requested
            if include_technicals:
                technical_context = self._get_technical_context(market_data)
                if technical_context:
                    reason = f"{reason} | {technical_context}"
            
            # Create signal object
            signal = TradingSignal(
                symbol=symbol,
                signal_type=signal_type,
                current_price=current_price,
                advisory_stop_loss=advisory_stop_loss,
                trailing_stop_percent=trailing_stop_percent,
                reason=reason,
                timestamp=datetime.now()
            )
            
            logger.info(f"{symbol}: {signal_type.value} - {reason}")
            return signal
            
        except Exception as e:
            logger.error(f"Error generating signal for {symbol}: {e}")
            return None
    
    def format_signals_report(self, signals: List[TradingSignal]) -> str:
        """
        Format signals into a consolidated report.
        
        Args:
            signals: List of TradingSignal objects
            
        Returns:
            Formatted report string
        """
        if not signals:
            return "No signals generated"
        
        report_lines = []
        for signal in signals:
            report_line = signal.format_report()
            report_lines.append(report_line)
        
        return "\n".join(report_lines)
    
    def get_symbol_status(self, symbol: str) -> dict:
        """
        Get current market status information for a symbol.
        
        Args:
            symbol: Stock symbol
            
        Returns:
            Dictionary with symbol market information
        """
        try:
            # Get current market data
            market_data = self.data_fetcher.fetch_market_data(symbol)
            if not market_data:
                return {'symbol': symbol, 'error': 'No market data available'}
            
            current_candle = market_data.current_candle
            prev_candle = market_data.previous_candle
            
            # Calculate momentum
            momentum = ((current_candle.close - prev_candle.close) / prev_candle.close) * 100
            
            # Get SMA position
            sma_position = "above" if current_candle.close > market_data.current_sma20 else "below"
            sma_distance = abs((current_candle.close - market_data.current_sma20) / market_data.current_sma20) * 100
            
            status = {
                'symbol': symbol,
                'current_price': current_candle.close,
                'momentum': momentum,
                'sma_position': sma_position,
                'sma_distance': sma_distance,
                'volume': current_candle.volume,
                'last_updated': datetime.now(),
            }
            
            return status
            
        except Exception as e:
            logger.error(f"Error getting status for {symbol}: {e}")
            return {'symbol': symbol, 'error': str(e)}
    
    def _get_technical_context(self, market_data) -> str:
        """Get technical analysis context for enhanced reporting."""
        try:
            current = market_data.current_candle
            prev = market_data.previous_candle
            
            # Price momentum
            momentum = ((current.close - prev.close) / prev.close) * 100
            
            # SMA position
            if market_data.sma20:
                sma_pos = "above" if current.close > market_data.current_sma20 else "below"
                sma_dist = abs((current.close - market_data.current_sma20) / market_data.current_sma20) * 100
                return f"Momentum: {momentum:+.1f}%, {sma_pos} SMA20 by {sma_dist:.1f}%"
            else:
                return f"Momentum: {momentum:+.1f}%"
        except:
            return ""
    
    def get_market_summary(self) -> Dict[str, Any]:
        """Get comprehensive market summary across all symbols."""
        signals = self.generate_all_signals()
        
        summary = {
            'timestamp': datetime.now(),
            'total_symbols': len(signals),
            'alerts': [],
            'positions': [],
            'monitoring': [],
            'statistics': {
                'bullish_count': 0,
                'bearish_count': 0,
                'neutral_count': 0
            }
        }
        
        for signal in signals:
            if signal.signal_type == SignalType.ALERT:
                summary['alerts'].append(signal)
                if "BUY" in signal.reason:
                    summary['statistics']['bullish_count'] += 1
                elif "SELL" in signal.reason:
                    summary['statistics']['bearish_count'] += 1
            elif signal.signal_type == SignalType.HOLD:
                if "profitable" in signal.reason.lower():
                    summary['positions'].append(signal)
                else:
                    summary['monitoring'].append(signal)
                summary['statistics']['neutral_count'] += 1
        
        return summary