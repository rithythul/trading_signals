import os
import yaml
from pathlib import Path
from typing import Dict, Any, Optional
from pydantic import BaseModel, Field
from dotenv import load_dotenv


class SymbolConfig(BaseModel):
    name: str
    trailing_stop_percent: float = Field(gt=0, lt=1)


class PsychologyEngineConfig(BaseModel):
    profit_target_percent: float = Field(default=0.15, gt=0)
    volume_factor: float = Field(default=1.5, gt=1)
    wick_percent: float = Field(default=0.4, gt=0, lt=1)


class DataConfig(BaseModel):
    fetch_period: str = "60d"
    fetch_interval: str = "1h"
    min_candles: int = Field(default=20, gt=0)
    sma_period: int = Field(default=20, gt=0)


class LoggingConfig(BaseModel):
    log_file: str = "multi_symbol_signals.log"
    max_file_size_mb: int = Field(default=10, gt=0)
    backup_count: int = Field(default=5, ge=0)


class TelegramConfig(BaseModel):
    enabled: bool = True
    parse_mode: str = "HTML"


class ConsoleConfig(BaseModel):
    enabled: bool = True


class NotificationConfig(BaseModel):
    telegram: TelegramConfig = TelegramConfig()
    console: ConsoleConfig = ConsoleConfig()


class Config(BaseModel):
    symbols: Dict[str, SymbolConfig]
    psychology_engine: PsychologyEngineConfig = PsychologyEngineConfig()
    data: DataConfig = DataConfig()
    logging: LoggingConfig = LoggingConfig()
    notifications: NotificationConfig = NotificationConfig()


class Settings:
    def __init__(self, config_path: Optional[str] = None):
        load_dotenv()
        
        if config_path is None:
            config_path = Path(__file__).parent.parent.parent / "config" / "config.yaml"
        
        self._load_config(config_path)
        self._load_env_vars()
    
    def _load_config(self, config_path: Path):
        with open(config_path, 'r') as f:
            config_data = yaml.safe_load(f)
        
        self.config = Config(**config_data)
    
    def _load_env_vars(self):
        self.telegram_bot_token = os.getenv("TELEGRAM_BOT_TOKEN")
        self.telegram_chat_id = os.getenv("TELEGRAM_CHAT_ID")
        self.log_level = os.getenv("LOG_LEVEL", "INFO")
        self.data_path = os.getenv("DATA_PATH", os.path.expanduser("~/.trading_signals"))
        self.test_mode = os.getenv("TEST_MODE", "false").lower() == "true"
    
    @property
    def symbols_config(self) -> Dict[str, SymbolConfig]:
        return self.config.symbols
    
    @property
    def psychology_config(self) -> PsychologyEngineConfig:
        return self.config.psychology_engine
    
    @property
    def data_config(self) -> DataConfig:
        return self.config.data
    
    @property
    def logging_config(self) -> LoggingConfig:
        return self.config.logging
    
    @property
    def notification_config(self) -> NotificationConfig:
        return self.config.notifications


_settings_instance = None

def get_settings() -> Settings:
    global _settings_instance
    if _settings_instance is None:
        _settings_instance = Settings()
    return _settings_instance