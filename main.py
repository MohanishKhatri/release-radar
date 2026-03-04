import feedparser
import json
import os
import re
import asyncio
import aiohttp
from dotenv import load_dotenv

load_dotenv()
WEBHOOK_URL = os.getenv('WEBHOOK_URL')

FEEDS = {
    "Autolab": "https://github.com/autolab/Autolab/releases.atom",
    "Moodle": "https://github.com/moodle/moodle/releases.atom",
    "Ruby": "https://github.com/ruby/ruby/releases.atom",
    "Flutter": "https://github.com/flutter/flutter/releases.atom",
    "Sentry": "https://github.com/getsentry/sentry/releases.atom",
    "Portainer": "https://github.com/portainer/portainer/releases.atom",
    "Zabbix": "https://github.com/zabbix/zabbix/releases.atom",
    "Rails": "https://github.com/rails/rails/releases.atom",
    "Proxmox": "https://forum.proxmox.com/forums/announcements.7/index.rss"
}

MEMORY_FILE = "seen_releases.json"

# --- MEMORY MANAGEMENT ---
def load_seen_ids():
    if os.path.exists(MEMORY_FILE):
        try:
            with open(MEMORY_FILE, "r") as file:
                return json.load(file)
        except json.JSONDecodeError:
            return []
    return []

def save_all_ids(seen_ids):
    if len(seen_ids) > 100:
        seen_ids = seen_ids[-100:]
    with open(MEMORY_FILE, "w") as file:
        json.dump(seen_ids, file)

# --- THE GENERIC FILTER ---
def is_valid_release(title):
    title_lower = title.lower()
    
    deny_words = ['eol', 'end of life', 'archive', 'deprecated', 'maintenance', 'outage']
    if any(word in title_lower for word in deny_words):
        return False
        
    #  unstable blocker 
    unstable_pattern = r'(alpha|beta|rc|pre|preview|test)'
    if re.search(unstable_pattern, title_lower):
        return False

    version_pattern = r'v?\d+\.\d+' 
    if re.search(version_pattern, title_lower):
        return True
        
    allow_words = ['release', 'version', 'available', 'update']
    if any(word in title_lower for word in allow_words):
        return True
        
    return False

# --- THE BACKGROUND TASK ---
async def check_feeds():
    if not WEBHOOK_URL:
        print("Error: WEBHOOK_URL is missing from the .env file.")
        return

    print("Running Webhook Release Tracker...")
    
    # Use a custom User-Agent so GitHub doesn't block you
    headers = {"User-Agent": "Discord-Release-Tracker/1.0"}

    seen_ids = load_seen_ids()
    has_new_updates = False

    # Configure a client timeout for all requests in this session
    timeout = aiohttp.ClientTimeout(total=10)

    # Open ONE asynchronous session for all requests
    async with aiohttp.ClientSession(headers=headers, timeout=timeout) as session:
        for service_name, url in FEEDS.items():
            try:
                # 1. Fetch the data asynchronously
                async with session.get(url) as response:
                    if response.status != 200:
                        continue
                        
                    raw_xml = await response.text()
                
                # 2. Parse the raw string in memory
                feed = feedparser.parse(raw_xml)
                
                if not feed.entries:
                    continue
                    
                latest = feed.entries[0]
                entry_id = latest.id if hasattr(latest, 'id') else latest.link

                if entry_id not in seen_ids:
                    if is_valid_release(latest.title):
                        print(f"New stable release found for {service_name}: {latest.title}")
                        
                        clean_summary = ""
                        if hasattr(latest, 'summary'):
                            clean_summary = re.sub('<[^<]+>', '', latest.summary).strip()
                            
                            # The 250-character cap for uniform embed sizes
                            if len(clean_summary) > 250:
                                clean_summary = clean_summary[:247] + "...\n\n🔗 *Click the title above to read the full changelog.*"
                            elif len(clean_summary) < 30:
                                clean_summary = "*No detailed changelog provided. Click the title link to view full notes.*"

                        # Build the JSON payload for Discord Webhook
                        payload = {
                            "embeds": [{
                                "title": f" New {service_name} Update: {latest.title}",
                                "url": latest.link,
                                "description": clean_summary,
                                "color": 3066993 
                            }]
                        }

                        # Send it to Discord
                        async with session.post(WEBHOOK_URL, json=payload) as resp:
                            if resp.status in [200, 204]:
                                # Anti-spam delay: wait 5 seconds before posting the next one
                                await asyncio.sleep(5)
                            else:
                                print(f"Failed to post {service_name}. HTTP Status: {resp.status}")

                    else:
                        print(f"Ignored non-release or unstable post from {service_name}: {latest.title}")
                    
                    seen_ids.append(entry_id)
                    has_new_updates = True

            except asyncio.TimeoutError:
                print(f"Timeout checking {service_name}")
            except Exception as e:
                print(f"Error checking {service_name}: {e}")
                
            # Add a 1-second delay between fetching different feeds to be polite to the network
            await asyncio.sleep(1)

    if has_new_updates:
        save_all_ids(seen_ids)
        
    print("Execution complete.")

if __name__ == "__main__":
    asyncio.run(check_feeds())