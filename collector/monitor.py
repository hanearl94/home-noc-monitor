import json
import os
import time
import signal
import sys
import subprocess
import logging
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

from dotenv import load_dotenv
import requests
from prometheus_client import Gauge, start_http_server

# load environment from .env file if present
load_dotenv()

# Configure logging
log_level = os.environ.get("LOG_LEVEL", "INFO").upper()
logging.basicConfig(
    level=getattr(logging, log_level, logging.INFO),
    format="%(asctime)s - %(levelname)s - %(message)s",
    handlers=[
        logging.FileHandler("collector.log"),
        logging.StreamHandler(),
    ],
)
logger = logging.getLogger(__name__)

def dns_check(hostname: str = "google.com", timeout_s: int = 2) -> bool:
    try:
        proc = subprocess.run(
            ["dig", "+short", hostname],
            capture_output=True,
            text=True,
            timeout=timeout_s,
        )
        return proc.returncode == 0 and len(proc.stdout.strip()) > 0
    except Exception:
        return False


def http_check(url: str = "https://www.google.com/generate_204", timeout_s: int = 3) -> bool:
    try:
        r = requests.get(url, timeout=timeout_s)
        return r.status_code in (200, 204)
    except Exception:
        return False

@dataclass
class Device:
    name: str
    ip: str
    type: str
    priority: str  # P1/P2/P3


def load_devices(path: str) -> List[Device]:
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except FileNotFoundError:
        logger.error(f"Device file not found: {path}")
        raise
    except json.JSONDecodeError:
        logger.error(f"Invalid JSON in device file: {path}")
        raise
    
    # Validate devices
    required_fields = {"name", "ip", "type", "priority"}
    devices = []
    for i, d in enumerate(data):
        if not isinstance(d, dict):
            logger.error(f"Device {i}: Expected dict, got {type(d).__name__}")
            raise ValueError(f"Invalid device format at index {i}")
        
        missing = required_fields - set(d.keys())
        if missing:
            logger.error(f"Device {i}: Missing required fields: {missing}")
            raise ValueError(f"Device {i} missing fields: {missing}")
        
        if d["priority"] not in ("P1", "P2", "P3"):
            logger.warning(f"Device {i} ({d['name']}): Invalid priority {d['priority']}, using P3")
            d["priority"] = "P3"
        
        try:
            Device(**d)
            devices.append(Device(**d))
        except TypeError as e:
            logger.error(f"Device {i}: Invalid format - {e}")
            raise
    
    logger.info(f"Loaded {len(devices)} devices from {path}")
    return devices


def ping_once(ip: str, timeout_s: int = 1) -> Tuple[bool, Optional[float]]:
    """
    macOS ping:
      -c 1 : send 1 packet
      -W   : timeout in ms
    Returns (success, rtt_ms).
    """
    try:
        proc = subprocess.run(
            ["ping", "-c", "1", "-W", str(timeout_s * 1000), ip],
            capture_output=True,
            text=True,
        )
        if proc.returncode != 0:
            return False, None

        out = proc.stdout
        rtt = None
        for token in out.split():
            if token.startswith("time="):
                rtt = float(token.split("=")[1])
                break
        return True, rtt
    except Exception:
        return False, None


def slack_post(webhook: str, text: str) -> None:
    if not webhook:
        logger.warning("SLACK_WEBHOOK_URL not set; skipping Slack notification")
        return
    try:
        r = requests.post(webhook, json={"text": text}, timeout=5)
        if r.status_code >= 300:
            logger.error(f"Slack error: {r.status_code} - {r.text}")
        else:
            logger.debug("Message posted to Slack")
    except Exception as e:
        logger.error(f"Slack exception: {e}")


def format_alert(device: Device, state: str, rtt_ms: Optional[float], loss_pct: float) -> str:
    emoji = "🚨" if device.priority == "P1" else ("⚠️" if device.priority == "P2" else "ℹ️")
    rtt_str = f"{rtt_ms:.1f} ms" if rtt_ms is not None else "N/A"
    return (
        f"{emoji} {device.priority} {state}\n"
        f"Device: {device.name} ({device.type})\n"
        f"IP: {device.ip}\n"
        f"Loss: {loss_pct:.0f}%\n"
        f"RTT: {rtt_str}"
    )


