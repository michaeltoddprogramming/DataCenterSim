# 🌍 When Data Centers Become Battlefields — Live Demo

A real-time infrastructure simulation with 3 independent cloud regions, a load balancer, and a live monitoring dashboard. Built with Flask + Docker.

---

## 🚀 Quick Start

### Prerequisites
- Docker Desktop (running)
- Docker Compose

### One command to run everything:
```bash
docker-compose up --build
```

That's it. Open your browser:

| Service | URL |
|---|---|
| 🖥 **Dashboard** | http://localhost:3000 |
| ⚖️ Load Balancer | http://localhost:8080 |
| 🟦 Region A (us-east-1) | http://localhost:5001 |
| 🟧 Region B (eu-west-2) | http://localhost:5002 |
| 🟩 Region C (ap-southeast-1) | http://localhost:5003 |

---

## 🎤 Demo Script (for your speech)

### 1. Start everything
```bash
docker-compose up --build
```
Open http://localhost:3000 on the projector.

### 2. Click "START TRAFFIC"
Watch requests being distributed across all 3 regions in real time.

### 3. Kill Region A → "No one notices"
Click **TERMINATE REGION A** — watch traffic automatically reroute. Success rate stays 100%.

### 4. Kill Region B → "System degrades but survives"
One region left. Watch the log — all requests hit Region C. Mention the risk.

### 5. Kill Region C → "Total collapse"
The screen goes red. ALL REGIONS DOWN flashes in the log. 0% success rate.

**Deliver the line:**
> "At the software level — we spin it back up. But if these were real buildings, destroyed by drones or conflict... that recovery takes months."

### 6. Click RESET ALL → bring it back
Optionally demonstrate recovery.

---

## 🎛 Controls

| Button | Effect |
|---|---|
| START TRAFFIC | Sends ~2 requests/sec to the load balancer |
| TERMINATE REGION X | Kills that region — traffic reroutes automatically |
| SIMULATE HIGH LOAD | Makes region respond slowly (degraded performance) |
| REVIVE REGION X | Brings the region back online |
| RESET ALL | Full system reset |

---

## 🏗 Architecture

```
                    ┌─────────────────┐
    Browser ───────▶│  LOAD BALANCER  │ :8080
                    │   (Flask)       │
                    │  Round-Robin    │
                    └────────┬────────┘
                             │
              ┌──────────────┼──────────────┐
              ▼              ▼              ▼
        ┌──────────┐  ┌──────────┐  ┌──────────┐
        │ REGION A │  │ REGION B │  │ REGION C │
        │us-east-1 │  │eu-west-2 │  │ap-se-1   │
        │:5001     │  │:5002     │  │:5003     │
        └──────────┘  └──────────┘  └──────────┘
        Virginia, USA  London, UK    Singapore
```

Each region is an independent Docker container simulating:
- Health checks
- Request processing with realistic latency
- Graceful degradation under load

The load balancer implements:
- Round-robin distribution
- Health monitoring (every 2s)
- Automatic failover
- Kill/revive controls

---

## 🧪 Manual API Testing

```bash
# Hit the load balancer
curl http://localhost:8080/request

# Check system status
curl http://localhost:8080/status

# Kill a region
curl -X POST http://localhost:8080/kill/A

# Revive it
curl -X POST http://localhost:8080/revive/A

# Check individual region
curl http://localhost:5001/health
curl http://localhost:5001/stats
```

---

## 🛑 Stop everything
```bash
docker-compose down
```
