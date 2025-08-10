"""
LLM-powered Trading Signal Analyzer
Enhances trading reports with AI-generated insights and analysis.
"""

import logging
import requests
import json
from typing import List, Dict, Optional
from datetime import datetime

from ..data.models import TradingSignal, SignalType
from ..config.settings import get_settings

logger = logging.getLogger(__name__)


class LLMAnalyzer:
    """Local LLM integration for enhanced trading signal analysis."""
    
    def __init__(self, model_name: str = "qwen2.5-coder:7b"):
        self.settings = get_settings()
        self.model_name = model_name
        # Try Docker service first, fallback to localhost
        self.base_url = "http://trading-ollama:11434" if self._is_docker_env() else "http://localhost:11434"
        self.enabled = self._check_ollama_availability()
        
        if not self.enabled:
            logger.warning("Ollama not available - LLM analysis disabled")
        else:
            logger.info(f"LLM Analyzer initialized with model: {model_name}")
    
    def _check_ollama_availability(self) -> bool:
        """Check if Ollama service is available."""
        try:
            response = requests.get(f"{self.base_url}/api/tags", timeout=5)
            return response.status_code == 200
        except requests.exceptions.RequestException:
            return False
    
    def enhance_signal_report(self, signals: List[TradingSignal]) -> str:
        """Generate AI-enhanced analysis of trading signals."""
        if not self.enabled or not signals:
            return ""
        
        try:
            # Prepare market context for LLM
            market_context = self._prepare_market_context(signals)
            
            # Generate AI insights
            analysis = self._generate_market_analysis(market_context)
            
            if analysis:
                return analysis
            else:
                return ""
                
        except Exception as e:
            logger.error(f"LLM analysis failed: {e}")
            return ""
    
    def _prepare_market_context(self, signals: List[TradingSignal]) -> Dict:
        """Prepare structured market data for LLM analysis."""
        alerts = [s for s in signals if s.signal_type == SignalType.ALERT]
        holds = [s for s in signals if s.signal_type == SignalType.HOLD]
        
        # Categorize signals
        buy_signals = [s for s in alerts if "BUY" in s.reason]
        sell_signals = [s for s in alerts if "SELL" in s.reason]
        positions = [s for s in holds if "profitable" in s.reason]
        monitoring = [s for s in holds if "No entry signal" in s.reason]
        
        # Extract market metrics for observation mode
        context = {
            "timestamp": datetime.now().isoformat(),
            "total_assets": len(signals),
            "market_opportunities": {
                "buy_count": len(buy_signals),
                "sell_count": len(sell_signals),
                "buy_assets": [{"symbol": s.symbol, "price": s.current_price, 
                              "reason": s.reason} for s in buy_signals],
                "sell_assets": [{"symbol": s.symbol, "price": s.current_price, 
                               "reason": s.reason} for s in sell_signals]
            },
            "monitoring": {
                "hold_count": len(holds),
                "monitoring_count": len(monitoring)
            },
            "market_composition": {
                "crypto_count": len([s for s in signals if "-USD" in s.symbol]),
                "traditional_count": len([s for s in signals if "-USD" not in s.symbol])
            }
        }
        
        return context
    
    def _generate_market_analysis(self, context: Dict) -> Optional[str]:
        """Generate AI analysis using local LLM."""
        prompt = self._build_analysis_prompt(context)
        
        try:
            response = requests.post(
                f"{self.base_url}/api/generate",
                json={
                    "model": self.model_name,
                    "prompt": prompt,
                    "stream": False,
                    "options": {
                        "temperature": 0.3,
                        "top_p": 0.9,
                        "max_tokens": 500
                    }
                },
                timeout=60
            )
            
            if response.status_code == 200:
                result = response.json()
                analysis = result.get("response", "").strip()
                
                # Clean and format for Telegram
                analysis = self._format_for_telegram(analysis)
                return analysis
            else:
                logger.error(f"LLM API error: {response.status_code}")
                return None
                
        except requests.exceptions.RequestException as e:
            logger.error(f"LLM request failed: {e}")
            return None
    
    def _build_analysis_prompt(self, context: Dict) -> str:
        """Build analysis prompt for the LLM."""
        buy_count = context["market_opportunities"]["buy_count"]
        sell_count = context["market_opportunities"]["sell_count"]
        total_assets = context["total_assets"]
        hold_count = context["monitoring"]["hold_count"]
        
        buy_assets = [asset["symbol"] for asset in context["market_opportunities"]["buy_assets"]]
        sell_assets = [asset["symbol"] for asset in context["market_opportunities"]["sell_assets"]]
        
        # Extract specific asset details for deeper analysis
        buy_details = []
        for asset in context["market_opportunities"]["buy_assets"]:
            if "Short-term" in asset["reason"]:
                buy_details.append(f"{asset['symbol']} (short-term opportunity)")
            elif "Long-term" in asset["reason"]:
                buy_details.append(f"{asset['symbol']} (long-term play)")
            else:
                buy_details.append(f"{asset['symbol']} (medium-term)")
                
        sell_details = []
        for asset in context["market_opportunities"]["sell_assets"]:
            if "Short-term" in asset["reason"]:
                sell_details.append(f"{asset['symbol']} (quick exit)")
            elif "Long-term" in asset["reason"]:
                sell_details.append(f"{asset['symbol']} (position close)")
            else:
                sell_details.append(f"{asset['symbol']} (take profit)")
        
        prompt = f"""You are a professional trading analyst. Analyze this market snapshot and provide clear, actionable insights for traders.

Current Market State:
- Total Assets Monitored: {total_assets}
- Active Buy Signals: {buy_count} ({', '.join(buy_details) if buy_details else 'None'})
- Active Sell Signals: {sell_count} ({', '.join(sell_details) if sell_details else 'None'})
- Monitoring: {hold_count} assets
- Market Mix: {context["market_composition"]["crypto_count"]} crypto, {context["market_composition"]["traditional_count"]} traditional

Task: Provide a 3-4 sentence analysis covering:
1. Market sentiment assessment 
2. Specific actionable recommendation
3. Risk/timing consideration

Focus on clarity and practical trading guidance. Be direct and specific about what traders should consider doing."""

        return prompt
    
    def _format_for_telegram(self, analysis: str) -> str:
        """Format LLM analysis for Telegram HTML."""
        if not analysis:
            return ""
        
        # Clean up the analysis and structure it better
        lines = analysis.split('\n')
        formatted_lines = []
        section_count = 1
        
        for line in lines:
            line = line.strip()
            if line:
                # Check if it's a clear section (sentence-level analysis)
                if ('sentiment' in line.lower() or 'assessment' in line.lower()) and section_count == 1:
                    formatted_lines.append(f"<b>📊 Market Sentiment:</b>")
                    formatted_lines.append(f"  {line}")
                    formatted_lines.append("")
                    section_count += 1
                elif ('recommendation' in line.lower() or 'actionable' in line.lower()) and section_count == 2:
                    formatted_lines.append(f"<b>💡 Trading Recommendation:</b>")
                    formatted_lines.append(f"  {line}")
                    formatted_lines.append("")
                    section_count += 1
                elif ('risk' in line.lower() or 'timing' in line.lower()) and section_count == 3:
                    formatted_lines.append(f"<b>⚠️ Risk & Timing:</b>")
                    formatted_lines.append(f"  {line}")
                    section_count += 1
                else:
                    # Generic formatting for sentences
                    if any(keyword in line.lower() for keyword in ['bullish', 'bearish', 'opportunity', 'caution']):
                        line = f"<i>{line}</i>"
                    formatted_lines.append(f"  {line}")
        
        return '\n'.join(formatted_lines) if formatted_lines else analysis
    
    def generate_signal_context(self, signal: TradingSignal) -> str:
        """Generate contextual explanation for a specific signal."""
        if not self.enabled:
            return ""
        
        try:
            prompt = f"""Explain this trading signal in 1-2 sentences for a trader:

Asset: {signal.symbol}
Signal Type: {signal.signal_type.value}
Current Price: ${signal.current_price:,.2f}
Stop Loss: ${signal.advisory_stop_loss:,.2f}
Reason: {signal.reason}

Provide a brief, clear explanation of what this signal means and why it occurred."""

            response = requests.post(
                f"{self.base_url}/api/generate",
                json={
                    "model": self.model_name,
                    "prompt": prompt,
                    "stream": False,
                    "options": {
                        "temperature": 0.2,
                        "max_tokens": 100
                    }
                },
                timeout=20
            )
            
            if response.status_code == 200:
                result = response.json()
                explanation = result.get("response", "").strip()
                return explanation[:200]  # Limit length
            
        except Exception as e:
            logger.error(f"Signal context generation failed: {e}")
        
        return ""
    
    def health_check(self) -> Dict[str, any]:
        """Check LLM service health."""
        try:
            response = requests.get(f"{self.base_url}/api/tags", timeout=5)
            if response.status_code == 200:
                models = response.json().get("models", [])
                model_exists = any(model.get("name") == self.model_name for model in models)
                
                return {
                    "status": "healthy",
                    "model_available": model_exists,
                    "model_name": self.model_name,
                    "available_models": [m.get("name") for m in models]
                }
            else:
                return {"status": "unhealthy", "error": "API not responding"}
                
        except Exception as e:
            return {"status": "error", "error": str(e)}
    
    def _is_docker_env(self) -> bool:
        """Check if running in Docker environment."""
        try:
            import os
            return os.path.exists('/.dockerenv') or 'HOSTNAME' in os.environ
        except Exception:
            return False