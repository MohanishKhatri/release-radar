# Release Radar

Monitors software releases from major open-source projects and sends Discord notifications when a new stable version is published. The script fetches RSS feeds asynchronously, filters out pre-releases and deprecated versions, tracks previously processed entries to prevent duplicate notifications, and posts formatted messages with changelog summaries.

## Tracked Projects

- Autolab
- Moodle
- Ruby
- Flutter
- Sentry
- Portainer
- Zabbix
- Rails
- Proxmox

## How It Works

When the script runs, it:
1. Fetches the latest releases from all tracked GitHub projects
2. Filters out unstable versions (alpha, beta, RC) and EOL/deprecated announcements
3. Checks whether the release has already been processed (stored in `seen_releases.json`)
4. Sends a formatted Discord message with the release title, version information, and changelog excerpt
5. Waits between requests to be respectful to servers
6. Writes execution details to logs for auditing and troubleshooting

## Prerequisites

- Python 3.12+
- Discord server with a webhook URL

## Installation

### 1. Create Virtual Environment

```bash
python3 -m venv botenv
source botenv/bin/activate
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure Environment

Create a `.env` file:

```
WEBHOOK_URL=https://discord.com/api/webhooks/YOUR_WEBHOOK_ID/YOUR_WEBHOOK_TOKEN
```

To obtain a webhook URL: Discord Server Settings -> Integrations -> Webhooks -> Create Webhook -> Copy URL

### 4. Test

```bash
source botenv/bin/activate
python main.py
```

## Usage

### Run Manually

```bash
source botenv/bin/activate
python main.py
```

### Schedule with Cron

Configure the job to run every 6 hours:

```bash
crontab -e
```

Add this line:

```cron
0 */6 * * * cd /path/to/release-radar && /path/to/release-radar/botenv/bin/python main.py >> cron.log 2>&1
```

Review logs:

```bash
tail -f cron.log
```

## Configuration

Edit the `FEEDS` dictionary in `main.py` to add or remove projects:

```python
FEEDS = {
    "ProjectName": "https://github.com/owner/repo/releases.atom",
}
```

Clear release history:

```bash
rm seen_releases.json
```
