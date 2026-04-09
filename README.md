# 🚀 AWS ChatBot - Natural Language AWS Infrastructure Management

<div align="center">

![Python](https://img.shields.io/badge/Python-3.11-3776AB?style=for-the-badge&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.104-009688?style=for-the-badge&logo=fastapi&logoColor=white)
![Ollama](https://img.shields.io/badge/Ollama-LLM-FF6F00?style=for-the-badge&logo=ai&logoColor=white)
![AWS](https://img.shields.io/badge/AWS-SDK-FF9900?style=for-the-badge&logo=amazon-aws&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-Ready-2496ED?style=for-the-badge&logo=docker&logoColor=white)

**Control your AWS infrastructure using natural language powered by Ollama LLM**

[Features](#-features) • [Quick Start](#-quick-start) • [Architecture](#-architecture) • [Documentation](#-documentation) • [Security](#-security)

</div>

---

## 📖 Overview

**AWS ChatBot** is a production-ready FastAPI application that enables natural language control of AWS infrastructure. Built with Ollama LLM for intent parsing and boto3 for AWS interactions, it provides a secure, role-based interface for managing cloud resources.

### **Key Highlights:**
- 🤖 **Natural Language Processing** - Powered by Ollama (Mistral/Llama2)
- ☁️ **Multi-Service AWS Support** - EC2, S3, RDS, EKS, CloudWatch, Cost Explorer, IAM
- 🔐 **Enterprise Security** - JWT auth, RBAC, destructive action confirmation
- 📊 **Built-in Monitoring** - Prometheus metrics, health checks, DevOps dashboard
- 🐳 **Production Ready** - Docker, Kubernetes, Terraform deployment options
- 📚 **OpenAPI Spec-Driven** - Auto-generated docs, type-safe clients
- 🖥️ **MCP Chrome Integration** - Screenshot capabilities for debugging

---

## ✨ Features

<table>
<tr>
<td width="50%">

### 🎯 Core Features
- **Natural Language Commands** - "Show me all EC2 instances"
- **Intent Recognition** - LLM-powered command parsing
- **Destructive Action Protection** - Confirmation flow for create/delete
- **Multi-Account Support** - AWS IAM role assumption
- **Rate Limiting** - 100 requests/minute default
- **Async Processing** - Background task execution
- **Real-time Streaming** - Server-Sent Events for long operations

</td>
<td width="50%">

### 🔧 AWS Services Supported
- **EC2**: List, create, terminate, stop, start, reboot
- **S3**: List buckets, create, delete, list objects
- **RDS**: List instances, create, delete
- **EKS**: List/describe clusters
- **CloudWatch**: Metrics, alarms
- **Cost Explorer**: Cost analysis
- **IAM**: List users/roles

</td>
</tr>
</table>

---

## 🏗️ Architecture

### High-Level Flow

```
┌──────────┐      ┌────────────┐      ┌────────────┐      ┌─────────┐
│  User    │─────▶│  FastAPI   │─────▶│   Ollama   │─────▶│  Intent │
│  (Chat)  │      │  Backend   │      │    LLM     │      │  Parser │
└──────────┘      └────────────┘      └────────────┘      └─────────┘
                        │                                        │
                        │                                        ▼
                        │                                  ┌──────────┐
                        │                                  │AWS Boto3 │
                        │                                  │ Services │
                        │                                  └──────────┘
                        │                                        │
                        │                                        ▼
                        │                                  ┌──────────┐
                        └──────────────────────────────────│   AWS    │
                                                           │Resources │
                                                           └──────────┘
```

### Technology Stack

| Layer | Technology | Purpose |
|-------|-----------|---------|
| **API Framework** | FastAPI | Async HTTP server, OpenAPI support |
| **LLM** | Ollama (Mistral/Llama2) | Natural language understanding |
| **AWS SDK** | Boto3 | AWS service interactions |
| **Auth** | JWT | Stateless authentication |
| **Database** | SQLite | Chat history, user sessions |
| **Monitoring** | Prometheus + Grafana | Metrics & dashboards |
| **Container** | Docker + Docker Compose | Local & production deployment |
| **Orchestration** | Kubernetes | Production deployment |
| **IaC** | Terraform | AWS infrastructure |

---

## 🔧 Quick Start

### Prerequisites

| Requirement | Minimum | Recommended |
|------------|---------|-------------|
| Docker | 20.10+ | 24.0+ |
| Docker Compose | 2.0+ | 2.20+ |
| RAM | 4GB | 8GB (for Ollama) |
| AWS Account | Yes | With IAM role |

### Installation

#### Method 1: Docker Compose (Recommended)

```bash
# 1. Clone repository
git clone https://github.com/bhavishyajain545/aws-chatbot-backup.git
cd aws-chatbot-backup

# 2. Configure AWS credentials
cp .env.example .env
nano .env  # Add AWS credentials

# 3. Deploy
chmod +x scripts/deploy.sh
./scripts/deploy.sh

# 4. Verify
curl http://localhost:8002/health
```

#### Method 2: Native Python

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Set environment variables
export AWS_ACCESS_KEY_ID=your-key
export AWS_SECRET_ACCESS_KEY=your-secret
export OLLAMA_URL=http://localhost:11434

# 3. Run Ollama separately
docker run -d -p 11434:11434 --name ollama ollama/ollama
docker exec ollama ollama pull mistral

# 4. Start application
uvicorn app.main:app --reload --host 0.0.0.0 --port 8002
```

#### Method 3: Production (Kubernetes)

```bash
# 1. Update Kubernetes config
kubectl apply -f infrastructure/kubernetes.yaml

# 2. Verify deployment
kubectl get pods -n aws-chatbot

# 3. Access service
kubectl port-forward svc/aws-chatbot 8002:8002
```

---

## 📚 Documentation

<table>
<tr>
<td align="center" width="25%">
<b>📖 Code Docs</b><br/>
<a href="CODE_DOCUMENTATION.md">CODE_DOCUMENTATION.md</a><br/>
<sub>Complete code walkthrough</sub>
</td>
<td align="center" width="25%">
<b>🚀 Deployment</b><br/>
<a href="DEPLOYMENT.md">DEPLOYMENT.md</a><br/>
<sub>Production deployment guide</sub>
</td>
<td align="center" width="25%">
<b>📋 Summary</b><br/>
<a href="FINAL_SUMMARY.md">FINAL_SUMMARY.md</a><br/>
<sub>Project summary</sub>
</td>
<td align="center" width="25%">
<b>🖥️ MCP Setup</b><br/>
<a href="MCP_CHROME_SETUP.md">MCP_CHROME_SETUP.md</a><br/>
<sub>Chrome screenshot server</sub>
</td>
</tr>
</table>

---

## 🎬 Usage Examples

### Natural Language Commands

```bash
# List Resources
"Show me all EC2 instances"
"List my S3 buckets"
"What are my RDS databases?"
"Show all EKS clusters"

# Metrics & Monitoring
"Show CPU usage for instance i-123456"
"What's my AWS cost this week?"
"Show CloudWatch alarms"
"Get cost breakdown by service"

# Create Resources (requires confirmation)
"Create a t2.micro EC2 instance"
"Create an S3 bucket named my-data-2024"
"Launch a new RDS database"

# Manage Resources
"Stop instance i-123456"
"Start instance i-789012"
"Delete bucket old-backups"
"Reboot instance i-456789"

# IAM Queries
"List all IAM users"
"Show IAM roles"
```

### API Usage (Python)

```python
import httpx

# 1. Login
response = httpx.post("http://localhost:8002/auth/login",
    json={"email": "admin@company.com", "password": "password"})
token = response.json()["access_token"]

# 2. Send natural language command
headers = {"Authorization": f"Bearer {token}"}
response = httpx.post("http://localhost:8002/chat",
    headers=headers,
    json={"message": "List my EC2 instances"})

result = response.json()
print(result["reply"])  # Formatted response
print(result["action_taken"])  # AWS action executed

# 3. Handle confirmations (for destructive actions)
if result["requires_confirmation"]:
    confirm_response = httpx.post("http://localhost:8002/confirm",
        headers=headers,
        json={
            "confirmation_id": result["confirmation_id"],
            "approved": True
        })
    print(confirm_response.json())
```

### API Usage (cURL)

```bash
# Login
TOKEN=$(curl -X POST http://localhost:8002/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"admin@company.com","password":"password"}' \
  | jq -r '.access_token')

# Chat
curl -X POST http://localhost:8002/chat \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"message":"List my EC2 instances"}'

# Health check
curl http://localhost:8002/health
```

---

## 🔐 Security

### AWS Credentials Configuration

<table>
<tr>
<th>Method</th>
<th>Use Case</th>
<th>Security Level</th>
</tr>
<tr>
<td><b>IAM Role</b> (Recommended)</td>
<td>EC2, ECS, EKS deployments</td>
<td>🟢 Highest (No credentials stored)</td>
</tr>
<tr>
<td><b>Environment Variables</b></td>
<td>Local development, Docker</td>
<td>🟡 Medium (Credentials in .env)</td>
</tr>
<tr>
<td><b>AWS Secrets Manager</b></td>
<td>Production deployments</td>
<td>🟢 High (Credential rotation)</td>
</tr>
</table>

### RBAC Roles & Permissions

| Role | Permissions | Use Case |
|------|------------|----------|
| **Admin** | Full access + user management | System administrators |
| **DevOps** | Infrastructure management (create, delete, modify) | DevOps engineers |
| **Developer** | Read + limited write operations | Application developers |
| **Viewer** | Read-only access | Auditors, managers |

### Security Best Practices

```bash
# 1. Never commit .env file
echo ".env" >> .gitignore

# 2. Use IAM roles in production
# No configuration needed - automatic on EC2/ECS

# 3. Rotate JWT secrets
export JWT_SECRET=$(openssl rand -hex 32)

# 4. Enable AWS CloudTrail
# All API calls are logged for auditing

# 5. Use least-privilege IAM policies
# See infrastructure/iam-policy.json
```

---

## 📊 Monitoring & Observability

### Built-in Endpoints

| Endpoint | Purpose |
|----------|---------|
| `/health` | Health check (liveness probe) |
| `/ready` | Readiness check (dependencies) |
| `/metrics` | Prometheus metrics |
| `/dashboard` | Real-time DevOps dashboard |
| `/api/docs` | Swagger UI (OpenAPI) |
| `/api/redoc` | ReDoc documentation |

### Prometheus Metrics

```bash
# Start with monitoring stack
docker-compose --profile monitoring up -d

# Access Grafana
open http://localhost:3000  # admin/admin

# Access Prometheus
open http://localhost:9090
```

**Available Metrics:**
- `http_requests_total` - Total HTTP requests
- `http_request_duration_seconds` - Response time histogram
- `aws_api_calls_total` - AWS API call counter
- `llm_inference_duration_seconds` - Ollama latency
- `chat_sessions_active` - Active user sessions

---

## 🐳 Deployment Options

### Docker Compose (Development)

```bash
# Basic deployment
docker-compose up -d

# With monitoring
docker-compose --profile monitoring up -d

# Production mode
docker-compose -f docker-compose.prod.yml up -d

# Check status
docker-compose ps
docker-compose logs -f aws-chatbot
```

### Kubernetes (Production)

```yaml
# infrastructure/kubernetes.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: aws-chatbot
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
      serviceAccountName: aws-chatbot  # IAM role attached
      containers:
      - name: aws-chatbot
        image: aws-chatbot:latest
        ports:
        - containerPort: 8000
        env:
        - name: OLLAMA_URL
          value: "http://ollama-service:11434"
        livenessProbe:
          httpGet:
            path: /health
            port: 8000
        readinessProbe:
          httpGet:
            path: /ready
            port: 8000
```

```bash
# Deploy
kubectl apply -f infrastructure/kubernetes.yaml

# Scale
kubectl scale deployment aws-chatbot --replicas=5

# Update
kubectl set image deployment/aws-chatbot aws-chatbot=aws-chatbot:v2
```

### Terraform (AWS ECS)

```bash
cd infrastructure

# Initialize
terraform init

# Plan
terraform plan -out=tfplan

# Apply
terraform apply tfplan

# Outputs
terraform output api_endpoint
```

---

## 🛠️ Development

### Project Structure

```
aws-chatbot-backup/
├── app/
│   ├── main.py                 # Main FastAPI application (29 KB)
│   ├── main_v2.py              # Version 2 (48 KB)
│   ├── main_production.py      # Production version (41 KB)
│   ├── ui.py                   # UI components (19 KB)
│   ├── monitoring.py           # Prometheus metrics (8 KB)
│   ├── test_ui.py              # UI tests (9.5 KB)
│   └── static/
│       ├── index.html          # Main UI
│       └── login.html          # Login page
│
├── config/
│   ├── nginx.conf              # Nginx reverse proxy config
│   └── prometheus.yml          # Prometheus scrape config
│
├── infrastructure/
│   ├── kubernetes.yaml         # K8s deployment
│   └── terraform.tf            # AWS ECS Terraform
│
├── scripts/
│   ├── deploy.sh               # Deployment script
│   ├── deploy-production.sh   # Production deployment
│   ├── check_ports.sh          # Port conflict checker
│   └── healthcheck.sh          # Health check script
│
├── data/
│   └── aws_chatbot.db          # SQLite database (60 KB) ⚠️ NOT in git
│
├── logs/                       # Application logs
│
├── docker-compose.yml          # Development compose
├── docker-compose.prod.yml     # Production compose
├── Dockerfile                  # Container image
├── requirements.txt            # Python dependencies
├── .env.example                # Environment template
├── .env                        # Credentials ⚠️ NOT in git
│
├── mcp-chrome-screenshot-server.js  # MCP server
├── mcp-server-config.json      # MCP config
├── package.json                # Node.js dependencies
│
├── README.md                   # This file
├── CODE_DOCUMENTATION.md       # Code walkthrough
├── DEPLOYMENT.md               # Deployment guide
├── FINAL_SUMMARY.md            # Project summary
└── MCP_CHROME_SETUP.md         # MCP setup guide
```

### Running Tests

```bash
# Unit tests
pytest app/test_ui.py -v

# Integration tests
pytest tests/ -v --cov=app

# Load testing
locust -f tests/load_test.py --host http://localhost:8002
```

### Adding New AWS Services

1. **Add service client** in `AWSService` class (app/main.py)
2. **Add action type** in `ActionType` enum
3. **Implement handler** in chat endpoint
4. **Update Ollama prompt** for intent parsing
5. **Add tests** in test_ui.py

Example:
```python
# 1. Add to ActionType enum
class ActionType(str, Enum):
    LIST_LAMBDA = "list_lambda"

# 2. Add handler
if action == ActionType.LIST_LAMBDA:
    lambda_client = boto3.client('lambda')
    response = lambda_client.list_functions()
    functions = [f['FunctionName'] for f in response['Functions']]
    return f"Found {len(functions)} Lambda functions: {', '.join(functions)}"
```

---

## 📊 Database Schema

**SQLite Database:** `data/aws_chatbot.db` (60 KB)

### Tables:

```sql
-- User sessions
CREATE TABLE sessions (
    session_id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    expires_at TIMESTAMP,
    metadata JSON
);

-- Chat history
CREATE TABLE chat_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id TEXT,
    message TEXT,
    response TEXT,
    action_taken TEXT,
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (session_id) REFERENCES sessions(session_id)
);

-- Pending confirmations
CREATE TABLE confirmations (
    confirmation_id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    action TEXT NOT NULL,
    params JSON,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    expires_at TIMESTAMP
);
```

### Database Backup

```bash
# Export database from running container
docker cp aws_chatbot:/app/data/aws_chatbot.db ./backup/

# Import to new container
docker cp ./backup/aws_chatbot.db aws_chatbot:/app/data/

# SQLite backup (running container)
docker exec aws_chatbot sqlite3 /app/data/aws_chatbot.db ".backup /app/data/backup.db"
```

---

## 🤖 Ollama Configuration

### Supported Models

| Model | Size | RAM Required | Use Case |
|-------|------|--------------|----------|
| Mistral | 4.1GB | 8GB | Default (balanced) |
| Llama2 | 3.8GB | 8GB | Alternative |
| Llama2:70b | 39GB | 64GB | High accuracy |
| CodeLlama | 3.8GB | 8GB | Code generation |

### Changing Models

```bash
# Pull new model
docker exec ollama ollama pull llama2

# Update environment variable
echo "OLLAMA_MODEL=llama2" >> .env

# Restart service
docker-compose restart aws-chatbot

# Verify
curl http://localhost:11434/api/tags
```

---

## 🔍 Troubleshooting

### Common Issues

**1. Port 8002 already in use**
```bash
# Check what's using the port
./scripts/check_ports.sh

# Or manually
lsof -i :8002
kill -9 <PID>
```

**2. Ollama connection failed**
```bash
# Check Ollama is running
docker ps | grep ollama

# Test connection
curl http://localhost:11434/api/tags

# Restart Ollama
docker restart ollama
```

**3. AWS credentials not working**
```bash
# Verify credentials
aws sts get-caller-identity

# Check environment
docker exec aws_chatbot env | grep AWS

# Test boto3
docker exec aws_chatbot python -c "import boto3; print(boto3.client('sts').get_caller_identity())"
```

**4. Database locked error**
```bash
# Stop all connections
docker-compose down

# Backup and recreate
docker cp aws_chatbot:/app/data/aws_chatbot.db ./backup/
docker exec aws_chatbot rm /app/data/aws_chatbot.db

# Restart
docker-compose up -d
```

### Logs & Debugging

```bash
# View all logs
docker-compose logs -f

# Specific service
docker-compose logs -f aws-chatbot

# Last 100 lines
docker-compose logs --tail=100 aws-chatbot

# Save to file
docker-compose logs aws-chatbot > debug.log
```

---

## 🌐 API Endpoints

### Authentication

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/auth/register` | Create new user |
| POST | `/auth/login` | Login (get JWT token) |
| POST | `/auth/logout` | Logout (invalidate token) |
| GET | `/auth/me` | Get current user info |

### Chat

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/chat` | Send natural language command |
| POST | `/confirm` | Confirm destructive action |
| GET | `/history` | Get chat history |
| DELETE | `/history/{session_id}` | Clear history |

### Monitoring

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/health` | Health check |
| GET | `/ready` | Readiness check |
| GET | `/metrics` | Prometheus metrics |
| GET | `/dashboard` | Real-time dashboard |

### Documentation

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/docs` | Swagger UI |
| GET | `/api/redoc` | ReDoc |
| GET | `/api/openapi.json` | OpenAPI spec |

---

## 🎯 Use Cases

### 1. **DevOps Automation**
```bash
"Show me all instances running for more than 30 days"
"Stop all non-production instances tagged dev"
"What's our monthly AWS spend by service?"
```

### 2. **Incident Response**
```bash
"Which EC2 instances have high CPU usage?"
"Show me recent CloudWatch alarms"
"List all security group changes in the last hour"
```

### 3. **Cost Optimization**
```bash
"Show me unused EBS volumes"
"What's our S3 storage cost this month?"
"List all idle RDS instances"
```

### 4. **Compliance & Auditing**
```bash
"Show all IAM users without MFA"
"List S3 buckets without encryption"
"Which instances are missing required tags?"
```

---

## 🔒 Privacy & Security

⚠️ **IMPORTANT: This is a PRIVATE backup repository**

### Excluded from Git

```bash
# Sensitive files NOT in version control:
.env                    # AWS credentials
data/aws_chatbot.db     # Database with chat history
logs/*.log              # Application logs
*.pem                   # SSH keys
*.key                   # Private keys
```

### Before Making Public

If you plan to make this repository public:
1. ❌ **DO NOT** commit `.env` file
2. ❌ **DO NOT** commit `data/` directory
3. ❌ **DO NOT** commit AWS credentials
4. ✅ **DO** use `.env.example` as template
5. ✅ **DO** document required IAM permissions
6. ✅ **DO** add security scanning (GitHub Dependabot)

---

## 🤝 Contributing

This is a personal backup repository and not open for contributions. However, you can:

1. **Fork for personal use** (keep credentials private)
2. **Learn from the code** (see CODE_DOCUMENTATION.md)
3. **Report security issues** (via GitHub issues)

---

## 📄 License

**Proprietary - All Rights Reserved**

This is a private backup repository. Code structure and architecture may be referenced for educational purposes.

---

## 🙏 Acknowledgments

### Technologies
- **FastAPI** - Modern Python web framework
- **Ollama** - Local LLM inference
- **Boto3** - AWS SDK for Python
- **Docker** - Containerization
- **Prometheus** - Monitoring & metrics

### Inspiration
- Natural language interfaces for DevOps
- ChatOps automation patterns
- Serverless AWS management tools

---

## 📞 Support

**This is a personal project backup.**

For technical questions:
- [CODE_DOCUMENTATION.md](CODE_DOCUMENTATION.md) - Code walkthrough
- [DEPLOYMENT.md](DEPLOYMENT.md) - Deployment guide
- [FINAL_SUMMARY.md](FINAL_SUMMARY.md) - Project summary

---

## 📅 Project Timeline

```
September 2025 - Initial Development
├── FastAPI backend setup
├── Ollama LLM integration
├── AWS boto3 service clients
├── JWT authentication
├── RBAC implementation
└── Docker containerization

November 2025 - Production Features
├── Prometheus monitoring
├── MCP Chrome screenshot server
├── Kubernetes deployment
└── Terraform IaC

April 2026 - Server Backup
├── Database export
├── Documentation creation
└── GitHub repository backup (private)
```

---

<div align="center">

**🚀 Built with FastAPI, Ollama, and AWS SDK**

*Manage cloud infrastructure naturally*

---

**[↑ Back to Top](#-aws-chatbot---natural-language-aws-infrastructure-management)**

</div>
