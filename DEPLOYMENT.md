# Deployment Guide

Complete guide for deploying the Trading Signals system in various environments.

## Table of Contents

1. [Docker Deployment](#docker-deployment)
2. [Cloud Deployment](#cloud-deployment)
3. [Telegram Bot Setup](#telegram-bot-setup)
4. [Production Best Practices](#production-best-practices)
5. [Monitoring & Maintenance](#monitoring--maintenance)

## Docker Deployment

### Prerequisites

- Docker Engine 20.10+
- Docker Compose 1.29+
- 1GB RAM minimum
- 2GB disk space

### Quick Start

```bash
# 1. Clone repository
git clone <repository-url>
cd trading_signals

# 2. Create environment file
cp .env.example .env

# 3. Edit .env with your credentials
nano .env

# 4. Build Docker image
docker-compose build

# 5. Start services
docker-compose up -d trading-signals
```

### Docker Services

#### 1. Main Trading Service (Hourly Analysis)

```bash
# Start continuous monitoring
docker-compose up -d trading-signals

# Check status
docker-compose ps trading-signals

# View logs
docker-compose logs -f trading-signals

# Stop service
docker-compose stop trading-signals
```

#### 2. One-Shot Analysis

```bash
# Run single analysis
docker-compose --profile oneshot up trading-signals-oneshot

# Test mode (no Telegram)
docker-compose --profile oneshot run --rm trading-signals-oneshot \
  python -m trading_signals --test
```

#### 3. Daily Reporter

```bash
# Start daily reporter (9 AM and 9 PM)
docker-compose --profile reporter up -d trading-signals-reporter

# Send manual daily report
docker-compose run --rm trading-signals-oneshot \
  python -m trading_signals --daily-report
```

### Docker Configuration

#### Update Interval

Control how often signals are generated:

```bash
# .env file
UPDATE_INTERVAL=3600  # Default: 1 hour (3600 seconds)
UPDATE_INTERVAL=1800  # Every 30 minutes
UPDATE_INTERVAL=7200  # Every 2 hours
```

#### Resource Limits

Add to `docker-compose.yml`:

```yaml
services:
  trading-signals:
    # ... existing config ...
    deploy:
      resources:
        limits:
          cpus: '0.5'
          memory: 512M
        reservations:
          cpus: '0.25'
          memory: 256M
```

## Cloud Deployment

### AWS ECS/Fargate

1. **Build and push image to ECR**:
```bash
# Authenticate Docker to ECR
aws ecr get-login-password --region us-east-1 | \
  docker login --username AWS --password-stdin \
  [account-id].dkr.ecr.us-east-1.amazonaws.com

# Build and tag
docker build -t trading-signals .
docker tag trading-signals:latest \
  [account-id].dkr.ecr.us-east-1.amazonaws.com/trading-signals:latest

# Push to ECR
docker push [account-id].dkr.ecr.us-east-1.amazonaws.com/trading-signals:latest
```

2. **Create ECS Task Definition**:
```json
{
  "family": "trading-signals",
  "taskRoleArn": "arn:aws:iam::[account-id]:role/ecsTaskRole",
  "executionRoleArn": "arn:aws:iam::[account-id]:role/ecsTaskExecutionRole",
  "networkMode": "awsvpc",
  "requiresCompatibilities": ["FARGATE"],
  "cpu": "256",
  "memory": "512",
  "containerDefinitions": [{
    "name": "trading-signals",
    "image": "[account-id].dkr.ecr.us-east-1.amazonaws.com/trading-signals:latest",
    "environment": [
      {"name": "TELEGRAM_BOT_TOKEN", "value": "from-secrets-manager"},
      {"name": "TELEGRAM_CHAT_ID", "value": "from-secrets-manager"}
    ],
    "logConfiguration": {
      "logDriver": "awslogs",
      "options": {
        "awslogs-group": "/ecs/trading-signals",
        "awslogs-region": "us-east-1",
        "awslogs-stream-prefix": "ecs"
      }
    }
  }]
}
```

3. **Schedule with EventBridge**:
```bash
# Create scheduled rule (hourly)
aws events put-rule \
  --name trading-signals-hourly \
  --schedule-expression "rate(1 hour)"
```

### Google Cloud Run

1. **Build and push to Container Registry**:
```bash
# Configure Docker for GCR
gcloud auth configure-docker

# Build and push
docker build -t gcr.io/[project-id]/trading-signals .
docker push gcr.io/[project-id]/trading-signals
```

2. **Deploy to Cloud Run**:
```bash
gcloud run deploy trading-signals \
  --image gcr.io/[project-id]/trading-signals \
  --platform managed \
  --region us-central1 \
  --set-env-vars TELEGRAM_BOT_TOKEN=$TELEGRAM_BOT_TOKEN \
  --set-env-vars TELEGRAM_CHAT_ID=$TELEGRAM_CHAT_ID
```

3. **Schedule with Cloud Scheduler**:
```bash
gcloud scheduler jobs create http trading-signals-hourly \
  --schedule="0 * * * *" \
  --uri=[CLOUD_RUN_URL] \
  --http-method=GET
```

### Kubernetes (K8s)

1. **Create ConfigMap**:
```yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: trading-signals-config
data:
  config.yaml: |
    # Paste your config.yaml content here
```

2. **Create Secret**:
```bash
kubectl create secret generic trading-signals-secrets \
  --from-literal=telegram-bot-token=$TELEGRAM_BOT_TOKEN \
  --from-literal=telegram-chat-id=$TELEGRAM_CHAT_ID
```

3. **Deploy CronJob**:
```yaml
apiVersion: batch/v1
kind: CronJob
metadata:
  name: trading-signals
spec:
  schedule: "0 * * * *"  # Hourly
  jobTemplate:
    spec:
      template:
        spec:
          containers:
          - name: trading-signals
            image: trading-signals:latest
            env:
            - name: TELEGRAM_BOT_TOKEN
              valueFrom:
                secretKeyRef:
                  name: trading-signals-secrets
                  key: telegram-bot-token
            - name: TELEGRAM_CHAT_ID
              valueFrom:
                secretKeyRef:
                  name: trading-signals-secrets
                  key: telegram-chat-id
            volumeMounts:
            - name: config
              mountPath: /app/config
            - name: data
              mountPath: /app/data
          volumes:
          - name: config
            configMap:
              name: trading-signals-config
          - name: data
            persistentVolumeClaim:
              claimName: trading-signals-pvc
          restartPolicy: OnFailure
```

## Telegram Bot Setup

### Step-by-Step Bot Creation

1. **Create Bot with BotFather**:
```
1. Open Telegram
2. Search: @BotFather
3. Send: /newbot
4. Name: "My Trading Signals"
5. Username: my_trading_signals_bot
6. Save token: 1234567890:ABCdefGHIjklMNOpqrsTUVwxyz
```

2. **Configure Bot Settings**:
```
1. Send to BotFather: /mybots
2. Select your bot
3. Edit Bot > Edit Commands
4. Add commands:
   start - Start receiving signals
   status - Check current positions
   help - Get help information
```

### Getting Chat ID

#### Method 1: API URL
```bash
# 1. Send message to your bot
# 2. Get updates
curl https://api.telegram.org/bot[YOUR_TOKEN]/getUpdates

# 3. Find chat ID in response:
# "chat":{"id":123456789}
```

#### Method 2: Python Script
```python
import requests

TOKEN = "YOUR_BOT_TOKEN"
url = f"https://api.telegram.org/bot{TOKEN}/getUpdates"
response = requests.get(url)
data = response.json()

for update in data["result"]:
    chat_id = update["message"]["chat"]["id"]
    print(f"Chat ID: {chat_id}")
```

#### Method 3: Using Bot
```bash
# Run the test command
python -m trading_signals --test-telegram

# Check console output for chat ID
```

### Group Chat Setup

1. **Create Group**:
   - Create new Telegram group
   - Add your bot as admin

2. **Get Group Chat ID**:
   - Send message in group
   - Use API URL method above
   - Group IDs are negative (e.g., -1001234567890)

3. **Configure Permissions**:
   - Group Settings > Administrators
   - Add bot with "Post Messages" permission

## Production Best Practices

### 1. Security

#### Environment Variables
```bash
# Never commit .env files
echo ".env" >> .gitignore

# Use secrets management
# AWS Secrets Manager
aws secretsmanager create-secret \
  --name trading-signals/telegram \
  --secret-string '{"token":"...", "chat_id":"..."}'

# HashiCorp Vault
vault kv put secret/trading-signals \
  telegram_token="..." \
  telegram_chat_id="..."
```

#### Network Security
```yaml
# docker-compose.yml
services:
  trading-signals:
    networks:
      - internal
    security_opt:
      - no-new-privileges:true
    read_only: true
    tmpfs:
      - /tmp

networks:
  internal:
    driver: bridge
    internal: true
```

### 2. High Availability

#### Multi-Region Deployment
```bash
# Deploy to multiple regions
regions=("us-east-1" "eu-west-1" "ap-southeast-1")
for region in "${regions[@]}"; do
  docker-compose -f docker-compose.$region.yml up -d
done
```

#### Backup Strategy
```bash
# Backup state files
#!/bin/bash
BACKUP_DIR="/backups/trading-signals/$(date +%Y%m%d)"
mkdir -p $BACKUP_DIR
cp -r ./data/* $BACKUP_DIR/
tar -czf $BACKUP_DIR.tar.gz $BACKUP_DIR
rm -rf $BACKUP_DIR

# Upload to S3
aws s3 cp $BACKUP_DIR.tar.gz s3://my-backups/trading-signals/
```

### 3. Performance Optimization

#### Caching
```python
# Add to config.yaml
cache:
  redis_url: "redis://localhost:6379"
  ttl: 300  # 5 minutes
```

#### Rate Limiting
```yaml
# docker-compose.yml
services:
  redis:
    image: redis:alpine
    volumes:
      - redis-data:/data
    command: redis-server --appendonly yes
```

## Monitoring & Maintenance

### 1. Health Checks

#### Docker Health Check
```dockerfile
# Add to Dockerfile
HEALTHCHECK --interval=5m --timeout=10s --retries=3 \
  CMD python -m trading_signals --config-test || exit 1
```

#### External Monitoring
```bash
# Uptime monitoring with curl
*/5 * * * * curl -f http://localhost:8080/health || \
  echo "Trading Signals Down" | mail -s "Alert" admin@example.com
```

### 2. Logging

#### Centralized Logging
```yaml
# docker-compose.yml
services:
  trading-signals:
    logging:
      driver: "json-file"
      options:
        max-size: "10m"
        max-file: "3"
        labels: "service=trading-signals"
```

#### Log Aggregation
```bash
# Send to ELK Stack
docker run -d \
  --name filebeat \
  -v /var/lib/docker/containers:/var/lib/docker/containers:ro \
  -v /var/run/docker.sock:/var/run/docker.sock:ro \
  elastic/filebeat:7.15.0
```

### 3. Metrics

#### Prometheus Integration
```yaml
# prometheus.yml
scrape_configs:
  - job_name: 'trading-signals'
    static_configs:
      - targets: ['trading-signals:9090']
```

#### Custom Metrics
```python
# Add to application
from prometheus_client import Counter, Histogram

signals_generated = Counter('trading_signals_generated_total', 
                           'Total signals generated',
                           ['symbol', 'signal_type'])

processing_time = Histogram('trading_signal_processing_seconds',
                           'Time to process signals')
```

### 4. Alerting

#### Telegram Alerts
```bash
# Alert on failures
if ! docker-compose ps | grep -q "Up"; then
  curl -X POST "https://api.telegram.org/bot$TOKEN/sendMessage" \
    -d "chat_id=$CHAT_ID" \
    -d "text=⚠️ Trading Signals service is down!"
fi
```

#### PagerDuty Integration
```python
import pdpyras

def alert_on_critical_error(error):
    session = pdpyras.APISession(api_key)
    session.trigger_incident(
        service_id="trading-signals",
        title=f"Critical Error: {error}",
        details={"error": str(error)}
    )
```

## Troubleshooting

### Common Issues

1. **Container Keeps Restarting**
```bash
# Check logs
docker-compose logs --tail=100 trading-signals

# Check resource usage
docker stats trading-signals

# Increase memory limit if needed
```

2. **Telegram Not Working**
```bash
# Test connection
docker-compose run --rm trading-signals-oneshot \
  python -m trading_signals --test-telegram

# Check firewall rules
iptables -L -n | grep 443
```

3. **Data Persistence Issues**
```bash
# Check volume mounts
docker volume ls
docker volume inspect trading_signals_data

# Fix permissions
docker-compose run --rm trading-signals-oneshot \
  chown -R 1000:1000 /app/data
```

## Support

For deployment assistance:
- Check logs first: `docker-compose logs`
- Review this documentation
- Open GitHub issue with deployment details
- Include error messages and environment info