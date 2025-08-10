from abc import ABC, abstractmethod
from typing import List
from ..data.models import TradingSignal


class NotificationService(ABC):
    """Abstract base class for notification services."""
    
    @abstractmethod
    def send_signals(self, signals: List[TradingSignal]) -> bool:
        """
        Send trading signals via the notification service.
        
        Args:
            signals: List of TradingSignal objects
            
        Returns:
            True if successful, False otherwise
        """
        pass
    
    @abstractmethod
    def send_message(self, message: str) -> bool:
        """
        Send a custom message via the notification service.
        
        Args:
            message: Message to send
            
        Returns:
            True if successful, False otherwise
        """
        pass
    
    @abstractmethod
    def test_connection(self) -> bool:
        """
        Test if the notification service is working.
        
        Returns:
            True if connection is successful, False otherwise
        """
        pass