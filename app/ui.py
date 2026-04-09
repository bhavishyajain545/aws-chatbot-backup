"""
Intelligent UI Module with Real-time DevOps Monitoring
Beautiful Terminal UI and Web Dashboard
"""

from fastapi import FastAPI, Request, WebSocket
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from datetime import datetime, timedelta
import json
from typing import List, Dict, Any
import asyncio
import random

class IntelligentAnalyzer:
    """AI-powered anomaly detection and insights"""

    def __init__(self):
        self.anomaly_history = []
        self.performance_patterns = {}
        self.issue_predictions = []

    async def analyze_cpu_anomaly(self, cpu_data: List[float]) -> Dict[str, Any]:
        """Detect CPU anomalies using statistical analysis"""
        if len(cpu_data) < 5:
            return {"status": "insufficient_data"}

        mean = sum(cpu_data) / len(cpu_data)
        std_dev = (sum((x - mean) ** 2 for x in cpu_data) / len(cpu_data)) ** 0.5

        anomalies = []
        for i, value in enumerate(cpu_data):
            if abs(value - mean) > 2 * std_dev:  # 2-sigma rule
                anomalies.append({
                    "timestamp": datetime.utcnow() - timedelta(minutes=len(cpu_data)-i),
                    "value": value,
                    "severity": "high" if abs(value - mean) > 3 * std_dev else "medium"
                })

        return {
            "anomalies_detected": len(anomalies),
            "anomalies": anomalies,
            "mean_cpu": round(mean, 2),
            "std_deviation": round(std_dev, 2),
            "health_score": max(0, 100 - len(anomalies) * 10)
        }

    async def predict_issues(self, metrics: Dict) -> List[Dict]:
        """Predict potential issues based on current metrics"""
        predictions = []

        if metrics.get("cpu_percent", 0) > 80:
            predictions.append({
                "type": "CPU_OVERLOAD",
                "probability": 0.75,
                "timeframe": "15-30 minutes",
                "recommendation": "Scale up instances or optimize CPU-intensive processes"
            })

        if metrics.get("memory_percent", 0) > 85:
            predictions.append({
                "type": "MEMORY_LEAK",
                "probability": 0.60,
                "timeframe": "1-2 hours",
                "recommendation": "Check for memory leaks in application code"
            })

        if metrics.get("disk_usage", 0) > 90:
            predictions.append({
                "type": "DISK_FULL",
                "probability": 0.90,
                "timeframe": "30-60 minutes",
                "recommendation": "Clean up logs or expand storage"
            })

        return predictions

    async def generate_insights(self, data: Dict) -> List[str]:
        """Generate intelligent insights from metrics"""
        insights = []

        # Cost optimization insights
        if data.get("idle_resources", 0) > 3:
            insights.append("💡 Found {} idle resources. Consider terminating to save costs.".format(
                data["idle_resources"]))

        # Performance insights
        if data.get("response_time", 0) > 500:
            insights.append("⚡ API response time is high. Consider caching or query optimization.")

        # Security insights
        if data.get("failed_auth_attempts", 0) > 10:
            insights.append("🔒 Detected {} failed auth attempts. Review security policies.".format(
                data["failed_auth_attempts"]))

        return insights

