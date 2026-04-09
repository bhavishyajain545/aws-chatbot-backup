# 📖 AWS ChatBot - Code Documentation

## Table of Contents
- [Architecture Overview](#architecture-overview)
- [Main Application (app/main.py)](#main-application-appmainpy)
- [FastAPI Configuration](#fastapi-configuration)
- [Authentication & Security](#authentication--security)
- [Natural Language Processing](#natural-language-processing)
- [AWS Service Integration](#aws-service-integration)
- [Database Schema](#database-schema)
- [Monitoring & Metrics](#monitoring--metrics)
- [MCP Chrome Server](#mcp-chrome-server)
- [Deployment Configuration](#deployment-configuration)

---

## Architecture Overview

### Component Diagram

```
┌─────────────────────────────────────────────────────────────┐
│                      AWS ChatBot System                      │
├─────────────────────────────────────────────────────────────┤
│                                                               │
│  ┌──────────────┐      ┌──────────────┐      ┌───────────┐ │
│  │   FastAPI    │─────▶│    Ollama    │─────▶│  Prompt   │ │
│  │   Backend    │      │     LLM      │      │  Engine   │ │
│  └──────────────┘      └──────────────┘      └───────────┘ │
│         │                                            │       │
│         │                                            ▼       │
│         │                                    ┌───────────┐  │
│         │                                    │  Intent   │  │
│         │                                    │  Parser   │  │
│         │                                    └───────────┘  │
│         │                                            │       │
│         ▼                                            │       │
│  ┌──────────────┐                                   │       │
│  │   SQLite     │                                   │       │
│  │   Database   │                                   │       │
│  └──────────────┘                                   │       │
│         │                                            │       │
│         │                                            ▼       │
│         │                                    ┌───────────┐  │
│         │                                    │  AWS      │  │
│         └────────────────────────────────────│  Boto3    │  │
│                                              └───────────┘  │
│                                                      │       │
│                                                      ▼       │
│                                              ┌───────────┐  │
│                                              │   AWS     │  │
│                                              │ Services  │  │
│                                              └───────────┘  │
└─────────────────────────────────────────────────────────────┘
```

### Key Files & Their Roles

| File | Lines | Purpose |
|------|-------|---------|
| `app/main.py` | ~800 | Main FastAPI application with chat endpoint |
| `app/main_v2.py` | ~1200 | Enhanced version with streaming & advanced features |
| `app/main_production.py` | ~1000 | Production-optimized version with monitoring |
| `app/ui.py` | ~500 | Terminal UI and web interface |
| `app/monitoring.py` | ~200 | Prometheus metrics & health checks |
| `mcp-chrome-screenshot-server.js` | ~200 | MCP screenshot server (Node.js) |

---

## Main Application (app/main.py)

### Imports & Configuration

```python
from fastapi import FastAPI, HTTPException, BackgroundTasks, Request, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
import boto3
import httpx
import jwt

class Config:
    OLLAMA_URL = os.getenv("OLLAMA_URL", "http://ollama:11434")
    JWT_SECRET = os.getenv("JWT_SECRET", "secret-key")
    JWT_ALGORITHM = "HS256"
    JWT_EXPIRATION_HOURS = 24
    AWS_REGION = os.getenv("AWS_DEFAULT_REGION", "us-east-1")
    RATE_LIMIT = 100  # requests per minute
```

**Key Dependencies:**
- **FastAPI** - Async web framework with OpenAPI support
- **Boto3** - AWS SDK for Python
- **httpx** - Async HTTP client for Ollama communication
- **PyJWT** - JSON Web Token authentication
- **Pydantic** - Data validation using Python type hints

---

## FastAPI Configuration

### Application Initialization

```python
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifecycle manager for startup/shutdown events"""
    # Startup
    logger.info("Starting AWS ChatBot...")
    await init_database()
    await warm_up_ollama()
    yield
    # Shutdown
    logger.info("Shutting down...")
    await cleanup_sessions()

app = FastAPI(
    title="AWS ChatBot API",
    description="Natural Language AWS Infrastructure Management",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json"
)

# CORS middleware for web UI
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
```

**Startup Sequence:**
1. Initialize SQLite database (create tables if not exist)
2. Warm up Ollama LLM (load model into memory)
3. Clean up expired sessions
4. Register exception handlers

---

## Authentication & Security

### User Roles (RBAC)

```python
class UserRole(str, Enum):
    ADMIN = "admin"          # Full access + user management
    DEVOPS = "devops"        # Infrastructure management
    DEVELOPER = "developer"  # Read + limited write
    VIEWER = "viewer"        # Read-only access
```

### JWT Token Generation

```python
def create_access_token(data: dict) -> str:
    """Generate JWT token with expiration"""
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(hours=config.JWT_EXPIRATION_HOURS)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, config.JWT_SECRET, algorithm=config.JWT_ALGORITHM)
    return encoded_jwt

def verify_token(token: str) -> dict:
    """Verify and decode JWT token"""
    try:
        payload = jwt.decode(token, config.JWT_SECRET, algorithms=[config.JWT_ALGORITHM])
        return payload
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token")
```

### Authentication Dependency

```python
security = HTTPBearer()

async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    """FastAPI dependency to get authenticated user"""
    token = credentials.credentials
    payload = verify_token(token)
    user_id = payload.get("sub")
    role = payload.get("role")
    
    if not user_id:
        raise HTTPException(status_code=401, detail="Invalid authentication")
    
    return {"user_id": user_id, "role": role}
```

### Permission Checking

```python
def check_permission(user: dict, required_role: UserRole) -> bool:
    """Check if user has required role"""
    role_hierarchy = {
        UserRole.ADMIN: 4,
        UserRole.DEVOPS: 3,
        UserRole.DEVELOPER: 2,
        UserRole.VIEWER: 1
    }
    
    user_level = role_hierarchy.get(user["role"], 0)
    required_level = role_hierarchy.get(required_role, 0)
    
    return user_level >= required_level
```

---

## Natural Language Processing

### Ollama Integration

```python
async def chat_with_ollama(prompt: str, system_prompt: str = None) -> str:
    """Send prompt to Ollama LLM and get response"""
    async with httpx.AsyncClient() as client:
        response = await client.post(
            f"{config.OLLAMA_URL}/api/generate",
            json={
                "model": "mistral",
                "prompt": prompt,
                "system": system_prompt,
                "stream": False
            },
            timeout=30.0
        )
        result = response.json()
        return result.get("response", "")
```

### Intent Parsing System Prompt

```python
INTENT_SYSTEM_PROMPT = """
You are an AWS infrastructure assistant. Parse user commands into structured actions.

Supported AWS Services:
- EC2: list, create, terminate, stop, start, reboot
- S3: list buckets, create bucket, delete bucket, list objects
- RDS: list databases, create, delete
- EKS: list clusters, describe cluster
- CloudWatch: get metrics, get alarms
- Cost Explorer: get cost analysis
- IAM: list users, list roles

Output Format (JSON):
{
  "action": "list_ec2|create_ec2|...",
  "parameters": {
    "instance_id": "i-12345",
    "instance_type": "t2.micro",
    ...
  },
  "requires_confirmation": true|false,
  "reasoning": "Brief explanation"
}

Examples:
User: "Show me all EC2 instances"
{
  "action": "list_ec2",
  "parameters": {},
  "requires_confirmation": false,
  "reasoning": "List operation is read-only"
}

User: "Create a t2.micro instance"
{
  "action": "create_ec2",
  "parameters": {"instance_type": "t2.micro"},
  "requires_confirmation": true,
  "reasoning": "Creates new resources, requires confirmation"
}
"""
```

### Chat Endpoint Flow

```python
@app.post("/chat", response_model=ChatResponse)
async def chat(
    request: ChatRequest,
    user: dict = Depends(get_current_user)
):
    """Main chat endpoint for natural language commands"""
    
    # 1. Build full prompt with context
    full_prompt = f"{INTENT_SYSTEM_PROMPT}\n\nUser: {request.message}"
    
    # 2. Get LLM response
    llm_response = await chat_with_ollama(full_prompt)
    
    # 3. Parse JSON intent
    try:
        intent = json.loads(llm_response)
        action = intent["action"]
        params = intent["parameters"]
        requires_confirmation = intent["requires_confirmation"]
    except json.JSONDecodeError:
        # Fallback: extract action from text
        action = extract_action_from_text(llm_response)
    
    # 4. Check permissions
    if not check_permission(user, get_required_role(action)):
        raise HTTPException(status_code=403, detail="Insufficient permissions")
    
    # 5. Handle confirmation flow for destructive actions
    if requires_confirmation:
        confirmation_id = str(uuid.uuid4())
        await store_pending_confirmation(confirmation_id, action, params, user["user_id"])
        
        return ChatResponse(
            reply=f"⚠️ This action requires confirmation: {action}\n"
                  f"Parameters: {params}\n"
                  f"Reply with confirmation ID to proceed.",
            action_taken=None,
            requires_confirmation=True,
            confirmation_id=confirmation_id
        )
    
    # 6. Execute AWS action
    result = await execute_aws_action(action, params)
    
    # 7. Log to database
    await log_chat_interaction(user["user_id"], request.message, result, action)
    
    return ChatResponse(
        reply=result,
        action_taken=action,
        requires_confirmation=False
    )
```

---

## AWS Service Integration

### Service Clients

```python
class AWSService:
    """Centralized AWS service client manager"""
    
    def __init__(self):
        self.ec2 = boto3.client('ec2', region_name=config.AWS_REGION)
        self.s3 = boto3.client('s3', region_name=config.AWS_REGION)
        self.rds = boto3.client('rds', region_name=config.AWS_REGION)
        self.eks = boto3.client('eks', region_name=config.AWS_REGION)
        self.cloudwatch = boto3.client('cloudwatch', region_name=config.AWS_REGION)
        self.ce = boto3.client('ce', region_name=config.AWS_REGION)  # Cost Explorer
        self.iam = boto3.client('iam')
```

### Action Execution

```python
async def execute_aws_action(action: str, params: dict) -> str:
    """Execute AWS action based on parsed intent"""
    aws = AWSService()
    
    # EC2 Actions
    if action == "list_ec2":
        response = aws.ec2.describe_instances()
        instances = []
        for reservation in response['Reservations']:
            for instance in reservation['Instances']:
                instances.append({
                    'id': instance['InstanceId'],
                    'type': instance['InstanceType'],
                    'state': instance['State']['Name'],
                    'ip': instance.get('PublicIpAddress', 'N/A')
                })
        return format_ec2_list(instances)
    
    elif action == "create_ec2":
        instance_type = params.get('instance_type', 't2.micro')
        ami_id = params.get('ami_id', 'ami-0c55b159cbfafe1f0')  # Amazon Linux 2
        
        response = aws.ec2.run_instances(
            ImageId=ami_id,
            InstanceType=instance_type,
            MinCount=1,
            MaxCount=1
        )
        instance_id = response['Instances'][0]['InstanceId']
        return f"✅ Created EC2 instance: {instance_id} ({instance_type})"
    
    elif action == "terminate_ec2":
        instance_id = params['instance_id']
        aws.ec2.terminate_instances(InstanceIds=[instance_id])
        return f"✅ Terminated EC2 instance: {instance_id}"
    
    # S3 Actions
    elif action == "list_s3":
        response = aws.s3.list_buckets()
        buckets = [bucket['Name'] for bucket in response['Buckets']]
        return f"📦 S3 Buckets ({len(buckets)}):\n" + "\n".join(f"- {b}" for b in buckets)
    
    elif action == "create_bucket":
        bucket_name = params['bucket_name']
        aws.s3.create_bucket(Bucket=bucket_name)
        return f"✅ Created S3 bucket: {bucket_name}"
    
    # RDS Actions
    elif action == "list_rds":
        response = aws.rds.describe_db_instances()
        databases = []
        for db in response['DBInstances']:
            databases.append({
                'id': db['DBInstanceIdentifier'],
                'engine': db['Engine'],
                'status': db['DBInstanceStatus']
            })
        return format_rds_list(databases)
    
    # CloudWatch Metrics
    elif action == "get_metrics":
        instance_id = params['instance_id']
        metric_name = params.get('metric_name', 'CPUUtilization')
        
        response = aws.cloudwatch.get_metric_statistics(
            Namespace='AWS/EC2',
            MetricName=metric_name,
            Dimensions=[{'Name': 'InstanceId', 'Value': instance_id}],
            StartTime=datetime.utcnow() - timedelta(hours=1),
            EndTime=datetime.utcnow(),
            Period=300,
            Statistics=['Average']
        )
        return format_metrics(response['Datapoints'])
    
    # Cost Explorer
    elif action == "get_cost":
        time_period = params.get('period', 'MONTHLY')
        
        response = aws.ce.get_cost_and_usage(
            TimePeriod={
                'Start': (datetime.utcnow() - timedelta(days=30)).strftime('%Y-%m-%d'),
                'End': datetime.utcnow().strftime('%Y-%m-%d')
            },
            Granularity=time_period,
            Metrics=['UnblendedCost'],
            GroupBy=[{'Type': 'DIMENSION', 'Key': 'SERVICE'}]
        )
        return format_cost_report(response)
    
    else:
        raise HTTPException(status_code=400, detail=f"Unknown action: {action}")
```

### Error Handling

```python
@app.exception_handler(boto3.exceptions.Boto3Error)
async def aws_exception_handler(request: Request, exc: Exception):
    """Handle AWS API errors gracefully"""
    logger.error(f"AWS API Error: {exc}")
    return JSONResponse(
        status_code=500,
        content={
            "error": "AWS API Error",
            "message": str(exc),
            "suggestion": "Check AWS credentials and permissions"
        }
    )
```

---

## Database Schema

### SQLite Initialization

```python
async def init_database():
    """Initialize SQLite database with schema"""
    conn = sqlite3.connect('data/aws_chatbot.db')
    cursor = conn.cursor()
    
    # Users table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            user_id TEXT PRIMARY KEY,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Sessions table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS sessions (
            session_id TEXT PRIMARY KEY,
            user_id TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            expires_at TIMESTAMP,
            metadata JSON,
            FOREIGN KEY (user_id) REFERENCES users(user_id)
        )
    ''')
    
    # Chat history
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS chat_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id TEXT,
            user_id TEXT,
            message TEXT,
            response TEXT,
            action_taken TEXT,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (session_id) REFERENCES sessions(session_id),
            FOREIGN KEY (user_id) REFERENCES users(user_id)
        )
    ''')
    
    # Pending confirmations
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS confirmations (
            confirmation_id TEXT PRIMARY KEY,
            user_id TEXT NOT NULL,
            action TEXT NOT NULL,
            params JSON,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            expires_at TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(user_id)
        )
    ''')
    
    # Create indexes
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_chat_user ON chat_history(user_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_chat_timestamp ON chat_history(timestamp)')
    
    conn.commit()
    conn.close()
```

### Database Queries

```python
async def log_chat_interaction(user_id: str, message: str, response: str, action: str):
    """Log chat interaction to database"""
    conn = sqlite3.connect('data/aws_chatbot.db')
    cursor = conn.cursor()
    
    cursor.execute('''
        INSERT INTO chat_history (user_id, message, response, action_taken)
        VALUES (?, ?, ?, ?)
    ''', (user_id, message, response, action))
    
    conn.commit()
    conn.close()

async def get_chat_history(user_id: str, limit: int = 50) -> List[dict]:
    """Retrieve chat history for user"""
    conn = sqlite3.connect('data/aws_chatbot.db')
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT message, response, action_taken, timestamp
        FROM chat_history
        WHERE user_id = ?
        ORDER BY timestamp DESC
        LIMIT ?
    ''', (user_id, limit))
    
    rows = cursor.fetchall()
    conn.close()
    
    return [
        {
            'message': row[0],
            'response': row[1],
            'action': row[2],
            'timestamp': row[3]
        }
        for row in rows
    ]
```

---

## Monitoring & Metrics

### Prometheus Metrics (app/monitoring.py)

```python
from prometheus_client import Counter, Histogram, Gauge, generate_latest
from fastapi import Response

# Define metrics
http_requests_total = Counter(
    'http_requests_total',
    'Total HTTP requests',
    ['method', 'endpoint', 'status']
)

http_request_duration_seconds = Histogram(
    'http_request_duration_seconds',
    'HTTP request duration in seconds',
    ['method', 'endpoint']
)

aws_api_calls_total = Counter(
    'aws_api_calls_total',
    'Total AWS API calls',
    ['service', 'action', 'status']
)

llm_inference_duration_seconds = Histogram(
    'llm_inference_duration_seconds',
    'LLM inference duration in seconds'
)

chat_sessions_active = Gauge(
    'chat_sessions_active',
    'Number of active chat sessions'
)

# Middleware for automatic metrics
@app.middleware("http")
async def metrics_middleware(request: Request, call_next):
    start_time = time.time()
    
    response = await call_next(request)
    
    duration = time.time() - start_time
    
    http_requests_total.labels(
        method=request.method,
        endpoint=request.url.path,
        status=response.status_code
    ).inc()
    
    http_request_duration_seconds.labels(
        method=request.method,
        endpoint=request.url.path
    ).observe(duration)
    
    return response

# Metrics endpoint
@app.get("/metrics")
async def metrics():
    """Prometheus metrics endpoint"""
    return Response(content=generate_latest(), media_type="text/plain")
```

### Health Checks

```python
@app.get("/health")
async def health_check():
    """Liveness probe"""
    return {"status": "ok"}

@app.get("/ready")
async def readiness_check():
    """Readiness probe - check dependencies"""
    checks = {}
    
    # Check Ollama
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(f"{config.OLLAMA_URL}/api/tags", timeout=5.0)
            checks["ollama"] = response.status_code == 200
    except:
        checks["ollama"] = False
    
    # Check database
    try:
        conn = sqlite3.connect('data/aws_chatbot.db')
        conn.execute('SELECT 1')
        conn.close()
        checks["database"] = True
    except:
        checks["database"] = False
    
    # Check AWS credentials
    try:
        boto3.client('sts').get_caller_identity()
        checks["aws"] = True
    except:
        checks["aws"] = False
    
    all_ok = all(checks.values())
    status_code = 200 if all_ok else 503
    
    return JSONResponse(
        content={"ready": all_ok, "checks": checks},
        status_code=status_code
    )
```

---

## MCP Chrome Server

### Screenshot Server (mcp-chrome-screenshot-server.js)

```javascript
const puppeteer = require('puppeteer');
const express = require('express');

const app = express();
app.use(express.json());

let browser = null;

// Initialize Puppeteer
async function initBrowser() {
    browser = await puppeteer.launch({
        headless: true,
        args: ['--no-sandbox', '--disable-setuid-sandbox']
    });
}

// Screenshot endpoint
app.post('/screenshot', async (req, res) => {
    const { url, selector, fullPage } = req.body;
    
    try {
        const page = await browser.newPage();
        await page.setViewport({ width: 1920, height: 1080 });
        await page.goto(url, { waitUntil: 'networkidle2' });
        
        let screenshot;
        if (selector) {
            const element = await page.$(selector);
            screenshot = await element.screenshot({ encoding: 'base64' });
        } else {
            screenshot = await page.screenshot({
                fullPage: fullPage || false,
                encoding: 'base64'
            });
        }
        
        await page.close();
        
        res.json({ success: true, screenshot });
    } catch (error) {
        res.status(500).json({ success: false, error: error.message });
    }
});

// Health check
app.get('/health', (req, res) => {
    res.json({ status: 'ok' });
});

// Start server
initBrowser().then(() => {
    app.listen(3000, () => {
        console.log('MCP Screenshot Server running on port 3000');
    });
});
```

---

## Deployment Configuration

### Docker Compose (docker-compose.yml)

```yaml
version: '3.8'

services:
  aws-chatbot:
    build: .
    container_name: aws_chatbot
    ports:
      - "8002:8000"
    environment:
      - OLLAMA_URL=http://ollama:11434
      - AWS_ACCESS_KEY_ID=${AWS_ACCESS_KEY_ID}
      - AWS_SECRET_ACCESS_KEY=${AWS_SECRET_ACCESS_KEY}
      - AWS_DEFAULT_REGION=${AWS_DEFAULT_REGION}
      - JWT_SECRET=${JWT_SECRET}
    volumes:
      - ./data:/app/data
      - ./logs:/app/logs
    depends_on:
      - ollama
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8000/health"]
      interval: 30s
      timeout: 10s
      retries: 3
    restart: unless-stopped

  ollama:
    image: ollama/ollama:latest
    container_name: ollama
    ports:
      - "11434:11434"
    volumes:
      - ollama_data:/root/.ollama
    restart: unless-stopped

  prometheus:
    image: prom/prometheus:latest
    container_name: prometheus
    ports:
      - "9090:9090"
    volumes:
      - ./config/prometheus.yml:/etc/prometheus/prometheus.yml
      - prometheus_data:/prometheus
    profiles: ["monitoring"]

  grafana:
    image: grafana/grafana:latest
    container_name: grafana
    ports:
      - "3000:3000"
    volumes:
      - grafana_data:/var/lib/grafana
    profiles: ["monitoring"]

volumes:
  ollama_data:
  prometheus_data:
  grafana_data:
```

### Kubernetes Deployment (infrastructure/kubernetes.yaml)

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: aws-chatbot
  namespace: aws-chatbot
spec:
  replicas: 3
  selector:
    matchLabels:
      app: aws-chatbot
  template:
    metadata:
      labels:
        app: aws-chatbot
    spec:
      serviceAccountName: aws-chatbot
      containers:
      - name: aws-chatbot
        image: aws-chatbot:latest
        ports:
        - containerPort: 8000
        env:
        - name: OLLAMA_URL
          value: "http://ollama-service:11434"
        - name: AWS_REGION
          valueFrom:
            configMapKeyRef:
              name: aws-chatbot-config
              key: aws-region
        resources:
          requests:
            memory: "512Mi"
            cpu: "500m"
          limits:
            memory: "2Gi"
            cpu: "2000m"
        livenessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 30
          periodSeconds: 10
        readinessProbe:
          httpGet:
            path: /ready
            port: 8000
          initialDelaySeconds: 10
          periodSeconds: 5
---
apiVersion: v1
kind: Service
metadata:
  name: aws-chatbot-service
spec:
  selector:
    app: aws-chatbot
  ports:
  - port: 80
    targetPort: 8000
  type: LoadBalancer
```

---

## Performance Optimizations

### 1. **Connection Pooling**

```python
# Reuse boto3 clients across requests
from functools import lru_cache

@lru_cache(maxsize=10)
def get_aws_client(service_name: str):
    """Cached AWS client creation"""
    return boto3.client(service_name, region_name=config.AWS_REGION)
```

### 2. **Async Database Operations**

```python
import aiosqlite

async def async_log_chat(user_id: str, message: str, response: str):
    """Async database logging"""
    async with aiosqlite.connect('data/aws_chatbot.db') as db:
        await db.execute('''
            INSERT INTO chat_history (user_id, message, response)
            VALUES (?, ?, ?)
        ''', (user_id, message, response))
        await db.commit()
```

### 3. **Caching with Redis**

```python
from redis import Redis
import pickle

redis_client = Redis(host='localhost', port=6379, decode_responses=False)

async def cached_aws_call(cache_key: str, func, *args, ttl=300):
    """Cache AWS API responses"""
    cached = redis_client.get(cache_key)
    if cached:
        return pickle.loads(cached)
    
    result = func(*args)
    redis_client.setex(cache_key, ttl, pickle.dumps(result))
    return result
```

---

## Security Best Practices

### 1. **Input Validation**

```python
from pydantic import validator

class ChatRequest(BaseModel):
    message: str
    
    @validator('message')
    def message_must_not_be_empty(cls, v):
        if not v or not v.strip():
            raise ValueError('Message cannot be empty')
        if len(v) > 2000:
            raise ValueError('Message too long (max 2000 chars)')
        return v.strip()
```

### 2. **Rate Limiting**

```python
from slowapi import Limiter
from slowapi.util import get_remote_address

limiter = Limiter(key_func=get_remote_address)
app.state.limiter = limiter

@app.post("/chat")
@limiter.limit("100/minute")
async def chat(request: Request, chat_request: ChatRequest):
    # ... chat logic
    pass
```

### 3. **SQL Injection Prevention**

```python
# Always use parameterized queries
cursor.execute(
    'SELECT * FROM users WHERE email = ?',
    (email,)  # Parameterized - safe
)

# NEVER use string formatting
# cursor.execute(f'SELECT * FROM users WHERE email = {email}')  # Unsafe!
```

---

## Testing

### Unit Tests (app/test_ui.py)

```python
import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_health_check():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}

def test_chat_unauthorized():
    response = client.post("/chat", json={"message": "List EC2 instances"})
    assert response.status_code == 401

def test_chat_authorized():
    # Login first
    login_response = client.post("/auth/login", json={
        "email": "test@example.com",
        "password": "testpass"
    })
    token = login_response.json()["access_token"]
    
    # Chat with token
    response = client.post(
        "/chat",
        json={"message": "List EC2 instances"},
        headers={"Authorization": f"Bearer {token}"}
    )
    assert response.status_code == 200
    assert "reply" in response.json()
```

---

## Troubleshooting Guide

### Common Issues & Solutions

**Issue:** "Ollama connection failed"
```python
# Check connectivity
async with httpx.AsyncClient() as client:
    response = await client.get("http://ollama:11434/api/tags")
    print(response.json())

# Solution: Ensure Ollama container is running
docker ps | grep ollama
docker logs ollama
```

**Issue:** "AWS credentials not found"
```python
# Verify credentials
import boto3
sts = boto3.client('sts')
identity = sts.get_caller_identity()
print(f"Account: {identity['Account']}")

# Solution: Set environment variables or use IAM role
export AWS_ACCESS_KEY_ID=xxx
export AWS_SECRET_ACCESS_KEY=xxx
```

**Issue:** "Database locked"
```python
# Fix: Use WAL mode for concurrent access
conn = sqlite3.connect('data/aws_chatbot.db')
conn.execute('PRAGMA journal_mode=WAL')
conn.close()
```

---

## Future Enhancements

### Planned Features

1. **Multi-Region Support**
   - Query resources across all AWS regions
   - Region-specific action routing

2. **Advanced Analytics**
   - Cost anomaly detection
   - Resource utilization trends
   - Predictive scaling recommendations

3. **Webhook Integration**
   - Slack/Teams notifications
   - PagerDuty alerting
   - Custom webhook endpoints

4. **Voice Interface**
   - Speech-to-text input
   - Text-to-speech responses
   - Voice command support

5. **Resource Templates**
   - Pre-defined infrastructure templates
   - CloudFormation integration
   - Terraform code generation

---

<div align="center">

**📚 End of Code Documentation**

For more information, see:
- [README.md](README.md) - Project overview
- [DEPLOYMENT.md](DEPLOYMENT.md) - Deployment guide
- [FINAL_SUMMARY.md](FINAL_SUMMARY.md) - Project summary

</div>
