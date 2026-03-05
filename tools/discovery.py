import subprocess
import json
import ipaddress
from datetime import datetime


def get_local_ip() -> str:
    proc = subprocess.run(["ipconfig", "getifaddr", "en0"], capture_output=True, text=True)
    return proc.stdout.strip()


def guess_cidr(local_ip: str) -> str:
    net = ipaddress.ip_network(local_ip + "/24", strict=False)
    return str(net)


def parse_nmap_arp_output(output: str) -> list[dict]:
    """
    Parses output from: sudo nmap -sn -PR <cidr>
    Example lines:
      Nmap scan report for 10.0.0.121
      Host is up ...
      MAC Address: F4:6D:... (Intel Corporate)
    """
    devices = []
    current = None

    for raw in output.splitlines():
        line = raw.strip()

        if line.startswith("Nmap scan report for "):
            target = line.replace("Nmap scan report for ", "").strip()

            # sometimes: hostname (ip)
            if "(" in target and target.endswith(")"):
                name = target.split("(")[0].strip()
                ip = target.split("(")[1].replace(")", "").strip()
            else:
                name = ""
                ip = target

            current = {
                "name": name if name else f"device-{ip.replace('.', '-')}",
                "ip": ip,
                "mac": None,
                "vendor": None,
                "type": "unknown",
                "priority": "P3",
            }
            devices.append(current)
            continue

        if current and line.startswith("MAC Address:"):
            # MAC Address: XX:XX:... (Vendor)
            try:
                mac_part = line.split("MAC Address:")[1].strip()
                mac = mac_part.split(" ")[0].strip()
                vendor = None
                if "(" in line and line.endswith(")"):
                    vendor = line.split("(")[-1].replace(")", "").strip()
                current["mac"] = mac
                current["vendor"] = vendor
            except Exception:
                pass

    return devices


def nmap_arp_scan(cidr: str) -> tuple[list[dict], str]:
    # Note: this requires sudo for best results
    proc = subprocess.run(["sudo", "nmap", "-sn", "-PR", cidr], capture_output=True, text=True)
    return parse_nmap_arp_output(proc.stdout), proc.stdout


def main():
    local_ip = get_local_ip()
    if not local_ip:
        raise SystemExit("Could not detect local IP (en0). Are you on Wi-Fi?")

    cidr = guess_cidr(local_ip)
    print(f"Local IP: {local_ip}")
    print(f"ARP Scanning: {cidr} ... (sudo)")

    devices, raw = nmap_arp_scan(cidr)

    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    out_path = f"config/discovered-{stamp}.json"
    raw_path = f"config/discovered-{stamp}.nmap.txt"

    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(devices, f, indent=2)

    with open(raw_path, "w", encoding="utf-8") as f:
        f.write(raw)

    print(f"Found: {len(devices)} hosts")
    print(f"Wrote: {out_path}")
    print(f"Wrote raw scan: {raw_path}")
    print("Next: edit discovered JSON, set type/priority for key devices (router=P1, laptops=P2).")


if __name__ == "__main__":
    main()