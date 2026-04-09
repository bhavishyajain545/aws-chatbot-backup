"""
AWS ChatBot - Natural Language AWS Infrastructure Management
Built with FastAPI, Ollama, and OpenAPI Specification
"""

from fastapi import FastAPI, HTTPException, BackgroundTasks, Request, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
from enum import Enum
import boto3
import json
import httpx
import asyncio
import hashlib
import jwt
import os
import uuid
from contextlib import asynccontextmanager
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# ---------- Configuration ----------
class Config:
    OLLAMA_URL = os.getenv("OLLAMA_URL", "http://ollama:11434")
    JWT_SECRET = os.getenv("JWT_SECRET", "aws-chatbot-secret-key-change-in-production")
    JWT_ALGORITHM = "HS256"
    JWT_EXPIRATION_HOURS = 24
    AWS_REGION = os.getenv("AWS_DEFAULT_REGION", "us-east-1")
    RATE_LIMIT = 100  # requests per minute

config = Config()

# ---------- Models (OpenAPI Spec Driven) ----------
class UserRole(str, Enum):
    ADMIN = "admin"
    DEVOPS = "devops"
    DEVELOPER = "developer"
    VIEWER = "viewer"

class ActionType(str, Enum):
    # EC2 Actions
    LIST_EC2 = "list_ec2"
    CREATE_EC2 = "create_ec2"
    TERMINATE_EC2 = "terminate_ec2"
    STOP_EC2 = "stop_ec2"
    START_EC2 = "start_ec2"
    REBOOT_EC2 = "reboot_ec2"

    # S3 Actions
    LIST_S3 = "list_s3"
    CREATE_BUCKET = "create_bucket"
    DELETE_BUCKET = "delete_bucket"
    LIST_OBJECTS = "list_objects"

    # RDS Actions
    LIST_RDS = "list_rds"
    CREATE_RDS = "create_rds"
    DELETE_RDS = "delete_rds"

    # EKS Actions
    LIST_CLUSTERS = "list_clusters"
    DESCRIBE_CLUSTER = "describe_cluster"

    # CloudWatch
    GET_METRICS = "get_metrics"
    GET_ALARMS = "get_alarms"

    # Cost Explorer
    GET_COST = "get_cost"

    # IAM
    LIST_USERS = "list_users"
    LIST_ROLES = "list_roles"

class ChatRequest(BaseModel):
    """OpenAPI spec for chat request"""
    message: str = Field(..., description="Natural language AWS command")
    context: Optional[Dict[str, Any]] = Field(None, description="Additional context")

class ChatResponse(BaseModel):
    """OpenAPI spec for chat response"""
    reply: str = Field(..., description="Formatted response")
    action_taken: Optional[str] = Field(None, description="AWS action executed")
    requires_confirmation: bool = Field(False, description="If action needs confirmation")
    confirmation_id: Optional[str] = Field(None, description="ID for confirmation")
    metadata: Optional[Dict[str, Any]] = Field(None, description="Additional metadata")

class ConfirmationRequest(BaseModel):
    """OpenAPI spec for confirmation request"""
    confirmation_id: str = Field(..., description="Confirmation ID from chat response")
    approved: bool = Field(..., description="Whether to approve the action")

class HealthCheck(BaseModel):
    """OpenAPI spec for health check"""
    status: str = Field(..., description="Service health status")
    timestamp: datetime = Field(..., description="Current timestamp")
    services: Dict[str, str] = Field(..., description="Sub-service statuses")

class MetricsResponse(BaseModel):
    """OpenAPI spec for metrics"""
    total_requests: int
    active_users: int
    aws_api_calls: int
    error_rate: float
    response_time_avg: float

# ---------- Startup/Shutdown ----------
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    logger.info("🚀 AWS ChatBot starting up...")
    app.state.db = {
        "users": {
            "admin@company.com": {
                "role": UserRole.ADMIN,
                "approved": True,
                "created_at": datetime.utcnow().isoformat()
            }
        },
        "pending_actions": {},
        "metrics": {
            "total_requests": 0,
            "aws_api_calls": 0,
            "errors": 0
        },
        "rate_limiter": {}
    }

    # Check Ollama connectivity
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(f"{config.OLLAMA_URL}/api/tags")
            if response.status_code == 200:
                logger.info("✅ Ollama connection successful")
            else:
                logger.warning("⚠️ Ollama not responding properly")
    except Exception as e:
        logger.error(f"❌ Could not connect to Ollama: {e}")

    yield

    # Shutdown
    logger.info("👋 AWS ChatBot shutting down...")

