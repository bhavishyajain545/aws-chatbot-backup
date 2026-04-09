# 🚀 AWS ChatBot - Natural Language AWS Infrastructure Management

Control your AWS infrastructure using natural language commands powered by Ollama LLM.

## ✨ Features

- **Natural Language Interface**: Control AWS services using plain English
- **Multi-Service Support**: EC2, S3, RDS, EKS, CloudWatch, Cost Explorer
- **RBAC Security**: Role-based access with Admin/DevOps/Developer/Viewer roles
- **Destructive Action Protection**: Confirmation required for create/delete operations
- **Real-time Monitoring**: DevOps metrics and health checks
- **OpenAPI Spec-Driven**: Self-documenting API with automatic client generation
- **Production Ready**: Docker, Kubernetes, Terraform deployment options

## 🏗️ Architecture

```
User → Natural Language → Ollama LLM → Intent Parser → AWS Service → Response
```

## 🔧 Quick Start

### Prerequisites
- Docker & Docker Compose
- AWS Account with credentials
- 8GB RAM minimum (for Ollama)

### 1. Clone and Setup

```bash
git clone https://github.com/yourusername/aws-chatbot.git
cd aws-chatbot
cp .env.example .env
```

### 2. Configure AWS Credentials

Edit `.env` file:

```bash
# Option 1: IAM Role (Recommended for EC2/ECS)
# Automatic - no configuration needed

# Option 2: Access Keys
AWS_ACCESS_KEY_ID=your-key
AWS_SECRET_ACCESS_KEY=your-secret
AWS_DEFAULT_REGION=us-east-1
```

### 3. Deploy

```bash
chmod +x scripts/deploy.sh scripts/check_ports.sh
./scripts/deploy.sh
```

### 4. Access

- **API**: http://localhost:8002
- **API Docs**: http://localhost:8002/api/docs
- **Health Check**: http://localhost:8002/health
- **Dashboard**: http://localhost:8002/dashboard
- **Terminal UI**: http://localhost:8002/terminal
- **Grafana**: http://localhost:3001 (optional)
- **Prometheus**: http://localhost:9091 (optional)

## 📝 Usage Examples

### Natural Language Commands

```bash
# List Resources
"Show me all EC2 instances"
"List my S3 buckets"
"What are my RDS databases?"

# Metrics & Monitoring
"Show CPU usage for instance i-123456"
"What's my AWS cost this week?"
"Show CloudWatch alarms"

# Create Resources (requires confirmation)
"Create a t2.micro EC2 instance"
"Create an S3 bucket named my-data"

# Manage Resources
"Stop instance i-123456"
"Delete bucket old-backups"
```

### API Usage

```python
import httpx

# Login
response = httpx.post("http://localhost:8000/auth/login",
    json={"email": "user@company.com", "password": "password"})
token = response.json()["access_token"]

# Chat
headers = {"Authorization": f"Bearer {token}"}
response = httpx.post("http://localhost:8000/chat",
    headers=headers,
    json={"message": "List my EC2 instances"})

print(response.json()["reply"])
```

## 🔐 Security

### AWS Credentials Storage Options

1. **IAM Role (Recommended)**
   - Automatic for EC2/ECS/EKS deployments
   - No credentials in code

2. **Environment Variables**
   - Store in `.env` file
   - Never commit to git

3. **AWS Secrets Manager**
   - For production deployments
   - Rotate credentials automatically

### RBAC Roles

- **Admin**: Full access + user management
- **DevOps**: Infrastructure management
- **Developer**: Read + limited write
- **Viewer**: Read-only access

## 🚀 Production Deployment

### Kubernetes

```bash
kubectl apply -f infrastructure/kubernetes.yaml
```

### Terraform (AWS ECS)

```bash
cd infrastructure
terraform init
terraform plan
terraform apply
```

### Docker Swarm

```bash
docker stack deploy -c docker-compose.yml aws-chatbot
```

## 📊 Monitoring

### Prometheus Metrics

```bash
docker-compose --profile monitoring up -d
```

Access Grafana: http://localhost:3000 (admin/admin)

### Custom Dashboards

The app exposes metrics at `/metrics`:
- Request count
- Response times
- AWS API calls
- Error rates

## 🛠️ Development

### Run Locally

```bash
pip install -r requirements.txt
uvicorn app.main:app --reload
```

### Run Tests

```bash
pytest tests/
```

### Add New AWS Service

1. Add service client in `AWSService` class
2. Add action type in `ActionType` enum
3. Implement handler in chat endpoint
4. Update Ollama prompt for intent parsing

## 📝 API Documentation

Full OpenAPI specification available at:
- **Swagger UI**: http://localhost:8000/api/docs
- **ReDoc**: http://localhost:8000/api/redoc
- **OpenAPI JSON**: http://localhost:8000/api/openapi.json

## 🤖 Ollama Models

Default: `mistral`

To use different models:

```bash
docker exec ollama ollama pull llama2
# Update OLLAMA_MODEL env variable
```

## 🔍 Troubleshooting

### Check Logs
```bash
docker-compose logs -f aws-chatbot
```

### Port Conflicts
```bash
./scripts/check_ports.sh
```

### Ollama Connection Issues
```bash
docker exec ollama ollama list
```

### AWS Permissions
Ensure IAM role/user has required permissions:
- EC2: describe, run, terminate, stop, start
- S3: list, create, delete
- RDS: describe
- CloudWatch: get metrics
- Cost Explorer: get cost

## 🤝 Contributing

1. Fork the repository
2. Create feature branch
3. Commit changes
4. Push to branch
5. Open pull request

## 📄 License

MIT License - see LICENSE file

## 🙏 Credits

Built with:
- FastAPI
- Ollama
- Boto3
- Docker
- Love for DevOps ❤️

---

**Note**: Store AWS credentials securely. Never commit them to version control.