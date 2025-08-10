import logging
from typing import Optional, Tuple
from datetime import datetime

from ..config.settings import get_settings
from ..data.models import MarketData, MarketState, SignalType
from ..state.manager import StateManager
from ..utils.helpers import calculate_profit_percent

logger = logging.getLogger(__name__)


class MarketPsychologyEngine:
    """
    Bitriel Market Psychology Engine for detecting emotional shifts in markets.
    
    The Bitriel Engine detects:
    - Fear to Greed transitions (Buy signals)
    - Greed to Fear transitions (Sell signals)
    
    Powered by Bitriel - Advanced Market Psychology Analysis
    """
    
    def __init__(self):
        self.settings = get_settings()
        self.psychology_config = self.settings.psychology_config
        self.state_manager = StateManager()
    
    def analyze_symbol(self, market_data: MarketData) -> Tuple[SignalType, str]:
        """
        Analyze market data for psychology-based signals.
        
        Args:
            market_data: Market data for the symbol
            
        Returns:
            Tuple of (SignalType, reason_string)
        """
        symbol = market_data.symbol
        state = self.state_manager.load_state(symbol)
        
        try:
            if len(market_data.candles) < 2:
                return SignalType.HOLD, "Insufficient data for analysis"
            
            current_candle = market_data.current_candle
            prev_candle = market_data.previous_candle
            
            # Entry logic: Fear to Greed
            if not state.mp_position_open:
                signal_type, reason = self._check_entry_signal(
                    market_data, state, prev_candle, current_candle
                )
                if signal_type == SignalType.ALERT:
                    self.state_manager.save_state(state)
                return signal_type, reason
            
            # Exit logic: Greed to Fear
            else:
                signal_type, reason = self._check_exit_signal(
                    market_data, state, prev_candle, current_candle
                )
                self.state_manager.save_state(state)
                return signal_type, reason
                
        except Exception as e:
            logger.error(f"Error analyzing {symbol}: {e}")
            return SignalType.HOLD, f"Analysis error: {str(e)}"
    
    def _check_entry_signal(
        self, 
        market_data: MarketData, 
        state: MarketState,
        prev_candle, 
        current_candle
    ) -> Tuple[SignalType, str]:
        """Check for Fear to Greed entry signals."""
        symbol = market_data.symbol
        
        # 1. Panic Volume: Previous candle volume > 1.5x average
        try:
            prev_volume_sma = market_data.previous_volume_sma20
            is_panic_volume = prev_candle.volume > (prev_volume_sma * self.psychology_config.volume_factor)
        except ValueError:
            logger.warning(f"Insufficient volume SMA data for {symbol}")
            return SignalType.HOLD, "Insufficient volume data"
        
        # 2. Absorption Wick: Lower wick > 40% of candle range
        lower_wick_percent = prev_candle.lower_wick_percent()
        is_absorption_wick = lower_wick_percent > self.psychology_config.wick_percent
        
        # 3. Confirmation: Current candle closes higher than previous
        is_confirmation = current_candle.close > prev_candle.close
        
        logger.debug(f"{symbol}: Panic Volume: {is_panic_volume}, Absorption Wick: {is_absorption_wick} ({lower_wick_percent:.2%}), Confirmation: {is_confirmation}")
        
        if is_panic_volume and is_absorption_wick and is_confirmation:
            # Enter position
            state.mp_position_open = True
            state.mp_entry_price = current_candle.close
            state.mp_highest_high_since_entry = current_candle.high
            state.mp_last_higher_low = current_candle.low
            
            reason = f"BUY (Psychology) - at {current_candle.close:.2f}"
            logger.info(f"{symbol}: {reason}")
            return SignalType.ALERT, reason
        
        return SignalType.HOLD, "No entry signal"
    
    def _check_exit_signal(
        self, 
        market_data: MarketData, 
        state: MarketState,
        prev_candle, 
        current_candle
    ) -> Tuple[SignalType, str]:
        """Check for Greed to Fear exit signals."""
        symbol = market_data.symbol
        
        # Update highest high and last higher low
        if current_candle.high > state.mp_highest_high_since_entry:
            state.mp_highest_high_since_entry = current_candle.high
            state.mp_last_higher_low = current_candle.low
        
        # Check if trade is profitable (15% minimum)
        profit_percent = calculate_profit_percent(state.mp_entry_price, current_candle.close)
        is_profitable = profit_percent >= self.psychology_config.profit_target_percent
        
        # Check exit conditions
        market_structure_broken = current_candle.close < state.mp_last_higher_low
        previous_candle_low_break = current_candle.close < prev_candle.low
        
        logger.debug(f"{symbol}: Profitable: {is_profitable} ({profit_percent:.2%}), MS Broken: {market_structure_broken}, Prev Low Break: {previous_candle_low_break}")
        
        if is_profitable and (market_structure_broken or previous_candle_low_break):
            # Exit position
            profit_percent_display = profit_percent * 100
            state.mp_position_open = False
            
            reason = f"SELL (Psychology) - at {current_candle.close:.2f} for {profit_percent_display:.2f}% profit"
            logger.info(f"{symbol}: {reason}")
            return SignalType.ALERT, reason
        
        # Still in position
        if is_profitable:
            return SignalType.HOLD, f"Holding profitable position (+{profit_percent * 100:.1f}%)"
        else:
            return SignalType.HOLD, f"Position not yet profitable ({profit_percent * 100:.1f}%)"
    
    def get_current_state(self, symbol: str) -> MarketState:
        """Get the current Market Psychology state for a symbol."""
        return self.state_manager.load_state(symbol)
    
    def reset_state(self, symbol: str) -> None:
        """Reset the Market Psychology state for a symbol."""
        self.state_manager.delete_state(symbol)
        logger.info(f"Reset Market Psychology state for {symbol}")