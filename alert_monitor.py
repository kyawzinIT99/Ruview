#!/usr/bin/env python3
"""
RuView Alert Monitor
====================
Watches the RuView sensing server for failures and health emergencies.
Sends alerts via: Browser (desktop notification), Email (SMTP), Webhook (Slack/Discord/Home Assistant)

Usage:
    python3 alert_monitor.py                         # default config
    python3 alert_monitor.py --config alerts.json    # custom config
    python3 alert_monitor.py --test                  # send a test alert to all channels
"""

import asyncio
import aiohttp
import json
import smtplib
import time
import argparse
import platform
import subprocess
import logging
from datetime import datetime
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from pathlib import Path

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
log = logging.getLogger("ruview-alert")

# ─── Default Configuration ────────────────────────────────────────────────────
DEFAULT_CONFIG = {
    "server": {
        "host": "localhost",
        "port": 3000,
        "poll_interval_seconds": 5,
        "failure_threshold": 3       # consecutive failures before alerting
    },
    "thresholds": {
        "breathing_rate_min_bpm": 6,
        "breathing_rate_max_bpm": 30,
        "heart_rate_min_bpm": 40,
        "heart_rate_max_bpm": 130,
        "no_movement_seconds": 120,  # alert if person is still for 2+ minutes
        "signal_quality_min": 0.2,   # alert if signal drops below 20%
        "confidence_min": 0.4        # alert if detection confidence is too low
    },
    "alerts": {
        "desktop_notification": True,
        "email": {
            "enabled": False,
            "smtp_host": "smtp.gmail.com",
            "smtp_port": 587,
            "sender": "your@gmail.com",
            "password": "your-app-password",
            "recipients": ["family@example.com"]
        },
        "webhook": {
            "enabled": False,
            "url": "",              # Slack/Discord/Home Assistant webhook URL
            "method": "POST",
            "headers": {"Content-Type": "application/json"}
        }
    }
}

# ─── Alert Types ──────────────────────────────────────────────────────────────
ALERT_TYPES = {
    # System failures
    "SERVER_DOWN":        ("CRITICAL", "RuView server is not responding"),
    "SIGNAL_LOST":        ("CRITICAL", "WiFi signal lost — sensor disconnected"),
    "HARDWARE_OFFLINE":   ("CRITICAL", "ESP32 sensor node went offline"),
    "SIGNAL_DEGRADED":    ("WARNING",  "WiFi signal quality is poor"),

    # Health emergencies
    "FALL_DETECTED":      ("CRITICAL", "Possible fall detected — person may be on the floor"),
    "NO_BREATHING":       ("CRITICAL", "No breathing detected — check immediately"),
    "BREATHING_TOO_SLOW": ("WARNING",  "Breathing rate is abnormally low"),
    "BREATHING_TOO_FAST": ("WARNING",  "Breathing rate is abnormally high"),
    "HEART_RATE_LOW":     ("WARNING",  "Heart rate is abnormally low"),
    "HEART_RATE_HIGH":    ("CRITICAL", "Heart rate is dangerously high"),
    "NO_MOVEMENT":        ("WARNING",  "No movement detected for extended period"),

    # Recovery
    "SERVER_RECOVERED":   ("INFO",     "RuView server is back online"),
    "SIGNAL_RECOVERED":   ("INFO",     "WiFi signal restored"),
    "ALL_NORMAL":         ("INFO",     "All vitals are back to normal"),
}


# ─── Alert State ──────────────────────────────────────────────────────────────
class AlertState:
    def __init__(self):
        self.active_alerts: set = set()
        self.failure_count: int = 0
        self.last_presence_time: float = time.time()
        self.last_alert_time: dict = {}
        self.cooldown_seconds: int = 60  # don't repeat same alert within 60s

    def should_fire(self, alert_type: str) -> bool:
        now = time.time()
        last = self.last_alert_time.get(alert_type, 0)
        return (now - last) > self.cooldown_seconds

    def record(self, alert_type: str):
        self.last_alert_time[alert_type] = time.time()
        self.active_alerts.add(alert_type)

    def clear(self, alert_type: str):
        self.active_alerts.discard(alert_type)


# ─── Notification Channels ────────────────────────────────────────────────────

