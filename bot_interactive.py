#!/usr/bin/env python3
"""
Interactive Telegram Bot for Trading Signals
Allows you to interact with the bot and request reports
"""

import os
import sys
import time
import json
import requests
import threading
from datetime import datetime
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

class TradingSignalsBot:
    def __init__(self):
        self.token = os.getenv('TELEGRAM_BOT_TOKEN')
        self.chat_id = os.getenv('TELEGRAM_CHAT_ID')
        self.last_update_id = 0
        self.running = True
        
        if not self.token:
            print("❌ TELEGRAM_BOT_TOKEN not found in .env file")
            sys.exit(1)
    
    def get_updates(self):
        """Get new messages from Telegram"""
        url = f"https://api.telegram.org/bot{self.token}/getUpdates"
        params = {"offset": self.last_update_id + 1, "timeout": 10}
        
        try:
            response = requests.get(url, params=params, timeout=15)
            if response.status_code == 200:
                data = response.json()
                return data.get("result", [])
        except:
            pass
        return []
    
    def send_message(self, chat_id, text, parse_mode="HTML"):
        """Send a message to Telegram"""
        url = f"https://api.telegram.org/bot{self.token}/sendMessage"
        data = {
            "chat_id": chat_id,
            "text": text,
            "parse_mode": parse_mode
        }
        
        try:
            response = requests.post(url, data=data, timeout=10)
            return response.status_code == 200
        except:
            return False
    
    def handle_command(self, chat_id, command, username):
        """Handle bot commands"""
        command = command.lower().strip()
        
        if command == "/start":
            welcome_msg = f"""
🎉 <b>Welcome to Trading Signals Bot!</b>

Hello {username}! I'll send you trading signals and market updates.

<b>Your Chat ID:</b> <code>{chat_id}</code>

<b>Available Commands:</b>
/help - Show this help message
/status - Get current market status
/report - Request trading signals report
/signals - Get latest signals
/portfolio - Show portfolio summary
/alerts - Show active alerts only

<b>Setup Instructions:</b>
1. Copy your Chat ID: <code>{chat_id}</code>
2. Add it to your .env file:
   TELEGRAM_CHAT_ID={chat_id}
3. Restart the Docker container

💡 <i>Signals are generated automatically every hour</i>
"""
            self.send_message(chat_id, welcome_msg)
            
        elif command == "/help":
            help_msg = """
📚 <b>Trading Signals Bot Help</b>

<b>Commands:</b>
• /status - Current market status
• /report - Full trading signals report
• /signals - Latest trading signals
• /portfolio - Portfolio summary
• /alerts - Active alerts only
• /subscribe - Subscribe to notifications
• /unsubscribe - Unsubscribe from notifications

<b>Info:</b>
• Signals run hourly automatically
• BUY/SELL alerts sent immediately
• Daily reports at 9 AM & 9 PM

<b>Your Chat ID:</b> <code>{}</code>
""".format(chat_id)
            self.send_message(chat_id, help_msg)
            
        elif command == "/status":
            status_msg = f"""
📊 <b>System Status</b>

🟢 Bot: Online
📡 Chat ID: <code>{chat_id}</code>
⏰ Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

🔄 <i>Requesting live market status...</i>
<i>Run: docker-compose run --rm trading-signals-oneshot python -m trading_signals --compact-report</i>
"""
            self.send_message(chat_id, status_msg)
            
        elif command == "/report":
            self.send_message(chat_id, "📊 Generating trading signals report...")
            # In production, this would trigger the actual signal generation
            report_msg = """
📈 <b>Trading Signals Report</b>

⏰ Generated: {}

<i>To get live report, run:</i>
<code>docker-compose run --rm trading-signals-oneshot python -m trading_signals --daily-report</code>

The report will be sent to this chat.
""".format(datetime.now().strftime('%Y-%m-%d %H:%M:%S'))
            self.send_message(chat_id, report_msg)
            
        elif command == "/signals":
            signals_msg = """
📊 <b>Latest Trading Signals</b>

<i>Fetching latest signals...</i>

To generate signals manually:
<code>docker-compose run --rm trading-signals-oneshot python -m trading_signals</code>
"""
            self.send_message(chat_id, signals_msg)
            
        elif command == "/portfolio":
            portfolio_msg = """
💼 <b>Portfolio Summary</b>

<i>Fetching portfolio data...</i>

Run the market overview command:
<code>docker-compose run --rm trading-signals-oneshot python -m trading_signals --market-overview</code>
"""
            self.send_message(chat_id, portfolio_msg)
            
        elif command == "/alerts":
            alerts_msg = """
🚨 <b>Active Alerts</b>

<i>Checking for active alerts...</i>

The system will automatically send alerts when:
• BUY signals are detected
• SELL signals are triggered
• Stop-loss levels are approached
"""
            self.send_message(chat_id, alerts_msg)
            
        elif command == "/subscribe":
            self.send_message(chat_id, f"✅ Subscribed! Chat ID {chat_id} will receive all notifications.")
            
        elif command == "/unsubscribe":
            self.send_message(chat_id, "🔕 Unsubscribed from notifications.")
            
        else:
            self.send_message(chat_id, f"❓ Unknown command: {command}\nType /help for available commands.")
    
    def process_updates(self):
        """Process incoming messages"""
        while self.running:
            try:
                updates = self.get_updates()
                
                for update in updates:
                    self.last_update_id = update.get("update_id", self.last_update_id)
                    
                    if "message" in update:
                        msg = update["message"]
                        chat_id = msg["chat"]["id"]
                        text = msg.get("text", "")
                        from_user = msg.get("from", {})
                        username = from_user.get("first_name", "User")
                        
                        print(f"📨 Message from {username} (Chat ID: {chat_id}): {text}")
                        
                        if text.startswith("/"):
                            self.handle_command(chat_id, text, username)
                        else:
                            # Echo back the chat ID for non-command messages
                            response = f"""
👋 Hi {username}!

Your Chat ID is: <code>{chat_id}</code>

Add this to your .env file:
<code>TELEGRAM_CHAT_ID={chat_id}</code>

Type /help to see available commands.
"""
                            self.send_message(chat_id, response)
                
                time.sleep(1)
                
            except KeyboardInterrupt:
                self.running = False
                break
            except Exception as e:
                print(f"Error: {e}")
                time.sleep(5)
    
    def run(self):
        """Start the bot"""
        print("=" * 60)
        print("🤖 TRADING SIGNALS INTERACTIVE BOT")
        print("=" * 60)
        print(f"✅ Bot token: {self.token[:20]}...")
        
        if self.chat_id:
            print(f"✅ Default chat ID: {self.chat_id}")
        else:
            print("⚠️  No default chat ID set in .env")
        
        print("\n📡 Bot is running and listening for messages...")
        print("💡 Send a message to your bot on Telegram to get your Chat ID")
        print("Press Ctrl+C to stop\n")
        print("-" * 60)
        
        try:
            self.process_updates()
        except KeyboardInterrupt:
            print("\n\n👋 Bot stopped.")

if __name__ == "__main__":
    bot = TradingSignalsBot()
    bot.run()