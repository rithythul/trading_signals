# Scheduling Guide - Bitriel Trading Signals

Complete guide for scheduling the Bitriel Market Psychology Engine for automated execution.

## Quick Setup

### Option 1: Docker Service (Recommended)

```bash
# Start continuous monitoring (runs every hour)
docker-compose up -d trading-signals

# Start daily reporter (9 AM and 9 PM reports)
docker-compose --profile reporter up -d trading-signals-reporter

# Check status
docker-compose ps

# View logs
docker-compose logs -f trading-signals
```

### Option 2: Using run_trading.sh Script

```bash
# Edit crontab
crontab -e

# Add scheduling entries:

# Hourly during market hours (9 AM - 4 PM EST, weekdays)
0 9-16 * * 1-5 /home/user0/projects/trading/trading_signals/run_trading.sh

# Every 4 hours for crypto (24/7)
0 */4 * * * /home/user0/projects/trading/trading_signals/run_trading.sh

# Daily reports
0 9,21 * * * /home/user0/projects/trading/trading_signals/run_trading.sh daily
```

## Report Types Available

### 1. **Full Signal Analysis**
```bash
./run_trading.sh
```
- Analyzes all 13 assets
- Sends BUY/SELL alerts immediately
- Updates position tracking

### 2. **Daily Report** (Comprehensive)
```bash
./run_trading.sh daily
```
**Sample Output:**
```
📊 Trading Signals Daily Report - 2025-08-10 16:26
📈 Market Psychology Engine Analysis

🚨 ACTIVE SIGNALS (1):
  🟢 GLD $312.56 | Stop: $279.43
     └─ BUY (Psychology) - at 312.56

📌 OPEN POSITIONS (0):

⏳ MONITORING (12):
  📊 Stocks/ETFs: CDE, AGQ, SPY
  🪙 Crypto: BTC-USD, ETH-USD, SOL-USD, BNB-USD, DOT-USD, SEI-USD, NEAR-USD, MX-USD, LDO-USD

📋 SUMMARY:
  • Total Assets: 13
  • Active Signals: 1
  • Open Positions: 0
  • Monitoring: 12

🤖 Next report in 12 hours
⚡ Powered by Bitriel Market Psychology Engine
```

### 3. **Compact Report** (Quick Update)
```bash
./run_trading.sh compact
```
**Sample Output:**
```
📊 Signals Update - 16:30

🚨 ALERTS:
  🟢 GLD $313 - BUY Signal

📈 POSITIONS: None active

⏳ MONITORING: 12 others

🤖 Auto-generated report
⚡ Powered by Bitriel Market Psychology Engine
```

### 4. **Market Overview**
```bash
./run_trading.sh overview
```
- Comprehensive market analysis
- Sentiment indicators
- Asset categorization

## Asset Categories & Schedule

### 1. Cryptocurrencies (24/7)
- **Assets**: BTC-USD, ETH-USD, SOL-USD, BNB-USD, DOT-USD, SEI-USD, NEAR-USD, MX-USD, LDO-USD
- **Recommended Schedule**: Every 4-6 hours
```bash
0 */4 * * * ./run_trading.sh
```

### 2. Stocks
- **Assets**: CDE (Coeur Mining)
- **Recommended Schedule**: Market hours only
```bash
0 9-16 * * 1-5 ./run_trading.sh symbol CDE
```

### 3. ETFs
- **Assets**: AGQ (Silver), SPY (S&P 500), GLD (Gold)
- **Recommended Schedule**: Market hours only
```bash
0 9-16 * * 1-5 ./run_trading.sh
```

## Docker Compose Services

### Main Services Configuration

```yaml
services:
  # Continuous monitoring service
  trading-signals:
    UPDATE_INTERVAL: 3600  # 1 hour default
    
  # One-shot execution
  trading-signals-oneshot:
    profiles: [oneshot]
    
  # Daily reporter service
  trading-signals-reporter:
    profiles: [reporter]
    # Runs at 9 AM and 9 PM
```

### Environment Variables

Edit `.env` file:
```bash
# Core settings
TELEGRAM_BOT_TOKEN=your_bot_token
TELEGRAM_CHAT_ID=your_chat_id

# Scheduling
UPDATE_INTERVAL=3600  # seconds between runs

# Options
TEST_MODE=false
LOG_LEVEL=INFO
```

## Recommended Schedules

### Production Setup (Balanced)

```bash
# Crontab entries

# Market hours analysis (stocks/ETFs)
0 9-16 * * 1-5 /home/user0/projects/trading/trading_signals/run_trading.sh

# Crypto analysis (24/7)
0 */6 * * * /home/user0/projects/trading/trading_signals/run_trading.sh

# Daily reports
0 9 * * * /home/user0/projects/trading/trading_signals/run_trading.sh daily
0 21 * * * /home/user0/projects/trading/trading_signals/run_trading.sh compact

# Weekly overview
0 18 * * 5 /home/user0/projects/trading/trading_signals/run_trading.sh overview
```

### High-Frequency Trading

```bash
# Every 30 minutes during market hours
*/30 9-16 * * 1-5 ./run_trading.sh

# Every 2 hours for crypto
0 */2 * * * ./run_trading.sh
```