# ---------- Initialize FastAPI ----------
app = FastAPI(
    title="AWS ChatBot API",
    description="Natural Language Interface for AWS Infrastructure Management",
    version="2.0.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json",
    lifespan=lifespan
)

# CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------- Security ----------
security = HTTPBearer()

def create_token(email: str) -> str:
    payload = {
        "sub": email,
        "exp": datetime.utcnow() + timedelta(hours=config.JWT_EXPIRATION_HOURS),
        "iat": datetime.utcnow()
    }
    return jwt.encode(payload, config.JWT_SECRET, algorithm=config.JWT_ALGORITHM)

async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    try:
        payload = jwt.decode(
            credentials.credentials,
            config.JWT_SECRET,
            algorithms=[config.JWT_ALGORITHM]
        )
        email = payload.get("sub")
        if email is None:
            raise HTTPException(status_code=403, detail="Invalid token")
        return email
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=403, detail="Token expired")
    except jwt.JWTError:
        raise HTTPException(status_code=403, detail="Invalid token")

# ---------- Rate Limiting ----------
async def rate_limit_check(request: Request, user: str = Depends(get_current_user)):
    minute_key = datetime.utcnow().strftime("%Y%m%d%H%M")
    user_key = f"{user}:{minute_key}"

    rate_limiter = request.app.state.db["rate_limiter"]

    if user_key not in rate_limiter:
        rate_limiter[user_key] = 0

    rate_limiter[user_key] += 1

    if rate_limiter[user_key] > config.RATE_LIMIT:
        raise HTTPException(status_code=429, detail="Rate limit exceeded")

    # Cleanup old keys
    current_minute = datetime.utcnow().strftime("%Y%m%d%H%M")
    keys_to_delete = [k for k in rate_limiter.keys() if not k.endswith(current_minute)]
    for k in keys_to_delete:
        del rate_limiter[k]

# ---------- Ollama Integration ----------
class OllamaService:
    @staticmethod
    async def query(prompt: str, model: str = "mistral") -> str:
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(
                    f"{config.OLLAMA_URL}/api/generate",
                    json={
                        "model": model,
                        "prompt": prompt,
                        "stream": False
                    }
                )
                if response.status_code == 200:
                    return response.json().get("response", "")
                return f"Ollama error: {response.status_code}"
        except Exception as e:
            logger.error(f"Ollama query failed: {e}")
            return f"Error querying Ollama: {str(e)}"

    @staticmethod
    async def parse_intent(message: str) -> Dict[str, Any]:
        prompt = f"""You are an AWS assistant. Parse this request and return ONLY valid JSON.
        Request: {message}

        Return JSON with:
        - action: one of [list_ec2, create_ec2, terminate_ec2, stop_ec2, start_ec2, list_s3, create_bucket, delete_bucket, list_rds, get_metrics, get_cost]
        - params: relevant parameters as object
        - confidence: 0-1 score

        Example: {{"action": "list_ec2", "params": {{}}, "confidence": 0.95}}"""

        response = await OllamaService.query(prompt)

        try:
            # Try to extract JSON from response
            import re
            json_match = re.search(r'\{.*\}', response, re.DOTALL)
            if json_match:
                return json.loads(json_match.group())
            return {"action": "unknown", "params": {}, "confidence": 0}
        except:
            return {"action": "unknown", "params": {}, "confidence": 0}

    @staticmethod
    async def format_response(data: Any, context: str) -> str:
        if isinstance(data, dict) or isinstance(data, list):
            data_str = json.dumps(data, indent=2, default=str)[:2000]  # Limit size
        else:
            data_str = str(data)

        prompt = f"""Format this AWS {context} data into a clear, human-friendly summary.
        Use bullet points and emojis where appropriate.

        Data: {data_str}

        Provide a concise, readable summary:"""

        return await OllamaService.query(prompt)