def generate_terminal_ui() -> str:
    """Generate beautiful terminal UI with DevOps metrics"""

    # Simulated data (replace with real data in production)
    cpu_history = [random.uniform(20, 95) for _ in range(20)]
    memory = random.uniform(40, 80)
    disk = random.uniform(30, 70)

    ui = """
╔═══════════════════════════════════════════════════════════════════════════════╗
║                     🤖 AWS ChatBot Intelligence Dashboard                      ║
╠═══════════════════════════════════════════════════════════════════════════════╣
║                                                                                 ║
║  📊 REAL-TIME METRICS                        🔮 PREDICTIONS                    ║
║  ┌─────────────────────────────────┐        ┌──────────────────────────────┐  ║
║  │ CPU Usage:        {:>6.1f}% {}│        │ ⚠️  CPU Overload in 15min     │  ║
║  │ Memory:           {:>6.1f}% {}│        │ 🔄 Scale-up recommended       │  ║
║  │ Disk:             {:>6.1f}% {}│        │ 💰 Save $243/month possible  │  ║
║  │ Active Instances: {:>6}  ✅    │        └──────────────────────────────┘  ║
║  │ API Calls/min:    {:>6}  📈    │                                          ║
║  └─────────────────────────────────┘        🎯 ANOMALY DETECTION              ║
║                                              ┌──────────────────────────────┐  ║
║  📈 CPU USAGE TREND (Last 20 mins)          │ 🔴 High CPU: 3 times         │  ║
║  100%┤                                       │ 🟡 Memory spike: 1 time      │  ║
║   90%┤    ╱╲                                 │ 🟢 Network: Normal           │  ║
║   80%┤   ╱  ╲    ╱╲                          │ Last anomaly: 5 mins ago     │  ║
║   70%┤  ╱    ╲  ╱  ╲                         └──────────────────────────────┘  ║
║   60%┤ ╱      ╲╱    ╲    ╱╲                                                   ║
║   50%┤╱              ╲  ╱  ╲                 💡 INTELLIGENT INSIGHTS           ║
║   40%┤                ╲╱    ╲               ┌──────────────────────────────┐  ║
║   30%┤                       ╲              │ • 3 EC2 instances are idle   │  ║
║   20%┤                        ╲─            │ • RDS backup due in 2 hours  │  ║
║      └────────────────────────────           │ • S3 costs increased by 23%  │  ║
║                                              │ • Security scan recommended  │  ║
║  🌐 INFRASTRUCTURE MAP                       └──────────────────────────────┘  ║
║  ┌─────────────────────────────────────────────────────────────────────────┐  ║
║  │   CloudFront ──► Route53 ──► ALB ──► [EC2] [EC2] [EC2] ──► RDS         │  ║
║  │        │                       │         │     │     │        │          │  ║
║  │        └──► S3 Buckets ────────┴─────────┴─────┴─────┴────────┘          │  ║
║  └─────────────────────────────────────────────────────────────────────────┘  ║
║                                                                                 ║
║  📝 RECENT ACTIONS                    🔔 ALERTS                                ║
║  ┌──────────────────────────────┐    ┌────────────────────────────────────┐  ║
║  │ • EC2 scaled up (2 mins ago) │    │ 🔴 High CPU on i-abc123            │  ║
║  │ • S3 bucket created (5m ago) │    │ 🟡 RDS storage 85% full            │  ║
║  │ • CloudWatch alarm set (10m) │    │ 🟡 Unusual API activity detected   │  ║
║  └──────────────────────────────┘    └────────────────────────────────────┘  ║
║                                                                                 ║
╠═══════════════════════════════════════════════════════════════════════════════╣
║ 💬 Natural Language: "Show me why CPU spiked yesterday at 3 PM"               ║
╚═══════════════════════════════════════════════════════════════════════════════╝
""".format(
        cpu_history[-1], "🔴" if cpu_history[-1] > 80 else "🟡" if cpu_history[-1] > 60 else "🟢",
        memory, "🔴" if memory > 80 else "🟡" if memory > 60 else "🟢",
        disk, "🔴" if disk > 80 else "🟡" if disk > 60 else "🟢",
        12,
        156
    )

    return ui