def send_desktop_notification(title: str, message: str, level: str):
    """Send OS desktop notification."""
    try:
        os_name = platform.system()
        if os_name == "Darwin":  # macOS
            icon = {"CRITICAL": "Caution", "WARNING": "Note", "INFO": "TextEdit"}.get(level, "Note")
            script = f'display notification "{message}" with title "{title}" sound name "Basso"'
            subprocess.run(["osascript", "-e", script], check=True, capture_output=True)
            log.info(f"Desktop notification sent: {title}")

        elif os_name == "Linux":
            urgency = {"CRITICAL": "critical", "WARNING": "normal", "INFO": "low"}.get(level, "normal")
            subprocess.run(["notify-send", "-u", urgency, title, message], check=True, capture_output=True)
            log.info(f"Desktop notification sent: {title}")

        elif os_name == "Windows":
            # Requires win10toast: pip install win10toast
            try:
                from win10toast import ToastNotifier
                ToastNotifier().show_toast(title, message, duration=10)
            except ImportError:
                log.warning("win10toast not installed. Run: pip install win10toast")

    except Exception as e:
        log.warning(f"Desktop notification failed: {e}")


def send_email(config: dict, subject: str, body: str, level: str):
    """Send email alert via SMTP."""
    if not config["alerts"]["email"]["enabled"]:
        return
    email_cfg = config["alerts"]["email"]
    try:
        msg = MIMEMultipart("alternative")
        msg["Subject"] = f"[RuView {level}] {subject}"
        msg["From"] = email_cfg["sender"]
        msg["To"] = ", ".join(email_cfg["recipients"])

        html_body = f"""
        <html><body style="font-family:Arial,sans-serif;padding:20px">
        <div style="border-left:4px solid {'#e53e3e' if level=='CRITICAL' else '#ed8936' if level=='WARNING' else '#38a169'};padding-left:16px">
            <h2 style="color:{'#e53e3e' if level=='CRITICAL' else '#ed8936' if level=='WARNING' else '#38a169'}">
                {'🚨' if level=='CRITICAL' else '⚠️' if level=='WARNING' else 'ℹ️'} {subject}
            </h2>
            <p>{body}</p>
            <p style="color:#718096;font-size:12px">
                Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}<br>
                Source: RuView WiFi Body Sensing System
            </p>
            <a href="http://localhost:3000/ui/index.html"
               style="background:#3182ce;color:white;padding:8px 16px;text-decoration:none;border-radius:4px">
                Open Dashboard
            </a>
        </div>
        </body></html>
        """
        msg.attach(MIMEText(html_body, "html"))

        with smtplib.SMTP(email_cfg["smtp_host"], email_cfg["smtp_port"]) as server:
            server.starttls()
            server.login(email_cfg["sender"], email_cfg["password"])
            server.sendmail(email_cfg["sender"], email_cfg["recipients"], msg.as_string())
        log.info(f"Email sent to {email_cfg['recipients']}")

    except Exception as e:
        log.error(f"Email send failed: {e}")


async def send_webhook(config: dict, alert_type: str, message: str, level: str, data: dict):
    """Send webhook to Slack, Discord, or Home Assistant."""
    if not config["alerts"]["webhook"]["enabled"]:
        return
    wh_cfg = config["alerts"]["webhook"]
    url = wh_cfg["url"]
    if not url:
        return

    color = {"CRITICAL": "#e53e3e", "WARNING": "#ed8936", "INFO": "#38a169"}.get(level, "#718096")
    emoji  = {"CRITICAL": "🚨", "WARNING": "⚠️", "INFO": "ℹ️"}.get(level, "")

    # Auto-detect format: Slack, Discord, or generic
    if "hooks.slack.com" in url:
        payload = {
            "attachments": [{
                "color": color,
                "title": f"{emoji} {alert_type.replace('_', ' ')}",
                "text": message,
                "fields": [
                    {"title": k, "value": str(v), "short": True}
                    for k, v in data.items() if v is not None
                ],
                "footer": "RuView WiFi Body Sensing",
                "ts": int(time.time())
            }]
        }
    elif "discord.com/api/webhooks" in url:
        payload = {
            "embeds": [{
                "title": f"{emoji} {alert_type.replace('_', ' ')}",
                "description": message,
                "color": int(color.lstrip("#"), 16),
                "fields": [
                    {"name": k, "value": str(v), "inline": True}
                    for k, v in data.items() if v is not None
                ],
                "footer": {"text": "RuView WiFi Body Sensing"},
                "timestamp": datetime.utcnow().isoformat()
            }]
        }
    else:
        # Generic / Home Assistant
        payload = {
            "alert_type": alert_type,
            "level": level,
            "message": message,
            "timestamp": datetime.utcnow().isoformat(),
            "data": data
        }

    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(url, json=payload, headers=wh_cfg.get("headers", {}), timeout=aiohttp.ClientTimeout(total=5)) as resp:
                if resp.status < 300:
                    log.info(f"Webhook sent: {alert_type}")
                else:
                    log.warning(f"Webhook returned HTTP {resp.status}")
    except Exception as e:
        log.error(f"Webhook failed: {e}")