def main() -> None:
    devices_path = os.environ.get("DEVICES_JSON", "config/devices.json")
    webhook = os.environ.get("SLACK_WEBHOOK_URL", "").strip()

    interval_s = int(os.environ.get("INTERVAL_S", "15"))
    fail_threshold = int(os.environ.get("FAIL_THRESHOLD", "3"))  # N consecutive failures -> DOWN
    dedup_s = int(os.environ.get("DEDUP_S", "600"))  # 10 minutes
    rtt_alert_ms = float(os.environ.get("RTT_ALERT_MS", "100"))  # High latency threshold

    devices = load_devices(devices_path)

    consecutive_fail: Dict[str, int] = {d.ip: 0 for d in devices}
    is_down: Dict[str, bool] = {d.ip: False for d in devices}
    last_alert_ts: Dict[str, float] = {}
    last_rtt_alert_ts: Dict[str, float] = {}  # Track high latency alerts

    internet_target_ip = os.environ.get("INTERNET_PING_IP", "8.8.8.8")
    dns_host = os.environ.get("DNS_HOST", "google.com")

    internet_down = False
    last_internet_alert_ts = 0.0
    
    # --- Graceful shutdown handler ---
    def signal_handler(sig, frame):
        logger.info("Shutdown signal received, exiting gracefully...")
        sys.exit(0)
    
    signal.signal(signal.SIGTERM, signal_handler)
    signal.signal(signal.SIGINT, signal_handler)
    
    # --- Prometheus metrics exporter ---
    metrics_port = int(os.environ.get("METRICS_PORT", "8000"))
    start_http_server(metrics_port)
    logger.info(f"Prometheus metrics: http://localhost:{metrics_port}/metrics")

    g_up = Gauge(
        "device_up",
        "Device reachable via ICMP (1=up,0=down)",
        ["device", "ip", "type", "priority"],
    )
    g_rtt = Gauge(
        "device_rtt_ms",
        "ICMP RTT in ms",
        ["device", "ip"],
    )

    logger.info(f"Monitoring {len(devices)} devices every {interval_s}s (fail_threshold={fail_threshold}, rtt_alert={rtt_alert_ms}ms)...")
    
    # Identify gateway device
    gateway = next((d for d in devices if d.type == "gateway"), None)
    if gateway:
        logger.info(f"Gateway device: {gateway.name} ({gateway.ip})")

    while True:
        try:
            now = time.time()
            # --- Internet health check ---
            ok_net, _ = ping_once(internet_target_ip)
            ok_dns = dns_check(dns_host)
            ok_http = http_check()

            new_internet_down = not (ok_net and ok_dns and ok_http)

            if new_internet_down != internet_down and (now - last_internet_alert_ts > dedup_s):
                internet_down = new_internet_down
                last_internet_alert_ts = now

                if internet_down:
                    msg = (
                        "🚨 P1 INTERNET HEALTH DEGRADED\n"
                        f"Ping {internet_target_ip}: {'OK' if ok_net else 'FAIL'}\n"
                        f"DNS {dns_host}: {'OK' if ok_dns else 'FAIL'}\n"
                        f"HTTP generate_204: {'OK' if ok_http else 'FAIL'}\n"
                        "Note: This check runs from the collector host."
                    )
                else:
                    msg = (
                        "✅ INTERNET HEALTH RECOVERED\n"
                        f"Ping {internet_target_ip}: OK\n"
                        f"DNS {dns_host}: OK\n"
                        "HTTP generate_204: OK"
                    )

                logger.info(msg.replace("\n", " | "))
                slack_post(webhook, msg)

            for d in devices:
                ok, rtt = ping_once(d.ip)
                
                # --- metrics update ---
                g_up.labels(d.name, d.ip, d.type, d.priority).set(1 if ok else 0)
                if rtt is not None:
                    g_rtt.labels(d.name, d.ip).set(rtt)

                if ok:
                    consecutive_fail[d.ip] = 0
                    
                    # Check for high latency
                    if rtt and rtt > rtt_alert_ms:
                        key = f"{d.ip}:HIGH_RTT"
                        if now - last_rtt_alert_ts.get(key, 0) > dedup_s:
                            msg = f"⚠️ {d.priority} HIGH LATENCY\nDevice: {d.name} ({d.type})\nIP: {d.ip}\nRTT: {rtt:.1f} ms (threshold: {rtt_alert_ms} ms)"
                            logger.warning(msg.replace("\n", " | "))
                            slack_post(webhook, msg)
                            last_rtt_alert_ts[key] = now
                    
                    if is_down[d.ip]:
                        is_down[d.ip] = False
                        key = f"{d.ip}:RECOVERED"
                        if now - last_alert_ts.get(key, 0) > dedup_s:
                            msg = format_alert(d, "RECOVERED ✅", rtt, loss_pct=0.0)
                            logger.info(msg.replace("\n", " | "))
                            slack_post(webhook, msg)
                            last_alert_ts[key] = now
                else:
                    consecutive_fail[d.ip] += 1
                    if (not is_down[d.ip]) and consecutive_fail[d.ip] >= fail_threshold:
                        is_down[d.ip] = True
                        
                        # Gateway dependency suppression: suppress P2/P3 alerts if gateway is down
                        should_alert = True
                        if gateway and gateway.ip != d.ip and is_down[gateway.ip]:
                            if d.priority in ("P2", "P3"):
                                logger.debug(f"Suppressed alert for {d.name}: gateway is down")
                                should_alert = False
                        
                        if should_alert:
                            key = f"{d.ip}:DOWN"
                            if now - last_alert_ts.get(key, 0) > dedup_s:
                                msg = format_alert(d, "DOWN ❌", None, loss_pct=100.0)
                                logger.warning(msg.replace("\n", " | "))
                                slack_post(webhook, msg)
                                last_alert_ts[key] = now

            time.sleep(interval_s)
        except KeyboardInterrupt:
            logger.info("Keyboard interrupt, shutting down...")
            sys.exit(0)
        except Exception as e:
            logger.error(f"Unexpected error in main loop: {e}", exc_info=True)
            time.sleep(interval_s)


if __name__ == "__main__":
    
    main()