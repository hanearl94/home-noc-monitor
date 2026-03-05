import re
import sys
from pathlib import Path
from datetime import datetime

REPORT_RE = re.compile(r"^Nmap scan report for (.+)$")
MAC_RE = re.compile(r"^MAC Address:\s+([0-9A-F:]{17})\s+\((.+)\)$", re.IGNORECASE)

def parse_nmap(path: Path):
    nodes = []
    current = None
    for raw in path.read_text(encoding="utf-8", errors="ignore").splitlines():
        line = raw.strip()

        m = REPORT_RE.match(line)
        if m:
            target = m.group(1).strip()
            if "(" in target and target.endswith(")"):
                name = target.split("(")[0].strip()
                ip = target.split("(")[1].replace(")", "").strip()
            else:
                name = ""
                ip = target

            current = {"ip": ip, "name": name or ip, "vendor": None}
            nodes.append(current)
            continue

        if current:
            mm = MAC_RE.match(line)
            if mm:
                current["vendor"] = mm.group(2).strip()

    return nodes

def sanitize_id(ip: str) -> str:
    return "ip_" + ip.replace(".", "_")

def pretty_label(n):
    vendor = n["vendor"]
    if vendor:
        return f"{n['name']}\\n({n['ip']})\\n[{vendor}]"
    return f"{n['name']}\\n({n['ip']})"

def main():
    if len(sys.argv) < 2:
        print("Usage: python tools/topology.py <path-to-nmap.txt>")
        sys.exit(1)

    src = Path(sys.argv[1])
    if not src.exists():
        print(f"Not found: {src}")
        sys.exit(1)

    nodes = parse_nmap(src)
    if not nodes:
        print("No nodes parsed.")
        sys.exit(1)

    gateway = next((n for n in nodes if n["ip"].endswith(".1")), nodes[0])

    stamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    out_path = Path("docs/topology.md")

    gw_id = sanitize_id(gateway["ip"])
    lines = []
    lines.append("# Home Network Topology (Auto-generated)")
    lines.append(f"_Generated: {stamp}_\n")
    lines.append("```mermaid")
    lines.append("flowchart TD")
    lines.append(f'  {gw_id}["{pretty_label(gateway)}"]:::gw')

    for n in nodes:
        if n["ip"] == gateway["ip"]:
            continue
        nid = sanitize_id(n["ip"])
        lines.append(f'  {nid}["{pretty_label(n)}"]:::node')
        lines.append(f"  {gw_id} --> {nid}")

    lines.append("  classDef gw fill:#ffd54f,stroke:#333,stroke-width:1px;")
    lines.append("  classDef node fill:#e3f2fd,stroke:#333,stroke-width:1px;")
    lines.append("```")

    out_path.write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote {out_path} ({len(nodes)} nodes).")

if __name__ == "__main__":
    main()