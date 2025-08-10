# Bitriel Trading Signals - Living Project Structure

## 📂 Project Organization for Active Trading + Daily Development

```
trading_signals/
│
├── 🟢 PRODUCTION (STABLE - CURRENTLY RUNNING)
│   ├── trading_signals/          # Core production code (DO NOT BREAK)
│   │   ├── __init__.py
│   │   ├── main.py              # Entry point - stable
│   │   ├── signals/
│   │   │   ├── generator.py     # Working signal generator
│   │   │   └── psychology.py    # Bitriel Market Psychology Engine
│   │   ├── notifications/
│   │   │   └── telegram.py      # Telegram bot - active 24/7
│   │   ├── data/
│   │   │   └── fetcher.py       # Yahoo Finance - stable
│   │   └── config/
│   │       └── settings.py      # Production settings
│   │
│   ├── config/
│   │   ├── config.yaml          # Live configuration (13 assets)
│   │   └── config.example.yaml
│   │
│   ├── docker-compose.yml       # Running in production
│   ├── Dockerfile               # Production image
│   ├── requirements.txt         # Stable dependencies
│   ├── run_trading.sh          # Production runner script
│   └── .env                    # Production credentials (gitignored)
│
├── 🔵 DEVELOPMENT (EXPERIMENTAL - WORK IN PROGRESS)
│   ├── institutional/           # A++ improvements (Phase 1-5)
│   │   ├── portfolio_management/
│   │   │   ├── __init__.py
│   │   │   ├── kelly_criterion.py      # Week 3 task
│   │   │   ├── risk_parity.py         # Week 4 task
│   │   │   └── tests/
│   │   │
│   │   ├── alpha_generation/
│   │   │   ├── __init__.py
│   │   │   ├── feature_factory.py     # Month 2 task
│   │   │   ├── ml_ensemble.py         # Month 3 task
│   │   │   └── experiments/
│   │   │
│   │   ├── risk_management/
│   │   │   ├── __init__.py
│   │   │   ├── var_calculator.py      # Week 2 task
│   │   │   ├── stress_testing.py      # Week 5 task
│   │   │   └── monitoring/
│   │   │
│   │   └── execution_engine/
│   │       ├── __init__.py
│   │       ├── smart_routing.py       # Month 5 task
│   │       └── market_impact.py       # Month 6 task
│   │
│   ├── experiments/             # Daily experiments
│   │   ├── 2025_08_10_improved_signals.py
│   │   ├── 2025_08_11_ml_test.py
│   │   └── notebooks/
│   │
│   └── staging/                # Pre-production testing
│       ├── docker-compose.staging.yml
│       └── config.staging.yaml
│
├── 📊 DATA & STATE (ACTIVELY USED)
│   ├── data/                   # Live trading data
│   │   ├── state/              # Position tracking (CRITICAL)
│   │   ├── cache/              # Real-time cache
│   │   └── historical/         # Backtesting data
│   │
│   └── logs/                   # Active logs
│       ├── production/
│       ├── development/
│       └── alerts/
│
├── 🧪 TESTING (CONTINUOUS)
│   ├── tests/
│   │   ├── unit/              # Quick tests
│   │   ├── integration/       # System tests  
│   │   └── performance/       # Load tests
│   │
│   └── validation/
│       ├── backtests/         # Historical validation
│       └── paper_trading/     # Forward testing
│
├── 📚 DOCUMENTATION (LIVING DOCS)
│   ├── README.md              # User guide
│   ├── TODO.md               # Active task list
│   ├── DEPLOYMENT.md         # How to deploy
│   ├── SCHEDULING.md         # Cron/automation
│   ├── PROJECT_STRUCTURE.md  # This file
│   └── daily_notes/
│       ├── 2025_08_10.md    # Today's work
│       └── 2025_08_11.md    # Tomorrow's plan
│
├── 🔧 SCRIPTS & TOOLS
│   ├── scripts/
│   │   ├── production/
│   │   │   ├── health_check.sh       # Runs every 5 min
│   │   │   ├── backup_state.sh       # Daily backup
│   │   │   └── alert_on_error.sh     # Monitoring
│   │   │
│   │   └── development/
│   │       ├── test_new_feature.py
│   │       ├── compare_performance.py
│   │       └── migrate_to_v2.py
│   │
│   └── tools/
│       ├── get_chat_id.py           # Utility
│       └── bot_interactive.py       # Testing tool
│
└── 🚀 DEPLOYMENT
    ├── .github/
    │   └── workflows/
    │       ├── production.yml        # Auto-deploy stable
    │       └── staging.yml          # Test new features
    │
    └── kubernetes/                  # Future: K8s configs
        ├── production/
        └── staging/
```

