import json
import os
import shutil
import sys
from datetime import datetime
from typing import Any


def load_json(path: str) -> Any:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def save_json(path: str, data: Any) -> None:
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


def classify(ip: str, vendor: str | None, name: str | None) -> tuple[str, str]:
    """
    Returns (type, priority)
    """
    v = (vendor or "").lower()
    n = (name or "").lower()

    # gateway: usually .1 or vendor hints
    if ip.endswith(".1") or "vantiva" in v or "comcast" in v or "xfinity" in n:
        return "gateway", "P1"

    # macbook / apple
    if "apple" in v or "mac" in n or "macbook" in n:
        return "laptop", "P2"

    # windows laptop NIC often shows Intel, sometimes Dell/HP/Lenovo, etc.
    if "intel" in v or "dell" in v or "hp" in v or "lenovo" in v:
        return "laptop", "P2"

    # chromecast/google devices
    if "google" in v or "chromecast" in n:
        return "streaming", "P3"

    # phones
    if "samsung" in v or "iphone" in n or "samsung" in n:
        return "mobile", "P3"

    # default
    return "unknown", "P3"


def main():
    if len(sys.argv) < 2:
        print("Usage: python tools/promote.py <path-to-discovered.json>")
        sys.exit(1)

    discovered_path = sys.argv[1]
    if not os.path.exists(discovered_path):
        print(f"Not found: {discovered_path}")
        sys.exit(1)

    discovered = load_json(discovered_path)

    # Build devices.json output format
    devices_out = []
    for d in discovered:
        ip = d.get("ip")
        name = d.get("name")
        vendor = d.get("vendor")

        dtype, prio = classify(ip, vendor, name)

        # keep name readable
        pretty_name = name or f"device-{ip.replace('.', '-')}"
        devices_out.append(
            {
                "name": pretty_name,
                "ip": ip,
                "type": dtype,
                "priority": prio,
            }
        )

    # backup existing devices.json
    devices_path = "config/devices.json"
    if os.path.exists(devices_path):
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        backup_path = f"config/devices.backup-{stamp}.json"
        shutil.copyfile(devices_path, backup_path)
        print(f"Backed up existing devices.json -> {backup_path}")

    save_json(devices_path, devices_out)
    print(f"Wrote {devices_path} with {len(devices_out)} devices")

    # show a quick summary
    counts = {}
    for d in devices_out:
        key = f"{d['priority']}/{d['type']}"
        counts[key] = counts.get(key, 0) + 1

    print("Summary:")
    for k in sorted(counts.keys()):
        print(f"  {k}: {counts[k]}")

    print("\nNext:")
    print("  1) open config/devices.json and rename devices (friendly names)")
    print("  2) optionally remove noisy devices (phones/IoT)")
    print("  3) run: python -u collector/monitor.py")


if __name__ == "__main__":
    main()