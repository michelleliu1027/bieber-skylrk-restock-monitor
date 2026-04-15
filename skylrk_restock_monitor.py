#!/usr/bin/env python3
"""
SKYLRK Restock Monitor
Polls skylrk.com for sold-out items and sends a macOS notification when they restock.

Usage:
    python3 skylrk_restock_monitor.py              # Check every 2 minutes
    python3 skylrk_restock_monitor.py --interval 60 # Check every 60 seconds
    python3 skylrk_restock_monitor.py --once         # Check once and exit
"""

import argparse
import json
import os
import ssl
import subprocess
import time
from datetime import datetime
from pathlib import Path
from urllib.request import urlopen, Request

import certifi

PRODUCTS_URL = "https://skylrk.com/products.json?limit=250"
STORE_URL = "https://skylrk.com"
STATE_FILE = os.path.join(Path.home(), ".skylrk_soldout_state.json")


def fetch_products():
    ctx = ssl.create_default_context(cafile=certifi.where())
    req = Request(PRODUCTS_URL, headers={"User-Agent": "Mozilla/5.0"})
    with urlopen(req, timeout=15, context=ctx) as resp:
        return json.loads(resp.read())["products"]


def get_sold_out_items(products):
    """Returns dict of {product_handle: {title, sold_out_variants}} for items with any sold-out variant."""
    sold_out = {}
    for p in products:
        out_variants = [v for v in p["variants"] if not v["available"]]
        if out_variants:
            sold_out[p["handle"]] = {
                "title": p["title"],
                "variants": {v["title"]: v["id"] for v in out_variants},
            }
    return sold_out


def notify(title, message, url=STORE_URL):
    """Show a macOS dialog. Clicking 'Open Product' opens the product page in your browser."""
    script = (
        f'set response to display dialog "{message}" '
        f'buttons {{"Open Product", "Dismiss"}} default button "Open Product" '
        f'with title "{title}" with icon caution giving up after 120\n'
        f'if button returned of response is "Open Product" then\n'
        f'    open location "{url}"\n'
        f'end if'
    )
    subprocess.run(["osascript", "-e", script])


def load_state():
    try:
        with open(STATE_FILE) as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


def save_state(state):
    with open(STATE_FILE, "w") as f:
        json.dump(state, f, indent=2)


def check_restocks():
    products = fetch_products()
    previous_sold_out = load_state()
    current_sold_out = get_sold_out_items(products)

    # Build current sold-out variant IDs by product
    current_map = {}
    for handle, info in current_sold_out.items():
        current_map[handle] = set(info["variants"].values())

    restocked = []

    for handle, prev_info in previous_sold_out.items():
        prev_variant_ids = set(prev_info["variant_ids"])
        curr_variant_ids = current_map.get(handle, set())

        # Variants that were sold out but are now available
        back_in_stock = prev_variant_ids - curr_variant_ids
        if back_in_stock:
            for p in products:
                if p["handle"] == handle:
                    variants_back = [
                        v["title"] for v in p["variants"]
                        if v["id"] in back_in_stock and v["available"]
                    ]
                    if variants_back:
                        restocked.append({
                            "product": p["title"],
                            "variants": variants_back,
                            "url": f"{STORE_URL}/products/{handle}",
                        })
                    break

    # Save current state
    state = {}
    for handle, info in current_sold_out.items():
        state[handle] = {
            "title": info["title"],
            "variant_ids": list(info["variants"].values()),
        }
    save_state(state)

    return restocked


def main():
    parser = argparse.ArgumentParser(description="Monitor SKYLRK for restocks")
    parser.add_argument("--interval", type=int, default=120, help="Check interval in seconds (default: 120)")
    parser.add_argument("--once", action="store_true", help="Check once and exit")
    args = parser.parse_args()

    now = datetime.now().strftime("%H:%M:%S")

    # First run: initialize state if needed
    if not load_state():
        print(f"[{now}] Initializing - recording current sold-out items...")
        products = fetch_products()
        sold_out = get_sold_out_items(products)
        state = {h: {"title": info["title"], "variant_ids": list(info["variants"].values())}
                 for h, info in sold_out.items()}
        save_state(state)
        print(f"  Tracking {len(state)} products with sold-out variants:")
        for info in state.values():
            print(f"    - {info['title']}")
        if args.once:
            return
        print(f"  Checking every {args.interval}s. Press Ctrl+C to stop.\n")
        time.sleep(args.interval)

    if args.once:
        restocked = check_restocks()
        now = datetime.now().strftime("%H:%M:%S")
        if restocked:
            for item in restocked:
                variants = ", ".join(item["variants"])
                print(f"[{now}] RESTOCKED: {item['product']} - {variants}")
                notify("SKYLRK Restock", f"{item['product']} - {variants}", item["url"])
        else:
            print(f"[{now}] No restocks detected.")
        return

    print(f"[{now}] Monitoring skylrk.com every {args.interval}s. Press Ctrl+C to stop.\n")

    while True:
        try:
            restocked = check_restocks()
            now = datetime.now().strftime("%H:%M:%S")
            if restocked:
                for item in restocked:
                    variants = ", ".join(item["variants"])
                    print(f"[{now}] RESTOCKED: {item['product']} - {variants}")
                    notify("SKYLRK Restock", f"{item['product']} - {variants}", item["url"])
            else:
                print(f"[{now}] No restocks.")
            time.sleep(args.interval)
        except KeyboardInterrupt:
            print("\nStopped.")
            break
        except Exception as e:
            now = datetime.now().strftime("%H:%M:%S")
            print(f"[{now}] Error: {e}")
            time.sleep(args.interval)


if __name__ == "__main__":
    main()
