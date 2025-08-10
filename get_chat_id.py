#!/usr/bin/env python3
"""
Helper script to get your Telegram chat ID
"""

import requests
import json
import sys
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

def get_chat_id():
    # Get token from environment or ask user
    token = os.getenv('TELEGRAM_BOT_TOKEN')
    
    if not token:
        print("Bot token not found in .env file.")
        token = input("Please enter your bot token: ").strip()
    
    if not token:
        print("❌ No token provided. Exiting.")
        return
    
    print(f"\n✅ Using bot token: {token[:20]}...")
    
    # Get updates from Telegram
    url = f"https://api.telegram.org/bot{token}/getUpdates"
    
    try:
        print("\n📡 Fetching updates from Telegram...")
        response = requests.get(url, timeout=10)
        
        if response.status_code != 200:
            print(f"❌ Error: {response.status_code}")
            print(f"Response: {response.text}")
            return
        
        data = response.json()
        
        if not data.get("ok"):
            print(f"❌ Telegram API error: {data}")
            return
        
        updates = data.get("result", [])
        
        if not updates:
            print("\n⚠️  No messages found!")
            print("\n📱 To get your chat ID:")
            print("1. Open Telegram")
            print("2. Search for your bot by its username")
            print("3. Click 'Start' or send any message like 'Hello'")
            print("4. Run this script again")
            return
        
        print(f"\n📨 Found {len(updates)} message(s)\n")
        print("-" * 60)
        
        # Track unique chats
        seen_chats = set()
        
        for update in updates:
            if "message" in update:
                msg = update["message"]
                chat = msg.get("chat", {})
                chat_id = chat.get("id")
                
                if chat_id and chat_id not in seen_chats:
                    seen_chats.add(chat_id)
                    
                    # Determine chat type
                    chat_type = chat.get("type", "unknown")
                    
                    if chat_type == "private":
                        # Private chat with user
                        username = chat.get("username", "N/A")
                        first_name = chat.get("first_name", "")
                        last_name = chat.get("last_name", "")
                        name = f"{first_name} {last_name}".strip() or "Unknown"
                        
                        print(f"👤 PRIVATE CHAT")
                        print(f"   Chat ID: {chat_id}")
                        print(f"   Name: {name}")
                        print(f"   Username: @{username}")
                        print(f"   ✅ Use this ID in your .env file: TELEGRAM_CHAT_ID={chat_id}")
                        
                    elif chat_type in ["group", "supergroup"]:
                        # Group chat
                        title = chat.get("title", "Unknown Group")
                        
                        print(f"👥 GROUP CHAT")
                        print(f"   Chat ID: {chat_id}")
                        print(f"   Title: {title}")
                        print(f"   Type: {chat_type}")
                        print(f"   ✅ Use this ID in your .env file: TELEGRAM_CHAT_ID={chat_id}")
                    
                    # Show recent message
                    text = msg.get("text", "")
                    from_user = msg.get("from", {})
                    sender = from_user.get("username") or from_user.get("first_name", "Unknown")
                    
                    if text:
                        print(f"   Last message: '{text[:50]}...' from @{sender}")
                    
                    print("-" * 60)
        
        if seen_chats:
            print(f"\n✅ Found {len(seen_chats)} unique chat(s)")
            print("\n📝 Next steps:")
            print("1. Copy the Chat ID you want to use")
            print("2. Add it to your .env file: TELEGRAM_CHAT_ID=<chat_id>")
            print("3. Restart the Docker container:")
            print("   docker-compose restart trading-signals")
            print("\n💡 Tip: For personal use, use your private chat ID.")
            print("   For group notifications, use the group chat ID.")
        
    except requests.exceptions.RequestException as e:
        print(f"❌ Network error: {e}")
    except Exception as e:
        print(f"❌ Unexpected error: {e}")

def test_send_message():
    """Test sending a message after chat ID is configured"""
    token = os.getenv('TELEGRAM_BOT_TOKEN')
    chat_id = os.getenv('TELEGRAM_CHAT_ID')
    
    if not token or not chat_id:
        print("\n⚠️  Both TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID must be set in .env")
        return
    
    print(f"\n🧪 Testing message send to chat ID: {chat_id}")
    
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    message = "🎉 Success! Your Trading Signals bot is configured correctly.\n\n📊 You will receive trading signals here."
    
    try:
        response = requests.post(url, data={
            "chat_id": chat_id,
            "text": message,
            "parse_mode": "HTML"
        })
        
        if response.status_code == 200:
            print("✅ Test message sent successfully!")
            print("Check your Telegram for the confirmation message.")
        else:
            print(f"❌ Failed to send message: {response.text}")
            
    except Exception as e:
        print(f"❌ Error sending test message: {e}")

if __name__ == "__main__":
    print("=" * 60)
    print("🤖 TELEGRAM CHAT ID FINDER")
    print("=" * 60)
    
    # Check if chat_id is already configured
    existing_chat_id = os.getenv('TELEGRAM_CHAT_ID')
    
    if existing_chat_id:
        print(f"\n✅ Chat ID already configured: {existing_chat_id}")
        test_choice = input("\nDo you want to send a test message? (y/n): ").strip().lower()
        if test_choice == 'y':
            test_send_message()
        
        find_choice = input("\nDo you want to find other chat IDs? (y/n): ").strip().lower()
        if find_choice != 'y':
            sys.exit(0)
    
    get_chat_id()
    
    # If we found a chat ID, offer to test
    if not existing_chat_id:
        print("\n" + "=" * 60)
        input("\nAfter adding TELEGRAM_CHAT_ID to .env, press Enter to test...")
        load_dotenv(override=True)  # Reload env
        test_send_message()