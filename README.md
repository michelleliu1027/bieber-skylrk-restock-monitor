# SKYLRK Restock Monitor

Never miss a [SKYLRK](https://skylrk.com) restock again. This script monitors the SKYLRK store for sold-out items and alerts you with a macOS popup the moment they're back in stock — with a button to go straight to the product page.

![restock-alert](https://img.shields.io/badge/restock-alert-blue)
![macOS](https://img.shields.io/badge/platform-macOS-lightgrey)
![python](https://img.shields.io/badge/python-3.9%2B-blue)

## How It Works

1. Hits SKYLRK's Shopify product API (`/products.json`) to check real-time inventory
2. On first run, records all currently sold-out items
3. On subsequent runs, compares against saved state
4. If a previously sold-out item is back in stock → **popup alert with a link to the product page**

## Setup

### 1. Install dependencies

```bash
pip3 install certifi
```

### 2. Clone this repo

```bash
git clone https://github.com/michelle/bieber-skylrk-restock-monitor.git
cd bieber-skylrk-restock-monitor
```

### 3. Run it

```bash
# Run continuously (checks every 2 minutes)
python3 skylrk_restock_monitor.py

# Custom interval (e.g., every 30 seconds for drops)
python3 skylrk_restock_monitor.py --interval 30

# One-time check
python3 skylrk_restock_monitor.py --once
```

## Auto-Run in Background (Recommended)

Set up a macOS launchd job so the monitor runs automatically every 5 minutes — no terminal needed, survives restarts.

### 1. Create the plist file

```bash
cat > ~/Library/LaunchAgents/com.skylrk-restock.plist << 'EOF'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>com.skylrk-restock</string>
    <key>ProgramArguments</key>
    <array>
        <string>/usr/bin/python3</string>
        <string>/FULL/PATH/TO/skylrk_restock_monitor.py</string>
        <string>--once</string>
    </array>
    <key>StartInterval</key>
    <integer>300</integer>
    <key>StandardOutPath</key>
    <string>/tmp/skylrk_restock.log</string>
    <key>StandardErrorPath</key>
    <string>/tmp/skylrk_restock.log</string>
    <key>RunAtLoad</key>
    <true/>
</dict>
</plist>
EOF
```

> **Important:** Replace `/FULL/PATH/TO/skylrk_restock_monitor.py` with the actual path to the script (e.g., `/Users/yourname/bieber-skylrk-restock-monitor/skylrk_restock_monitor.py`).
>
> Also update the python path if needed. Run `which python3` to find yours.

### 2. Start the job

```bash
launchctl load ~/Library/LaunchAgents/com.skylrk-restock.plist
```

### 3. Manage the job

| Command | Description |
|---------|-------------|
| `launchctl list \| grep skylrk` | Check if it's running |
| `cat /tmp/skylrk_restock.log` | View the log |
| `launchctl unload ~/Library/LaunchAgents/com.skylrk-restock.plist` | Stop monitoring |
| `launchctl load ~/Library/LaunchAgents/com.skylrk-restock.plist` | Start monitoring |

## What the Alert Looks Like

When an item restocks, you get a macOS dialog:

```
┌─────────────────────────────────────────┐
│           SKYLRK Restock                │
│                                         │
│  BIEBERVELLI HOODIE - JET / M, JET / L  │
│                                         │
│      [Open Product]    [Dismiss]        │
└─────────────────────────────────────────┘
```

Clicking **Open Product** opens the product page directly in your browser.

## FAQ

**Will I get rate-limited?**

No. The script makes 1 request every few minutes to Shopify's public storefront API. Shopify's rate limit is hundreds of requests per second — you're nowhere near that.

**Does it work when my Mac is asleep?**

No — launchd pauses when your Mac sleeps. It will resume checking when your Mac wakes up.

**Where is the state stored?**

In `~/.skylrk_soldout_state.json`. Delete this file to reset tracking.

**Can I use this for other Shopify stores?**

Yes! Change the `PRODUCTS_URL` and `STORE_URL` variables at the top of the script to any Shopify store. Most Shopify stores expose `/products.json`.