## 🎯 Daily Workflow Structure

### Morning Routine (Before Market Open)
```bash
# 1. Check production health
./scripts/production/health_check.sh

# 2. Review overnight crypto signals
docker-compose logs --since 8h trading-signals

# 3. Run staging tests for new features
cd institutional/
python -m pytest tests/

# 4. Deploy tested improvements to staging
docker-compose -f staging/docker-compose.staging.yml up -d
```

### During Trading Hours
```bash
# Production runs automatically via Docker
# Monitor via Telegram bot
# Work on development tasks in institutional/
```

### Evening Routine
```bash
# 1. Backup production state
./scripts/production/backup_state.sh

# 2. Review day's performance
python scripts/development/compare_performance.py

# 3. Document progress
echo "## $(date +%Y-%m-%d)" >> daily_notes/$(date +%Y_%m_%d).md

# 4. Plan tomorrow's improvements
update TODO.md
```

## 🔄 Progressive Enhancement Strategy

### Level 1: Keep Production Running (NOW)
- ✅ Current system with 13 assets
- ✅ Telegram notifications working
- ✅ Docker services active
- ✅ Bitriel Psychology Engine v1

### Level 2: Add Without Breaking (WEEK 1-2)
- Add risk monitoring dashboard
- Implement basic VaR calculations
- Create performance tracking
- Set up staging environment

### Level 3: Test & Validate (WEEK 3-4)
- Run new features in parallel
- A/B test improvements
- Validate with paper trading
- Gradual rollout strategy

### Level 4: Institutional Features (MONTH 2+)
- Deploy institutional/ components
- Integrate ML models gradually
- Add advanced risk management
- Scale infrastructure

## 📁 Critical Files to Never Break

```yaml
PRODUCTION_CRITICAL:
  - trading_signals/main.py         # Entry point
  - trading_signals/signals/psychology.py  # Core engine
  - docker-compose.yml              # Production services
  - .env                           # Credentials
  - config/config.yaml            # Live configuration

SAFE_TO_MODIFY:
  - institutional/*               # All experimental
  - experiments/*                # Daily tests
  - staging/*                    # Pre-production
  - tests/*                      # Testing code
  - scripts/development/*        # Dev scripts
```

## 🛡️ Safety Rules

1. **NEVER modify production during market hours**
   - Exception: Critical bug fixes
   - Always test in staging first

2. **All experiments in institutional/ folder**
   - Keep production code stable
   - Merge only after validation

3. **State files are sacred**
   - Always backup before changes
   - Never delete position tracking

4. **Test everything twice**
   - Unit tests in development
   - Integration tests in staging
   - Only then to production

## 🚦 Deployment Pipeline

```mermaid
graph LR
    A[Development] -->|Test| B[Staging]
    B -->|Validate| C[Production]
    C -->|Monitor| D[Logs/Alerts]
    D -->|Feedback| A
```

## 📝 File Naming Conventions

```python
# Production files - stable names
main.py
generator.py
telegram.py

# Development files - dated/versioned
2025_08_10_feature_name.py
feature_v2_experimental.py
test_feature_name.py

# Configuration - environment specific
config.yaml              # Production
config.staging.yaml      # Staging
config.dev.yaml         # Development
```

## 🔐 Git Branch Strategy

```bash
main                    # Production (protected)
├── staging            # Pre-production testing
├── develop            # Active development
├── feature/ml-ensemble     # Feature branches
├── feature/risk-management
└── hotfix/telegram-fix    # Emergency fixes
```

## 💡 Quick Commands for Living Project

```bash
# Check what's running
docker-compose ps

# View real-time logs
docker-compose logs -f trading-signals

# Test new feature safely
cd institutional/alpha_generation
python -m pytest tests/

# Deploy to staging
docker-compose -f staging/docker-compose.staging.yml up -d

# Compare production vs staging
python scripts/development/compare_performance.py

# Emergency rollback
git checkout main -- trading_signals/
docker-compose restart trading-signals
```

## 📅 Suggested Daily Development Schedule

```yaml
07:00: Check overnight alerts, review logs
07:30: Run morning health checks
08:00: Plan day's development tasks
09:00-12:00: Code new features in institutional/
12:00: Midday production check
13:00-16:00: Test and validate improvements
16:00: End-of-day production review
17:00: Deploy tested features to staging
18:00: Document progress, update TODO.md
21:00: Final production check, backup state
```

---

This structure lets you:
1. **Keep production running 24/7** without interruption
2. **Develop improvements daily** in isolated folders
3. **Test safely** before deploying
4. **Track progress** systematically
5. **Roll back quickly** if needed

Your production system keeps making money while you build the A++ features! 🚀