async def fire_alert(config: dict, state: AlertState, alert_type: str, extra_data: dict = {}):
    """Fire an alert through all configured channels."""
    if not state.should_fire(alert_type):
        return

    level, base_message = ALERT_TYPES.get(alert_type, ("WARNING", alert_type))
    state.record(alert_type)

    # Build full message with data
    details = " | ".join(f"{k}: {v}" for k, v in extra_data.items() if v is not None)
    full_message = f"{base_message}. {details}" if details else base_message

    log.warning(f"[{level}] ALERT: {alert_type} — {full_message}")

    # Fire all channels
    if config["alerts"]["desktop_notification"]:
        send_desktop_notification(f"RuView: {alert_type.replace('_',' ')}", full_message, level)

    send_email(config, alert_type.replace("_", " "), full_message, level)

    await send_webhook(config, alert_type, full_message, level, extra_data)


# ─── Health Checks ────────────────────────────────────────────────────────────

async def check_server(session: aiohttp.ClientSession, config: dict, state: AlertState):
    """Check if the RuView server is alive."""
    host = config["server"]["host"]
    port = config["server"]["port"]
    url  = f"http://{host}:{port}/health"

    try:
        async with session.get(url, timeout=aiohttp.ClientTimeout(total=3)) as resp:
            if resp.status == 200:
                state.failure_count = 0
                if "SERVER_DOWN" in state.active_alerts:
                    state.clear("SERVER_DOWN")
                    await fire_alert(config, state, "SERVER_RECOVERED")
                return True
            else:
                state.failure_count += 1
    except Exception:
        state.failure_count += 1

    if state.failure_count >= config["server"]["failure_threshold"]:
        await fire_alert(config, state, "SERVER_DOWN", {"url": url, "failures": state.failure_count})
    return False


async def check_vitals(session: aiohttp.ClientSession, config: dict, state: AlertState):
    """Check vital signs and presence from the sensing API."""
    host = config["server"]["host"]
    port = config["server"]["port"]
    url  = f"http://{host}:{port}/api/v1/sensing/latest"
    t    = config["thresholds"]

    try:
        async with session.get(url, timeout=aiohttp.ClientTimeout(total=3)) as resp:
            if resp.status != 200:
                return
            data = await resp.json()
    except Exception:
        return

    source = data.get("source", "")
    vitals = data.get("vital_signs", {})
    classification = data.get("classification", {})
    presence = classification.get("presence", False)
    signal_quality = vitals.get("signal_quality", 1.0)

    br  = vitals.get("breathing_rate_bpm")
    hr  = vitals.get("heart_rate_bpm")
    br_conf = vitals.get("breathing_confidence", 0)
    hr_conf = vitals.get("heartbeat_confidence", 0)

    # ── Signal quality ──
    if signal_quality < t["signal_quality_min"]:
        await fire_alert(config, state, "SIGNAL_DEGRADED", {
            "quality": f"{signal_quality:.0%}",
            "minimum": f"{t['signal_quality_min']:.0%}"
        })
    elif "SIGNAL_DEGRADED" in state.active_alerts:
        state.clear("SIGNAL_DEGRADED")
        await fire_alert(config, state, "SIGNAL_RECOVERED")

    # ── Presence & movement ──
    if presence:
        state.last_presence_time = time.time()
    else:
        still_seconds = time.time() - state.last_presence_time
        if still_seconds > t["no_movement_seconds"]:
            await fire_alert(config, state, "NO_MOVEMENT", {
                "still_for": f"{int(still_seconds)}s",
                "threshold": f"{t['no_movement_seconds']}s"
            })

    # ── Fall detection (person present but completely flat / near-floor pose) ──
    persons = data.get("persons", [])
    for person in persons:
        keypoints = {kp["name"]: kp for kp in person.get("keypoints", [])}
        if keypoints:
            nose_y   = keypoints.get("nose",       {}).get("y", 0)
            ankle_y  = keypoints.get("left_ankle", {}).get("y", nose_y)
            if ankle_y > 0:
                height_ratio = abs(nose_y - ankle_y) / max(ankle_y, 1)
                if height_ratio < 0.15 and person.get("confidence", 0) > 0.5:
                    await fire_alert(config, state, "FALL_DETECTED", {
                        "confidence": f"{person['confidence']:.0%}",
                        "person_id": person.get("id")
                    })

    # ── Breathing ──
    if br is not None and br_conf > t["confidence_min"]:
        if br < t["breathing_rate_min_bpm"]:
            alert = "NO_BREATHING" if br < 3 else "BREATHING_TOO_SLOW"
            await fire_alert(config, state, alert, {"breathing_bpm": f"{br:.1f}", "confidence": f"{br_conf:.0%}"})
        elif br > t["breathing_rate_max_bpm"]:
            await fire_alert(config, state, "BREATHING_TOO_FAST", {"breathing_bpm": f"{br:.1f}"})
        else:
            state.clear("BREATHING_TOO_SLOW")
            state.clear("NO_BREATHING")
            state.clear("BREATHING_TOO_FAST")

    # ── Heart rate ──
    if hr is not None and hr_conf > t["confidence_min"]:
        if hr < t["heart_rate_min_bpm"]:
            await fire_alert(config, state, "HEART_RATE_LOW", {"heart_rate_bpm": f"{hr:.1f}", "minimum": t["heart_rate_min_bpm"]})
        elif hr > t["heart_rate_max_bpm"]:
            await fire_alert(config, state, "HEART_RATE_HIGH", {"heart_rate_bpm": f"{hr:.1f}", "maximum": t["heart_rate_max_bpm"]})
        else:
            state.clear("HEART_RATE_LOW")
            state.clear("HEART_RATE_HIGH")


