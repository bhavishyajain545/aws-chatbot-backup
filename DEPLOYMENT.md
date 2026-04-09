# 🚀 AWS ChatBot Deployment Guide

## 📍 AWS Credentials Storage Options

### Option 1: Environment Variables (.env file)
```bash
# Create .env file
cp .env.example .env

# Edit with your credentials
AWS_ACCESS_KEY_ID=AKIAIOSFODNN7EXAMPLE
AWS_SECRET_ACCESS_KEY=wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY
AWS_DEFAULT_REGION=us-east-1
```

### Option 2: IAM Role (EC2/ECS/EKS)
```bash
# No credentials needed - automatic
# Just ensure your EC2/ECS task has the proper IAM role attached
```

### Option 3: AWS CLI Configuration
```bash
# Configure AWS CLI
aws configure

# The app will use ~/.aws/credentials
```

### Option 4: AWS Secrets Manager
```bash
# Store in Secrets Manager
aws secretsmanager create-secret \
  --name aws-chatbot-credentials \
  --secret-string '{"access_key":"YOUR_KEY","secret_key":"YOUR_SECRET"}'
```

### Option 5: HashiCorp Vault (Production)
```bash
# Store in Vault
vault kv put secret/aws-chatbot \
  access_key="YOUR_KEY" \
  secret_key="YOUR_SECRET"
```

## 🔒 Security Best Practices

1. **Never commit credentials to Git**
   ```bash
   # .gitignore already includes:
   .env
   *.pem
   aws-credentials
   ```

2. **Use IAM Roles when possible**
   - EC2: Attach IAM role to instance
   - ECS: Use task role
   - Lambda: Use execution role

3. **Minimum Required IAM Permissions**
   ```json
   {
     "Version": "2012-10-17",
     "Statement": [
       {
         "Effect": "Allow",
         "Action": [
           "ec2:Describe*",
           "ec2:RunInstances",
           "ec2:TerminateInstances",
           "ec2:StopInstances",
           "ec2:StartInstances",
           "s3:ListBucket",
           "s3:GetObject",
           "s3:CreateBucket",
           "s3:DeleteBucket",
           "rds:Describe*",
           "cloudwatch:GetMetric*",
           "ce:GetCost*",
           "iam:ListUsers",
           "iam:ListRoles"
         ],
         "Resource": "*"
       }
     ]
   }
   ```

## 🚢 Deployment Methods

### Local Development
```bash
# Quick start
./scripts/deploy.sh

# Or manual steps:
docker-compose up -d
```

### Production - Kubernetes
```bash
# Create namespace and secrets
kubectl create namespace aws-chatbot
kubectl create secret generic aws-credentials \
  --from-literal=access-key=YOUR_KEY \
  --from-literal=secret-key=YOUR_SECRET \
  -n aws-chatbot

# Deploy
kubectl apply -f infrastructure/kubernetes.yaml
```

### Production - AWS ECS with Terraform
```bash
cd infrastructure

# Initialize
terraform init

# Deploy
terraform apply -var="aws_region=us-east-1"
```

### Production - Docker Swarm
```bash
# Initialize swarm
docker swarm init

# Create secrets
echo "YOUR_ACCESS_KEY" | docker secret create aws_access_key -
echo "YOUR_SECRET_KEY" | docker secret create aws_secret_key -

# Deploy stack
docker stack deploy -c docker-compose.yml aws-chatbot
```

## 📊 Port Configuration

Since standard ports are in use, we've configured alternative ports:

| Service | Standard Port | Our Port | Access URL |
|---------|--------------|----------|------------|
| API | 8000 | 8002 | http://localhost:8002 |
| Ollama | 11434 | 11434 | http://localhost:11434 |
| Grafana | 3000 | 3001 | http://localhost:3001 |
| Prometheus | 9090 | 9091 | http://localhost:9091 |
| Nginx HTTP | 80 | 8003 | http://localhost:8003 |
| Nginx HTTPS | 443 | 8443 | https://localhost:8443 |

## 🎯 Features Overview

### Intelligent Monitoring
- **CPU Anomaly Detection**: Tracks when and why CPU spikes occurred
- **Predictive Analytics**: Warns about potential issues 15-30 mins in advance
- **Cost Optimization**: Identifies idle resources and optimization opportunities
- **Real-time Dashboard**: Beautiful web UI with live metrics

### Natural Language Queries
```
"Why did CPU spike yesterday at 3 PM?"
"Show me cost breakdown for last week"
"Which instances are idle?"
"Predict scaling needs for next hour"
```

### DevOps Intelligence
- Automatic anomaly detection using statistical analysis
- Pattern recognition for recurring issues
- Intelligent insights and recommendations
- Infrastructure visualization

## 🔧 Troubleshooting

### Check Service Status
```bash
# All services
docker-compose ps

# Logs
docker-compose logs -f aws-chatbot

# Health check
curl http://localhost:8002/health
```

### Common Issues

1. **Port already in use**
   ```bash
   # Check what's using the port
   lsof -ti:8002

   # Kill process if needed
   kill -9 $(lsof -ti:8002)
   ```

2. **AWS credentials not working**
   ```bash
   # Test credentials
   aws sts get-caller-identity

   # Check environment
   docker-compose exec aws-chatbot env | grep AWS
   ```

3. **Ollama not responding**
   ```bash
   # Restart Ollama
   docker-compose restart ollama

   # Pull model manually
   docker exec ollama ollama pull mistral
   ```

## 📈 Monitoring Endpoints

- **Terminal UI**: `curl http://localhost:8002/terminal`
- **Web Dashboard**: http://localhost:8002/dashboard
- **Intelligent Insights**: http://localhost:8002/intelligent-insights
- **Metrics**: http://localhost:8002/metrics
- **Health**: http://localhost:8002/health

## 🎨 Dashboard Features

The intelligent dashboard provides:
- Real-time CPU/Memory/Disk metrics
- Anomaly detection with timestamps
- Predictive warnings
- Cost optimization suggestions
- Infrastructure topology visualization
- Natural language query interface

## 🤝 Support

For issues or questions:
1. Check logs: `docker-compose logs`
2. Review this guide
3. Check AWS IAM permissions
4. Ensure Ollama is running and has models

---

**Remember**: Always use secure credential management. Never expose keys in logs or commits!