### Conservative Approach

```bash
# Twice daily for all assets
0 9,15 * * * ./run_trading.sh

# Daily summary
0 20 * * * ./run_trading.sh daily
```

## Systemd Service Setup

Create `/etc/systemd/system/bitriel-trading.service`:

```ini
[Unit]
Description=Bitriel Trading Signals Service
After=network-online.target docker.service
Requires=docker.service

[Service]
Type=simple
User=user0
WorkingDirectory=/home/user0/projects/trading/trading_signals
ExecStart=/usr/bin/docker-compose up trading-signals
Restart=always
RestartSec=60
StandardOutput=append:/var/log/bitriel-trading.log
StandardError=append:/var/log/bitriel-trading-error.log

[Install]
WantedBy=multi-user.target
```

Enable and start:
```bash
sudo systemctl daemon-reload
sudo systemctl enable bitriel-trading
sudo systemctl start bitriel-trading
sudo systemctl status bitriel-trading
```

## Cloud Deployment Scheduling

### AWS EventBridge

```bash
# Create scheduled rule
aws events put-rule \
  --name bitriel-signals-hourly \
  --schedule-expression "rate(1 hour)" \
  --description "Bitriel Market Psychology Engine hourly signals"

# Add ECS task target
aws events put-targets \
  --rule bitriel-signals-hourly \
  --targets "Arn=arn:aws:ecs:region:account:task-definition/trading-signals"
```

### Google Cloud Scheduler

```bash
# Create job for hourly execution
gcloud scheduler jobs create http bitriel-signals \
  --schedule="0 * * * *" \
  --uri=https://your-cloud-run-url \
  --http-method=POST \
  --headers="Content-Type=application/json" \
  --message-body='{"command":"generate-signals"}'
```

### GitHub Actions

`.github/workflows/trading-signals.yml`:
```yaml
name: Bitriel Trading Signals

on:
  schedule:
    - cron: '0 */4 * * *'  # Every 4 hours
  workflow_dispatch:

jobs:
  generate-signals:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      
      - name: Generate Trading Signals
        env:
          TELEGRAM_BOT_TOKEN: ${{ secrets.TELEGRAM_BOT_TOKEN }}
          TELEGRAM_CHAT_ID: ${{ secrets.TELEGRAM_CHAT_ID }}
        run: |
          docker build -t trading-signals .
          docker run --rm \
            -e TELEGRAM_BOT_TOKEN \
            -e TELEGRAM_CHAT_ID \
            trading-signals python -m trading_signals
```

## Monitoring & Health Checks

### Automated Health Monitoring

```bash
# Add to crontab
*/10 * * * * /home/user0/projects/trading/trading_signals/health_check.sh
```

Create `health_check.sh`:
```bash
#!/bin/bash
if ! docker-compose ps | grep -q "Up"; then
    echo "Bitriel Trading Signals service is down!" | \
    curl -X POST "https://api.telegram.org/bot$TELEGRAM_BOT_TOKEN/sendMessage" \
         -d "chat_id=$TELEGRAM_CHAT_ID" \
         -d "text=⚠️ Service Alert: Trading Signals is down!"
fi
```

### Log Management

```bash
# Rotate logs weekly
0 0 * * 0 find /home/user0/projects/trading/trading_signals/logs \
  -name "*.log" -mtime +7 -delete

# Archive old state files
0 0 1 * * tar -czf /backup/trading-states-$(date +%Y%m).tar.gz \
  /home/user0/projects/trading/trading_signals/data/*.json
```

## Performance Optimization

### API Rate Limiting

Yahoo Finance has rate limits. Optimize by:
- Batching symbol requests
- Caching recent data
- Staggering update times

### Resource Management

```bash
# Monitor Docker resources
docker stats trading-signals

# Limit container resources in docker-compose.yml
deploy:
  resources:
    limits:
      cpus: '0.5'
      memory: 512M
```

## Troubleshooting

### Common Issues

1. **No Telegram messages**
```bash
# Test connection
./run_trading.sh telegram-test

# Check logs
docker-compose logs --tail=50 trading-signals
```

2. **Service not running**
```bash
# Check Docker status
docker-compose ps

# Restart service
docker-compose restart trading-signals
```

3. **Cron not executing**
```bash
# Check cron logs
grep CRON /var/log/syslog

# Verify cron syntax
crontab -l
```

## Best Practices

1. **Start with lower frequency** (every 4-6 hours) and increase as needed
2. **Use different schedules** for different asset classes
3. **Monitor API usage** to avoid rate limiting
4. **Set up alerts** for service failures
5. **Keep logs** for at least 7 days for debugging
6. **Test manually** before automating
7. **Use compact reports** for frequent updates
8. **Reserve daily reports** for comprehensive analysis

## Support

For scheduling assistance:
- Check logs: `docker-compose logs -f trading-signals`
- Test commands: `./run_trading.sh test`
- Verify cron: https://crontab.guru
- Monitor resources: `docker stats`

---
*⚡ Powered by Bitriel Market Psychology Engine*