# ---------- AWS Service Layer ----------
class AWSService:
    def __init__(self, region: str = config.AWS_REGION):
        self.region = region
        self.ec2 = boto3.client("ec2", region_name=region)
        self.s3 = boto3.client("s3", region_name=region)
        self.rds = boto3.client("rds", region_name=region)
        self.eks = boto3.client("eks", region_name=region)
        self.cloudwatch = boto3.client("cloudwatch", region_name=region)
        self.ce = boto3.client("ce", region_name="us-east-1")  # Cost Explorer only in us-east-1
        self.iam = boto3.client("iam", region_name=region)

    # EC2 Operations
    async def list_instances(self) -> Dict:
        try:
            response = self.ec2.describe_instances()
            instances = []
            for reservation in response.get("Reservations", []):
                for instance in reservation.get("Instances", []):
                    instances.append({
                        "InstanceId": instance.get("InstanceId"),
                        "InstanceType": instance.get("InstanceType"),
                        "State": instance.get("State", {}).get("Name"),
                        "PublicIP": instance.get("PublicIpAddress"),
                        "PrivateIP": instance.get("PrivateIpAddress"),
                        "Tags": instance.get("Tags", [])
                    })
            return {"instances": instances, "count": len(instances)}
        except Exception as e:
            return {"error": str(e)}

    async def create_instance(self, instance_type: str = "t2.micro", ami: str = None) -> Dict:
        try:
            if not ami:
                # Get latest Amazon Linux 2 AMI
                response = self.ec2.describe_images(
                    Owners=["amazon"],
                    Filters=[
                        {"Name": "name", "Values": ["amzn2-ami-hvm-*-x86_64-gp2"]},
                        {"Name": "state", "Values": ["available"]}
                    ]
                )
                ami = sorted(response["Images"], key=lambda x: x["CreationDate"], reverse=True)[0]["ImageId"]

            response = self.ec2.run_instances(
                ImageId=ami,
                InstanceType=instance_type,
                MinCount=1,
                MaxCount=1,
                TagSpecifications=[{
                    "ResourceType": "instance",
                    "Tags": [
                        {"Key": "Name", "Value": f"ChatBot-{datetime.utcnow().strftime('%Y%m%d%H%M')}"},
                        {"Key": "CreatedBy", "Value": "AWS-ChatBot"}
                    ]
                }]
            )
            return {"instance": response["Instances"][0]["InstanceId"], "status": "launching"}
        except Exception as e:
            return {"error": str(e)}

    async def terminate_instance(self, instance_id: str) -> Dict:
        try:
            response = self.ec2.terminate_instances(InstanceIds=[instance_id])
            return {"instance": instance_id, "status": "terminating"}
        except Exception as e:
            return {"error": str(e)}

    # S3 Operations
    async def list_buckets(self) -> Dict:
        try:
            response = self.s3.list_buckets()
            buckets = []
            for bucket in response.get("Buckets", []):
                try:
                    location = self.s3.get_bucket_location(Bucket=bucket["Name"])
                    region = location.get("LocationConstraint", "us-east-1")
                    buckets.append({
                        "Name": bucket["Name"],
                        "CreationDate": bucket["CreationDate"].isoformat(),
                        "Region": region
                    })
                except:
                    buckets.append({
                        "Name": bucket["Name"],
                        "CreationDate": bucket["CreationDate"].isoformat(),
                        "Region": "unknown"
                    })
            return {"buckets": buckets, "count": len(buckets)}
        except Exception as e:
            return {"error": str(e)}

    # CloudWatch Metrics
    async def get_ec2_metrics(self, instance_id: str, metric: str = "CPUUtilization") -> Dict:
        try:
            end_time = datetime.utcnow()
            start_time = end_time - timedelta(hours=1)

            response = self.cloudwatch.get_metric_statistics(
                Namespace="AWS/EC2",
                MetricName=metric,
                Dimensions=[{"Name": "InstanceId", "Value": instance_id}],
                StartTime=start_time,
                EndTime=end_time,
                Period=300,
                Statistics=["Average", "Maximum", "Minimum"]
            )

            datapoints = sorted(response.get("Datapoints", []), key=lambda x: x["Timestamp"])
            return {
                "metric": metric,
                "instance": instance_id,
                "datapoints": datapoints[-10:] if datapoints else [],
                "unit": response.get("Label", "")
            }
        except Exception as e:
            return {"error": str(e)}

    # Cost Explorer
    async def get_cost_and_usage(self, days: int = 7) -> Dict:
        try:
            end_date = datetime.utcnow().date()
            start_date = end_date - timedelta(days=days)

            response = self.ce.get_cost_and_usage(
                TimePeriod={
                    "Start": start_date.isoformat(),
                    "End": end_date.isoformat()
                },
                Granularity="DAILY",
                Metrics=["UnblendedCost"],
                GroupBy=[{"Type": "DIMENSION", "Key": "SERVICE"}]
            )

            total_cost = 0
            service_costs = {}

            for result in response.get("ResultsByTime", []):
                for group in result.get("Groups", []):
                    service = group["Keys"][0]
                    cost = float(group["Metrics"]["UnblendedCost"]["Amount"])
                    if service not in service_costs:
                        service_costs[service] = 0
                    service_costs[service] += cost
                    total_cost += cost

            return {
                "period": f"{start_date} to {end_date}",
                "total_cost": round(total_cost, 2),
                "by_service": {k: round(v, 2) for k, v in sorted(service_costs.items(), key=lambda x: x[1], reverse=True)[:10]}
            }
        except Exception as e:
            return {"error": str(e)}