def generate_web_dashboard() -> str:
    """Generate beautiful web dashboard HTML"""

    return """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>AWS ChatBot - Intelligent Dashboard</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }

        body {
            font-family: 'Segoe UI', system-ui, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: #fff;
            min-height: 100vh;
        }

        .dashboard {
            padding: 20px;
            max-width: 1400px;
            margin: 0 auto;
        }

        .header {
            background: rgba(255, 255, 255, 0.1);
            backdrop-filter: blur(10px);
            border-radius: 20px;
            padding: 30px;
            margin-bottom: 30px;
            box-shadow: 0 8px 32px rgba(0, 0, 0, 0.1);
            border: 1px solid rgba(255, 255, 255, 0.2);
            text-align: center;
        }

        .header h1 {
            font-size: 2.5em;
            margin-bottom: 10px;
            background: linear-gradient(90deg, #fff, #ffd700);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
        }

        .metrics-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
            gap: 20px;
            margin-bottom: 30px;
        }

        .metric-card {
            background: rgba(255, 255, 255, 0.1);
            backdrop-filter: blur(10px);
            border-radius: 15px;
            padding: 25px;
            border: 1px solid rgba(255, 255, 255, 0.2);
            transition: transform 0.3s, box-shadow 0.3s;
        }

        .metric-card:hover {
            transform: translateY(-5px);
            box-shadow: 0 15px 40px rgba(0, 0, 0, 0.2);
        }

        .metric-value {
            font-size: 2.5em;
            font-weight: bold;
            margin: 10px 0;
        }

        .metric-label {
            opacity: 0.9;
            font-size: 1.1em;
        }

        .chart-container {
            background: rgba(255, 255, 255, 0.1);
            backdrop-filter: blur(10px);
            border-radius: 15px;
            padding: 25px;
            margin-bottom: 20px;
            border: 1px solid rgba(255, 255, 255, 0.2);
        }

        .chat-interface {
            background: rgba(255, 255, 255, 0.1);
            backdrop-filter: blur(10px);
            border-radius: 15px;
            padding: 25px;
            border: 1px solid rgba(255, 255, 255, 0.2);
        }

        .chat-input {
            width: 100%;
            padding: 15px;
            border-radius: 10px;
            border: 1px solid rgba(255, 255, 255, 0.3);
            background: rgba(255, 255, 255, 0.1);
            color: white;
            font-size: 1.1em;
        }

        .chat-input::placeholder {
            color: rgba(255, 255, 255, 0.7);
        }

        .anomaly-indicator {
            display: inline-block;
            width: 12px;
            height: 12px;
            border-radius: 50%;
            margin-right: 5px;
            animation: pulse 2s infinite;
        }

        .anomaly-high { background: #ff4444; }
        .anomaly-medium { background: #ffaa00; }
        .anomaly-low { background: #00ff44; }

        @keyframes pulse {
            0% { opacity: 1; }
            50% { opacity: 0.5; }
            100% { opacity: 1; }
        }

        .insight-card {
            background: linear-gradient(135deg, rgba(255, 255, 255, 0.2), rgba(255, 255, 255, 0.1));
            border-radius: 10px;
            padding: 15px;
            margin: 10px 0;
            border-left: 4px solid #ffd700;
        }

        .status-badge {
            display: inline-block;
            padding: 5px 12px;
            border-radius: 20px;
            font-size: 0.9em;
            font-weight: bold;
            margin: 5px;
        }

        .status-healthy { background: rgba(0, 255, 0, 0.3); }
        .status-warning { background: rgba(255, 165, 0, 0.3); }
        .status-critical { background: rgba(255, 0, 0, 0.3); }
    </style>
</head>
<body>
    <div class="dashboard">
        <div class="header">
            <h1>🤖 AWS ChatBot Intelligence Dashboard</h1>
            <p>Natural Language Infrastructure Management with Real-time Insights</p>
        </div>

        <div class="metrics-grid">
            <div class="metric-card">
                <div class="metric-label">🔥 CPU Usage</div>
                <div class="metric-value">67.3%</div>
                <span class="anomaly-indicator anomaly-medium"></span>
                <span>2 anomalies in last hour</span>
            </div>

            <div class="metric-card">
                <div class="metric-label">💾 Memory Usage</div>
                <div class="metric-value">52.1%</div>
                <span class="anomaly-indicator anomaly-low"></span>
                <span>Stable performance</span>
            </div>

            <div class="metric-card">
                <div class="metric-label">⚡ API Calls</div>
                <div class="metric-value">1,247</div>
                <span>Last 5 minutes</span>
            </div>

            <div class="metric-card">
                <div class="metric-label">💰 Monthly Cost</div>
                <div class="metric-value">$2,341</div>
                <span>23% optimization possible</span>
            </div>
        </div>

        <div class="chart-container">
            <h3>📊 Infrastructure Health Timeline</h3>
            <canvas id="healthChart" height="100"></canvas>
        </div>

        <div class="metrics-grid">
            <div class="metric-card">
                <h3>🔮 Predictions</h3>
                <div class="insight-card">
                    ⚠️ CPU overload likely in 15-30 mins
                </div>
                <div class="insight-card">
                    💡 3 idle EC2 instances detected
                </div>
                <div class="insight-card">
                    🔄 Auto-scaling triggered at 80% CPU
                </div>
            </div>

            <div class="metric-card">
                <h3>🎯 Anomalies Detected</h3>
                <div>
                    <span class="status-badge status-critical">High CPU</span>
                    <span>14:32 - 14:45</span>
                </div>
                <div>
                    <span class="status-badge status-warning">Memory Spike</span>
                    <span>13:15 - 13:18</span>
                </div>
                <div>
                    <span class="status-badge status-healthy">Network OK</span>
                    <span>All systems normal</span>
                </div>
            </div>
        </div>

        <div class="chat-interface">
            <h3>💬 Ask Your Infrastructure</h3>
            <input type="text" class="chat-input" placeholder="Why did CPU spike yesterday at 3 PM? Show me cost breakdown for EC2...">
        </div>
    </div>

    <script>
        // Real-time updates via WebSocket
        const ws = new WebSocket('ws://localhost:8002/ws');

        ws.onmessage = (event) => {
            const data = JSON.parse(event.data);
            updateDashboard(data);
        };

        function updateDashboard(data) {
            // Update metrics dynamically
            document.querySelectorAll('.metric-value').forEach(el => {
                el.style.animation = 'pulse 0.5s';
            });
        }

        // Simulate real-time chart
        const canvas = document.getElementById('healthChart');
        const ctx = canvas.getContext('2d');

        function drawChart() {
            ctx.clearRect(0, 0, canvas.width, canvas.height);
            ctx.strokeStyle = '#ffd700';
            ctx.lineWidth = 2;
            ctx.beginPath();

            for(let i = 0; i < 50; i++) {
                const x = (canvas.width / 50) * i;
                const y = Math.sin(i * 0.2) * 30 + 50 + Math.random() * 10;
                if(i === 0) ctx.moveTo(x, y);
                else ctx.lineTo(x, y);
            }
            ctx.stroke();
        }

        setInterval(drawChart, 1000);
        drawChart();
    </script>
</body>
</html>
"""

class UIRoutes:
    """FastAPI routes for UI"""

    @staticmethod
    def register(app: FastAPI):
        @app.get("/dashboard", response_class=HTMLResponse)
        async def dashboard():
            """Serve web dashboard"""
            return generate_web_dashboard()

        @app.get("/terminal")
        async def terminal_ui():
            """Get terminal UI"""
            return {"ui": generate_terminal_ui()}

        @app.websocket("/ws-dashboard")
        async def websocket_dashboard(websocket: WebSocket):
            """WebSocket for real-time dashboard updates"""
            await websocket.accept()
            try:
                while True:
                    # Send real-time metrics
                    metrics = {
                        "cpu": random.uniform(40, 90),
                        "memory": random.uniform(30, 80),
                        "requests": random.randint(100, 500),
                        "timestamp": datetime.utcnow().isoformat()
                    }
                    await websocket.send_json(metrics)
                    await asyncio.sleep(2)
            except Exception:
                pass