# ─── Main Loop ────────────────────────────────────────────────────────────────

async def monitor_loop(config: dict):
    state = AlertState()
    interval = config["server"]["poll_interval_seconds"]

    log.info("=" * 60)
    log.info("  RuView Alert Monitor started")
    log.info(f"  Server: http://{config['server']['host']}:{config['server']['port']}")
    log.info(f"  Poll interval: {interval}s")
    log.info(f"  Desktop notifications: {config['alerts']['desktop_notification']}")
    log.info(f"  Email alerts: {config['alerts']['email']['enabled']}")
    log.info(f"  Webhook alerts: {config['alerts']['webhook']['enabled']}")
    log.info("=" * 60)

    connector = aiohttp.TCPConnector(limit=5)
    async with aiohttp.ClientSession(connector=connector) as session:
        while True:
            server_ok = await check_server(session, config, state)
            if server_ok:
                await check_vitals(session, config, state)
            await asyncio.sleep(interval)


async def send_test_alert(config: dict):
    """Send a test alert to verify all channels work."""
    state = AlertState()
    state.cooldown_seconds = 0  # bypass cooldown for test
    log.info("Sending TEST alert to all configured channels...")
    await fire_alert(config, state, "SERVER_RECOVERED", {"test": "true", "time": datetime.now().isoformat()})
    log.info("Test alert sent. Check your desktop, email, and webhook.")


# ─── Entry Point ──────────────────────────────────────────────────────────────

def load_config(path: str) -> dict:
    p = Path(path)
    if p.exists():
        with open(p) as f:
            user_cfg = json.load(f)
        # Deep merge with defaults
        import copy
        cfg = copy.deepcopy(DEFAULT_CONFIG)
        for section, values in user_cfg.items():
            if isinstance(values, dict):
                cfg[section].update(values)
            else:
                cfg[section] = values
        return cfg
    return DEFAULT_CONFIG


def main():
    parser = argparse.ArgumentParser(description="RuView Alert Monitor")
    parser.add_argument("--config", default="alerts.json", help="Path to config JSON file")
    parser.add_argument("--test", action="store_true", help="Send a test alert and exit")
    parser.add_argument("--generate-config", action="store_true", help="Write default config to alerts.json")
    args = parser.parse_args()

    if args.generate_config:
        with open("alerts.json", "w") as f:
            json.dump(DEFAULT_CONFIG, f, indent=2)
        print("Default config written to alerts.json — edit it to add your email/webhook settings.")
        return

    config = load_config(args.config)

    if args.test:
        asyncio.run(send_test_alert(config))
        return

    try:
        asyncio.run(monitor_loop(config))
    except KeyboardInterrupt:
        log.info("Alert monitor stopped.")


if __name__ == "__main__":
    main()