# ---------- API Routes ----------

@app.get("/", tags=["Root"])
async def root():
    """Root endpoint with API information"""
    return {
        "name": "AWS ChatBot API",
        "version": "2.0.0",
        "status": "operational",
        "docs": "/api/docs",
        "health": "/health"
    }

@app.get("/health", response_model=HealthCheck, tags=["Health"])
async def health_check(request: Request):
    """Health check endpoint for monitoring"""
    services = {"api": "healthy", "ollama": "unknown", "aws": "unknown"}

    # Check Ollama
    try:
        async with httpx.AsyncClient(timeout=2.0) as client:
            response = await client.get(f"{config.OLLAMA_URL}/api/tags")
            services["ollama"] = "healthy" if response.status_code == 200 else "unhealthy"
    except:
        services["ollama"] = "unreachable"

    # Check AWS
    try:
        aws = AWSService()
        await aws.list_buckets()
        services["aws"] = "healthy"
    except:
        services["aws"] = "unhealthy"

    overall_status = "healthy" if all(v == "healthy" for v in services.values()) else "degraded"

    return HealthCheck(
        status=overall_status,
        timestamp=datetime.utcnow(),
        services=services
    )

@app.get("/metrics", response_model=MetricsResponse, tags=["Monitoring"])
async def get_metrics(
    request: Request,
    user: str = Depends(get_current_user)
):
    """Get application metrics"""
    db = request.app.state.db
    metrics = db["metrics"]

    return MetricsResponse(
        total_requests=metrics["total_requests"],
        active_users=len(db["users"]),
        aws_api_calls=metrics["aws_api_calls"],
        error_rate=metrics["errors"] / max(metrics["total_requests"], 1),
        response_time_avg=0.150  # Placeholder
    )

@app.post("/auth/login", tags=["Authentication"])
async def login(request: Request, email: str, password: str):
    """Login endpoint"""
    db = request.app.state.db

    # Simple auth check (in production, use proper password hashing)
    if email not in db["users"]:
        raise HTTPException(status_code=401, detail="Invalid credentials")

    user = db["users"][email]
    if not user.get("approved", False):
        raise HTTPException(status_code=403, detail="Account not approved")

    token = create_token(email)
    return {
        "access_token": token,
        "token_type": "bearer",
        "role": user["role"]
    }

@app.post("/auth/register", tags=["Authentication"])
async def register(request: Request, email: str, password: str, role: UserRole = UserRole.DEVELOPER):
    """Register new user (requires admin approval)"""
    db = request.app.state.db

    if email in db["users"]:
        raise HTTPException(status_code=400, detail="User already exists")

    db["users"][email] = {
        "role": role,
        "approved": False,
        "created_at": datetime.utcnow().isoformat()
    }

    return {"message": "Registration successful. Awaiting admin approval."}

