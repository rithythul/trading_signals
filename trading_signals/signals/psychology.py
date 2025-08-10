import logging
from typing import Optional, Tuple
from datetime import datetime

from ..config.settings import get_settings
from ..data.models import MarketData, SignalType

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
    
    def analyze_symbol(self, market_data: MarketData) -> Tuple[SignalType, str]:
        """
        Analyze market data for pure observation signals (no position tracking).
        
        Args:
            market_data: Market data for the symbol
            
        Returns:
            Tuple of (SignalType, reason_string)
        """
        symbol = market_data.symbol
        
        try:
            if len(market_data.candles) < 2:
                return SignalType.HOLD, "Insufficient data for analysis"
            
            current_candle = market_data.current_candle
            prev_candle = market_data.previous_candle
            
            # Check for BUY opportunity (Fear to Greed transition)
            signal_type, reason = self._check_buy_opportunity(
                market_data, prev_candle, current_candle
            )
            if signal_type == SignalType.ALERT:
                return signal_type, reason
            
            # Check for SELL opportunity (Greed to Fear transition)  
            signal_type, reason = self._check_sell_opportunity(
                market_data, prev_candle, current_candle
            )
            if signal_type == SignalType.ALERT:
                return signal_type, reason
                
            # Default: Hold/Monitor
            return SignalType.HOLD, "No clear signal - monitor market"
                
        except Exception as e:
            logger.error(f"Error analyzing {symbol}: {e}")
            return SignalType.HOLD, f"Analysis error: {str(e)}"
    
    def _check_buy_opportunity(
        self, 
        market_data: MarketData, 
        prev_candle, 
        current_candle
    ) -> Tuple[SignalType, str]:
        """Check for Fear to Greed transition (BUY opportunity)."""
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
            # Determine time horizon based on asset type and volatility
            time_horizon = self._get_time_horizon(symbol, market_data)
            reason = f"BUY Signal - Fear to Greed transition detected at ${current_candle.close:.2f} ({time_horizon})"
            logger.info(f"{symbol}: {reason}")
            return SignalType.ALERT, reason
        
        return SignalType.HOLD, "No buy opportunity"
    
    def _check_sell_opportunity(
        self, 
        market_data: MarketData, 
        prev_candle, 
        current_candle
    ) -> Tuple[SignalType, str]:
        """Check for Greed to Fear transition (SELL opportunity)."""
        symbol = market_data.symbol
        
        # Look for signs of market exhaustion and reversal
        
        # 1. Price momentum reversal indicators
        is_price_declining = current_candle.close < prev_candle.close
        
        # 2. Upper wick analysis (selling pressure at highs)
        upper_wick_percent = current_candle.upper_wick_percent()
        has_rejection_wick = upper_wick_percent > self.psychology_config.wick_percent
        
        # 3. Volume exhaustion (lower volume on potential top)
        try:
            # Use simple volume comparison if SMA not available
            if hasattr(market_data, 'current_volume_sma20'):
                current_volume_sma = market_data.current_volume_sma20
                is_volume_declining = current_candle.volume < (current_volume_sma * 0.8)  # 20% below average
            else:
                # Fallback: compare with previous candle volume
                is_volume_declining = current_candle.volume < prev_candle.volume
        except Exception as e:
            logger.warning(f"Volume analysis error for {symbol}: {e}")
            is_volume_declining = False
        
        # 4. Check if asset is near recent highs (potential distribution zone)
        try:
            recent_candles = market_data.candles[-10:] if len(market_data.candles) >= 10 else market_data.candles
            recent_high = max(candle.high for candle in recent_candles)
            near_recent_high = current_candle.high >= (recent_high * 0.95)  # Within 5% of recent high
        except (ValueError, IndexError) as e:
            logger.warning(f"Recent high calculation error for {symbol}: {e}")
            near_recent_high = False
        
        logger.debug(f"{symbol}: Price Declining: {is_price_declining}, Rejection Wick: {has_rejection_wick} ({upper_wick_percent:.2%}), Volume Declining: {is_volume_declining}, Near High: {near_recent_high}")
        
        if is_price_declining and has_rejection_wick and near_recent_high:
            # Determine time horizon based on asset type and market conditions
            time_horizon = self._get_time_horizon(symbol, market_data)
            reason = f"SELL Signal - Greed to Fear transition detected at ${current_candle.close:.2f} ({time_horizon})"
            logger.info(f"{symbol}: {reason}")
            return SignalType.ALERT, reason
        
        return SignalType.HOLD, "No sell opportunity"
    
    def get_market_sentiment(self, market_data: MarketData) -> str:
        """Get current market sentiment description for observational purposes."""
        try:
            current_candle = market_data.current_candle
            prev_candle = market_data.previous_candle
            
            # Basic sentiment indicators
            price_action = "bullish" if current_candle.close > prev_candle.close else "bearish"
            
            # Volume analysis
            try:
                volume_sma = market_data.current_volume_sma20
                volume_status = "high" if current_candle.volume > volume_sma else "normal"
            except:
                volume_status = "unknown"
            
            # Price vs SMA
            try:
                sma_position = "above" if current_candle.close > market_data.current_sma20 else "below"
                return f"Market sentiment: {price_action} with {volume_status} volume, trading {sma_position} SMA20"
            except:
                return f"Market sentiment: {price_action} with {volume_status} volume"
                
        except Exception as e:
            return f"Unable to determine sentiment: {e}"
    
    def _get_time_horizon(self, symbol: str, market_data: MarketData) -> str:
        """Determine time horizon based on asset type, volatility, and market conditions."""
        try:
            current_candle = market_data.current_candle
            
            # Asset type classification
            is_crypto = "-USD" in symbol
            is_etf = symbol in ["SPY", "GLD", "AGQ"]
            is_stock = not is_crypto and not is_etf
            
            # Volatility analysis (using trailing stop as proxy)
            from ..config.symbols import get_trailing_stop_percent
            trailing_stop = get_trailing_stop_percent(symbol)
            risk_percent = (1 - trailing_stop) * 100
            
            # Volume intensity
            try:
                volume_sma = market_data.previous_volume_sma20
                volume_intensity = current_candle.volume / volume_sma if volume_sma > 0 else 1
            except:
                volume_intensity = 1
            
            # Price momentum intensity
            prev_candle = market_data.previous_candle
            momentum = abs((current_candle.close - prev_candle.close) / prev_candle.close) * 100
            
            # Time horizon decision logic
            
            # SHORT TERM (1-7 days): High volatility + high momentum + crypto
            if (is_crypto and risk_percent >= 20 and momentum > 2.0) or volume_intensity > 3:
                return "Short-term"
            
            # LONG TERM (3-12 months): Low volatility + stable assets + gradual moves  
            elif (is_etf and risk_percent <= 15 and momentum < 1.0) or symbol == "SPY":
                return "Long-term"
            
            # MEDIUM TERM (1-8 weeks): Everything else
            else:
                return "Medium-term"
                
        except Exception as e:
            logger.warning(f"Could not determine time horizon for {symbol}: {e}")
            # Default based on asset type
            if "-USD" in symbol:
                return "Short-term"  # Crypto default
            elif symbol in ["SPY", "GLD"]:
                return "Long-term"   # Stable ETF default
            else:
                return "Medium-term" # General default
    
