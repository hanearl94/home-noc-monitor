# Home NOC Monitoring System

A comprehensive network operations center (NOC) monitoring solution for home networks, built with Python. This system provides real-time device monitoring, automated discovery, metrics collection, and visualization dashboards.

## Features

- **ICMP Device Monitoring**: Continuous ping-based health checks for network devices with configurable failure thresholds
- **Nmap Network Discovery**: Automated scanning and device detection on your home network
- **Prometheus Metrics Export**: Real-time metrics collection and exposure for monitoring systems
- **Grafana Dashboard Integration**: Pre-configured dashboards for visualizing network health and topology
- **Topology Generation**: Automatic network topology mapping and documentation
- **Alert Notifications**: Configurable alerts for device status changes (optional Slack integration)
- **Docker Containerization**: Easy deployment with Docker Compose

## Architecture

```mermaid
graph TD
    A[Monitor Collector] -->|ICMP Pings| B[Network Devices]
    A -->|Metrics| C[Prometheus]
    C -->|Data| D[Grafana Dashboard]
    A -->|Alerts| E[Slack Webhook]
    F[Discovery Tool] -->|Nmap Scan| B
    F -->|Device List| G[Config/devices.json]
    H[Topology Tool] -->|Generate| I[docs/topology.md]
    J[Promote Tool] -->|Update| G
```

## Prerequisites

- Python 3.8+
- Docker and Docker Compose (for containerized deployment)
- Nmap (for network discovery)

## Setup

### Local Development

1. **Create Virtual Environment**
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate  # On Windows: .venv\Scripts\activate
   ```

2. **Install Dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure Environment**
   ```bash
   cp .env.example .env
   # Edit .env with your network settings
   ```

### Docker Deployment

1. **Configure Environment**
   ```bash
   cp .env.example .env
   # Edit .env with your network settings
   ```

2. **Build and Run**
   ```bash
   docker-compose build
   docker-compose up -d
   ```

## Usage

### Running the Monitor

Start the main monitoring collector:

```bash
python -u collector/monitor.py
```

The monitor will:
- Load device configuration from `config/devices.json`
- Perform ICMP checks every 10 seconds (configurable)
- Export Prometheus metrics on port 8000
- Send alerts for device failures/recoveries

### Network Discovery

Discover devices on your network:

```bash
python tools/discovery.py
```

This will scan your network CIDR (configured in `.env`) using Nmap and output discovered devices.

### Device Promotion

Update device configurations with discovered devices:

```bash
python tools/promote.py
```

This tool helps classify and add discovered devices to your monitoring configuration.

### Topology Generation

Generate network topology documentation:

```bash
python tools/topology.py
```

Creates/updates `docs/topology.md` with a visual representation of your network.

### Accessing Dashboards

- **Prometheus**: http://localhost:9090
- **Grafana**: http://localhost:3000 (admin/admin)

## Configuration

### Environment Variables (.env)

| Variable | Description | Default |
|----------|-------------|---------|
| `MONITOR_DEVICES_FILE` | Path to devices configuration | `config/devices.json` |
| `MONITOR_INTERVAL_SECONDS` | Check interval | `10` |
| `MONITOR_FAILURE_THRESHOLD` | Failures before alert | `3` |
| `MONITOR_ALERT_DEDUP_SECONDS` | Alert deduplication window | `300` |
| `DISCOVERY_NETWORK_CIDR` | Network to scan | `10.0.0.0/24` |
| `DISCOVERY_METHOD` | Discovery method | `nmap` |
| `METRICS_EXPORTER_PORT` | Prometheus metrics port | `8000` |

### Device Configuration

Devices are configured in `config/devices.json` with priority levels:
- **P1**: Critical infrastructure (gateways, routers)
- **P2**: Important devices (servers, workstations)
- **P3**: Standard devices (laptops, phones)
- **P4**: IoT and low-priority devices

## Screenshots

### Grafana Dashboard
![Grafana Dashboard](docs/dashboard.png)
*TODO: Add actual dashboard screenshot*

### Network Topology
![Network Topology](docs/topology.png)
*TODO: Add actual topology visualization*

## Development

### Project Structure

```
.
├── collector/          # Main monitoring collector
├── config/            # Configuration files
├── docs/              # Documentation and generated files
├── tools/             # Utility scripts
├── docker-compose.yml # Container orchestration
├── Dockerfile         # Container definition
├── prometheus.yml     # Prometheus configuration
└── requirements.txt   # Python dependencies
```

### Adding New Features

1. Create feature branch
2. Add tests for new functionality
3. Update documentation
4. Submit pull request

## License

MIT License - see [LICENSE](LICENSE) file for details.

## Contributing

Contributions welcome! Please feel free to submit issues and pull requests.

Metrics: `http://localhost:8000/metrics` (collector), Prometheus `http://localhost:9090`, Grafana `http://localhost:3000`.

```bash
# stop services
docker-compose down
```

## Technologies

- Python
- Slack Webhook
- ICMP (ping)