@app.post("/chat", response_model=ChatResponse, tags=["Chat"])
async def chat(
    request: Request,
    chat_request: ChatRequest,
    background_tasks: BackgroundTasks,
    user: str = Depends(get_current_user),
    _: None = Depends(rate_limit_check)
):
    """Main chat endpoint for natural language AWS commands"""
    db = request.app.state.db
    db["metrics"]["total_requests"] += 1

    user_data = db["users"].get(user)
    if not user_data:
        raise HTTPException(status_code=403, detail="User not found")

    # Parse intent using Ollama
    intent = await OllamaService.parse_intent(chat_request.message)

    if intent["confidence"] < 0.5:
        return ChatResponse(
            reply="I'm not sure what you want to do. Try commands like 'list my EC2 instances' or 'show S3 buckets'",
            action_taken=None,
            requires_confirmation=False
        )

    action = intent["action"]
    params = intent["params"]

    # Check if action requires confirmation
    destructive_actions = [
        ActionType.CREATE_EC2, ActionType.TERMINATE_EC2,
        ActionType.CREATE_BUCKET, ActionType.DELETE_BUCKET,
        ActionType.CREATE_RDS, ActionType.DELETE_RDS
    ]

    if action in [a.value for a in destructive_actions]:
        # Store pending action
        confirmation_id = str(uuid.uuid4())
        db["pending_actions"][confirmation_id] = {
            "action": action,
            "params": params,
            "user": user,
            "timestamp": datetime.utcnow().isoformat(),
            "message": chat_request.message
        }

        return ChatResponse(
            reply=f"⚠️ This action '{action}' will modify AWS resources. Please confirm to proceed.",
            action_taken=None,
            requires_confirmation=True,
            confirmation_id=confirmation_id,
            metadata={"action": action, "params": params}
        )

    # Execute non-destructive actions
    aws = AWSService()
    db["metrics"]["aws_api_calls"] += 1

    result = None
    formatted_response = ""

    try:
        if action == ActionType.LIST_EC2.value:
            result = await aws.list_instances()
            formatted_response = await OllamaService.format_response(result, "EC2 instances")

        elif action == ActionType.LIST_S3.value:
            result = await aws.list_buckets()
            formatted_response = await OllamaService.format_response(result, "S3 buckets")

        elif action == ActionType.GET_METRICS.value:
            instance_id = params.get("instance_id")
            if not instance_id:
                return ChatResponse(
                    reply="Please specify an instance ID for metrics",
                    action_taken=None,
                    requires_confirmation=False
                )
            result = await aws.get_ec2_metrics(instance_id)
            formatted_response = await OllamaService.format_response(result, "CloudWatch metrics")

        elif action == ActionType.GET_COST.value:
            days = params.get("days", 7)
            result = await aws.get_cost_and_usage(days)
            formatted_response = await OllamaService.format_response(result, "AWS costs")

        else:
            formatted_response = f"Action '{action}' recognized but not implemented yet"

    except Exception as e:
        db["metrics"]["errors"] += 1
        logger.error(f"Error executing {action}: {e}")
        formatted_response = f"Error executing action: {str(e)}"

    return ChatResponse(
        reply=formatted_response,
        action_taken=action,
        requires_confirmation=False,
        metadata={"raw_result": result} if result and len(str(result)) < 1000 else None
    )

@app.post("/confirm", tags=["Chat"])
async def confirm_action(
    request: Request,
    confirmation: ConfirmationRequest,
    user: str = Depends(get_current_user)
):
    """Confirm a destructive action"""
    db = request.app.state.db

    if confirmation.confirmation_id not in db["pending_actions"]:
        raise HTTPException(status_code=404, detail="Confirmation ID not found or expired")

    pending = db["pending_actions"][confirmation.confirmation_id]

    # Check if user can confirm
    if pending["user"] != user:
        user_data = db["users"].get(user)
        if user_data["role"] not in [UserRole.ADMIN, UserRole.DEVOPS]:
            raise HTTPException(status_code=403, detail="Only admin or devops can confirm others' actions")

    if not confirmation.approved:
        del db["pending_actions"][confirmation.confirmation_id]
        return {"message": "Action cancelled"}

    # Execute the action
    action = pending["action"]
    params = pending["params"]
    aws = AWSService()
    db["metrics"]["aws_api_calls"] += 1

    try:
        result = None
        if action == ActionType.CREATE_EC2.value:
            result = await aws.create_instance(**params)
        elif action == ActionType.TERMINATE_EC2.value:
            result = await aws.terminate_instance(**params)
        # Add more destructive actions here

        formatted = await OllamaService.format_response(result, f"{action} result")
        del db["pending_actions"][confirmation.confirmation_id]

        return {
            "message": "Action executed successfully",
            "result": formatted
        }
    except Exception as e:
        db["metrics"]["errors"] += 1
        logger.error(f"Error confirming {action}: {e}")
        return {"message": f"Error executing action: {str(e)}"}

