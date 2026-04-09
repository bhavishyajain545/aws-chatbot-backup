"""
DevOps Monitoring and Observability Module
Provides real-time metrics, alerts, and infrastructure visualization
"""

from typing import Dict, List, Any
from datetime import datetime, timedelta
from dataclasses import dataclass
import asyncio
import psutil
import os

@dataclass
class SystemMetrics:
    cpu_percent: float
    memory_percent: float
    disk_usage: float
    network_io: Dict[str, int]
    process_count: int
    timestamp: datetime

@dataclass
class AWSResourceHealth:
    resource_type: str
    resource_id: str
    status: str
    health_score: float
    last_checked: datetime
    issues: List[str]

class DevOpsMonitor:
    """Real-time monitoring for DevOps metrics"""

    def __init__(self):
        self.metrics_history = []
        self.alerts = []
        self.resource_health = {}

    async def collect_system_metrics(self) -> SystemMetrics:
        """Collect current system metrics"""
        cpu = psutil.cpu_percent(interval=1)
        memory = psutil.virtual_memory().percent
        disk = psutil.disk_usage('/').percent
        network = psutil.net_io_counters()

        return SystemMetrics(
            cpu_percent=cpu,
            memory_percent=memory,
            disk_usage=disk,
            network_io={
                "bytes_sent": network.bytes_sent,
                "bytes_recv": network.bytes_recv
            },
            process_count=len(psutil.pids()),
            timestamp=datetime.utcnow()
        )

    async def check_aws_health(self, aws_service) -> Dict[str, AWSResourceHealth]:
        """Check health of AWS resources"""
        health_checks = {}

        # EC2 Health
        try:
            instances = await aws_service.list_instances()
            for instance in instances.get("instances", []):
                health = AWSResourceHealth(
                    resource_type="EC2",
                    resource_id=instance["InstanceId"],
                    status=instance["State"],
                    health_score=1.0 if instance["State"] == "running" else 0.5,
                    last_checked=datetime.utcnow(),
                    issues=[]
                )
                health_checks[instance["InstanceId"]] = health
        except Exception as e:
            pass

        return health_checks

    def generate_alert(self, level: str, message: str, resource: str = None):
        """Generate DevOps alert"""
        alert = {
            "id": len(self.alerts) + 1,
            "level": level,  # critical, warning, info
            "message": message,
            "resource": resource,
            "timestamp": datetime.utcnow().isoformat(),
            "acknowledged": False
        }
        self.alerts.append(alert)
        return alert

    async def analyze_trends(self) -> Dict[str, Any]:
        """Analyze metrics trends for anomalies"""
        if len(self.metrics_history) < 10:
            return {"status": "insufficient_data"}

        recent = self.metrics_history[-10:]
        avg_cpu = sum(m.cpu_percent for m in recent) / len(recent)
        avg_memory = sum(m.memory_percent for m in recent) / len(recent)

        trends = {
            "cpu_trend": "stable",
            "memory_trend": "stable",
            "alerts_generated": 0
        }

        # Check for anomalies
        if avg_cpu > 80:
            trends["cpu_trend"] = "critical"
            self.generate_alert("warning", f"High CPU usage: {avg_cpu:.1f}%")
            trends["alerts_generated"] += 1

        if avg_memory > 85:
            trends["memory_trend"] = "critical"
            self.generate_alert("warning", f"High memory usage: {avg_memory:.1f}%")
            trends["alerts_generated"] += 1

        return trends

    def get_dashboard_data(self) -> Dict[str, Any]:
        """Get data for DevOps dashboard"""
        recent_metrics = self.metrics_history[-20:] if self.metrics_history else []

        return {
            "current_metrics": recent_metrics[-1].__dict__ if recent_metrics else None,
            "historical_metrics": [m.__dict__ for m in recent_metrics],
            "active_alerts": [a for a in self.alerts if not a["acknowledged"]],
            "resource_health": self.resource_health,
            "summary": {
                "total_resources": len(self.resource_health),
                "healthy_resources": sum(1 for h in self.resource_health.values() if h.health_score > 0.8),
                "active_alerts": len([a for a in self.alerts if not a["acknowledged"]])
            }
        }

class InfrastructureVisualizer:
    """Generate ASCII art visualization of AWS infrastructure"""

    @staticmethod
    def visualize_architecture(resources: Dict) -> str:
        """Create ASCII visualization of infrastructure"""
        viz = """
╔══════════════════════════════════════════════════════╗
║           AWS Infrastructure Overview                 ║
╠══════════════════════════════════════════════════════╣
║                                                       ║
║  ┌─────────────┐      ┌─────────────┐               ║
║  │  CloudFront │──────│   Route 53  │               ║
║  └─────────────┘      └─────────────┘               ║
║         │                    │                       ║
║         ▼                    ▼                       ║
║  ┌─────────────┐      ┌─────────────┐               ║
║  │     ALB     │──────│     WAF     │               ║
║  └─────────────┘      └─────────────┘               ║
║         │                                            ║
║    ┌────┴────┐                                       ║
║    ▼         ▼                                       ║
║  ┌────┐    ┌────┐        ┌─────────────┐           ║
║  │EC2 │    │EC2 │────────│     RDS     │           ║
║  └────┘    └────┘        └─────────────┘           ║
║    │         │                  │                    ║
║    └─────────┴──────────────────┘                    ║
║              │                                        ║
║         ┌────▼────┐                                  ║
║         │   S3    │                                  ║
║         └─────────┘                                  ║
║                                                       ║
╚══════════════════════════════════════════════════════╝
        """
        return viz

    @staticmethod
    def generate_metrics_graph(data: List[float], title: str) -> str:
        """Generate ASCII graph for metrics"""
        if not data:
            return "No data available"

        max_val = max(data) if data else 100
        height = 10
        width = len(data)

        graph = [f"{title} (last {width} data points)\n"]
        graph.append("─" * (width + 10) + "\n")

        for h in range(height, 0, -1):
            threshold = (h / height) * max_val
            line = f"{threshold:3.0f}% │"
            for val in data:
                if val >= threshold:
                    line += "█"
                else:
                    line += " "
            graph.append(line + "\n")

        graph.append("     └" + "─" * width + "\n")
        return "".join(graph)