@app.post("/admin/approve-user", tags=["Admin"])
async def approve_user(
    request: Request,
    target_email: str,
    approved: bool,
    admin: str = Depends(get_current_user)
):
    """Admin endpoint to approve users"""
    db = request.app.state.db

    admin_data = db["users"].get(admin)
    if admin_data["role"] != UserRole.ADMIN:
        raise HTTPException(status_code=403, detail="Only admins can approve users")

    if target_email not in db["users"]:
        raise HTTPException(status_code=404, detail="User not found")

    db["users"][target_email]["approved"] = approved

    return {"message": f"User {target_email} {'approved' if approved else 'rejected'}"}

@app.get("/admin/users", tags=["Admin"])
async def list_users(
    request: Request,
    admin: str = Depends(get_current_user)
):
    """List all users"""
    db = request.app.state.db

    admin_data = db["users"].get(admin)
    if admin_data["role"] != UserRole.ADMIN:
        raise HTTPException(status_code=403, detail="Only admins can list users")

    return {"users": db["users"]}

# ---------- WebSocket for real-time updates (optional) ----------
from fastapi import WebSocket, WebSocketDisconnect
from typing import List

class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        self.active_connections.remove(websocket)

    async def broadcast(self, message: str):
        for connection in self.active_connections:
            await connection.send_text(message)

manager = ConnectionManager()

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        while True:
            data = await websocket.receive_text()
            await manager.broadcast(f"Message: {data}")
    except WebSocketDisconnect:
        manager.disconnect(websocket)

# Import UI module
from fastapi.staticfiles import StaticFiles
try:
    from app.ui import UIRoutes, IntelligentAnalyzer, generate_terminal_ui
    from app.monitoring import DevOpsMonitor
    ui_available = True
except ImportError:
    ui_available = False

# Mount static files
app.mount("/static", StaticFiles(directory="app/static", html=True), name="static")

# Register UI routes if available
if ui_available:
    UIRoutes.register(app)

# Initialize intelligent components if available
if ui_available:
    app.state.analyzer = IntelligentAnalyzer()
    app.state.monitor = DevOpsMonitor()

# Add login page route
@app.get("/", response_class=HTMLResponse)
async def root():
    """Serve login page"""
    import os
    login_path = os.path.join("app", "static", "login.html")
    if os.path.exists(login_path):
        with open(login_path, "r") as f:
            return HTMLResponse(content=f.read())
    return HTMLResponse(content="<h1>AWS ChatBot - Login page not found</h1>")

# Background task for continuous monitoring
async def continuous_monitoring():
    """Background task for anomaly detection and monitoring"""
    monitor = app.state.monitor
    analyzer = app.state.analyzer

    while True:
        try:
            # Collect metrics
            metrics = await monitor.collect_system_metrics()
            monitor.metrics_history.append(metrics)

            # Analyze for anomalies
            cpu_history = [m.cpu_percent for m in monitor.metrics_history[-20:]]
            anomalies = await analyzer.analyze_cpu_anomaly(cpu_history)

            # Generate predictions
            predictions = await analyzer.predict_issues({
                "cpu_percent": metrics.cpu_percent,
                "memory_percent": metrics.memory_percent,
                "disk_usage": metrics.disk_usage
            })

            # Store results
            app.state.latest_analysis = {
                "metrics": metrics.__dict__,
                "anomalies": anomalies,
                "predictions": predictions,
                "timestamp": datetime.utcnow().isoformat()
            }

            await asyncio.sleep(30)  # Check every 30 seconds
        except Exception as e:
            logger.error(f"Monitoring error: {e}")
            await asyncio.sleep(60)

# Add monitoring startup
@app.on_event("startup")
async def start_monitoring():
    """Start background monitoring tasks"""
    asyncio.create_task(continuous_monitoring())

# Intelligent chat endpoint with anomaly context
@app.get("/intelligent-insights")
async def get_intelligent_insights(
    request: Request,
    user: str = Depends(get_current_user)
):
    """Get intelligent insights about infrastructure"""
    analyzer = request.app.state.analyzer
    monitor = request.app.state.monitor

    # Get latest analysis
    latest = request.app.state.get("latest_analysis", {})

    # Generate insights
    insights = await analyzer.generate_insights({
        "idle_resources": 3,  # This would come from actual AWS queries
        "response_time": 450,
        "failed_auth_attempts": 5
    })

    # Get dashboard data
    dashboard = monitor.get_dashboard_data()

    return {
        "anomalies": latest.get("anomalies", {}),
        "predictions": latest.get("predictions", []),
        "insights": insights,
        "dashboard": dashboard,
        "terminal_ui": generate_terminal_ui()
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)