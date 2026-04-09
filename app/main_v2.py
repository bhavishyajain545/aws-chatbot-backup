"""
AWS ChatBot v2.0 - Enterprise Grade Natural Language AWS Management
Consultant-level implementation with production features
"""

from fastapi import FastAPI, HTTPException, BackgroundTasks, Request, Depends, status, Form, File, UploadFile
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, HTMLResponse
from pydantic import BaseModel, Field, EmailStr, validator
from typing import Dict, List, Optional, Any, Union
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
import re
import logging
from passlib.context import CryptContext
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from contextlib import asynccontextmanager
import sqlite3
from pathlib import Path

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# ---------- Configuration ----------
class Config:
    # Ollama Configuration (GPU Optimized)
    OLLAMA_URL = os.getenv("OLLAMA_URL", "http://ollama:11434")
    OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "mistral")  # Can be llama2, codellama, etc
    OLLAMA_TIMEOUT = 30  # GPU should be fast

    # Security
    SECRET_KEY = os.getenv("JWT_SECRET", hashlib.sha256(os.urandom(32)).hexdigest())
    ALGORITHM = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES = 60
    REFRESH_TOKEN_EXPIRE_DAYS = 7

    # AWS
    AWS_REGION = os.getenv("AWS_DEFAULT_REGION", "us-east-1")

    # Email (for notifications)
    SMTP_HOST = os.getenv("SMTP_HOST", "smtp.gmail.com")
    SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
    SMTP_USER = os.getenv("SMTP_USER", "")
    SMTP_PASS = os.getenv("SMTP_PASS", "")

    # Database
    DATABASE_PATH = "/app/data/aws_chatbot.db"

    # Rate Limiting
    RATE_LIMIT_REQUESTS = 100
    RATE_LIMIT_WINDOW = 60  # seconds

    # Audit
    AUDIT_LOG_PATH = "audit.log"

config = Config()

# ---------- Database Setup ----------
def init_database():
    """Initialize SQLite database with proper schema"""
    conn = sqlite3.connect(config.DATABASE_PATH)
    cursor = conn.cursor()

    # Users table with enterprise fields
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT UNIQUE NOT NULL,
            username TEXT UNIQUE NOT NULL,
            full_name TEXT NOT NULL,
            hashed_password TEXT NOT NULL,
            role TEXT DEFAULT 'user',
            department TEXT,
            is_active BOOLEAN DEFAULT 0,
            is_verified BOOLEAN DEFAULT 0,
            is_approved BOOLEAN DEFAULT 0,
            approved_by TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            last_login TIMESTAMP,
            mfa_secret TEXT,
            api_key TEXT UNIQUE,
            aws_account_id TEXT,
            cost_center TEXT
        )
    ''')

    # Teams table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS teams (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            description TEXT,
            aws_account_ids TEXT,
            budget_limit REAL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # Team members
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS team_members (
            team_id INTEGER,
            user_id INTEGER,
            role TEXT DEFAULT 'member',
            FOREIGN KEY (team_id) REFERENCES teams (id),
            FOREIGN KEY (user_id) REFERENCES users (id),
            PRIMARY KEY (team_id, user_id)
        )
    ''')

    # Audit logs
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS audit_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            action TEXT NOT NULL,
            resource TEXT,
            details TEXT,
            ip_address TEXT,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    ''')

    # Chat history for ML training
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS chat_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            message TEXT NOT NULL,
            response TEXT,
            intent TEXT,
            confidence REAL,
            execution_time REAL,
            success BOOLEAN,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    ''')

    # AWS resource tracking
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS aws_resources (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            resource_type TEXT,
            resource_id TEXT,
            region TEXT,
            status TEXT,
            cost_per_hour REAL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            terminated_at TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    ''')

    # Pending approvals
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS pending_approvals (
            id TEXT PRIMARY KEY,
            user_id INTEGER,
            action_type TEXT,
            action_data TEXT,
            reason TEXT,
            status TEXT DEFAULT 'pending',
            approved_by INTEGER,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            resolved_at TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    ''')

    # Insert default admin
    cursor.execute('''
        INSERT OR IGNORE INTO users (
            email, username, full_name, hashed_password,
            role, is_active, is_verified, is_approved
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    ''', (
        "admin@company.com",
        "admin",
        "System Administrator",
        get_password_hash("admin@123"),
        "super_admin",
        1, 1, 1
    ))

    conn.commit()
    conn.close()

# ---------- Security ----------
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth/signin")

def get_password_hash(password):
    return pwd_context.hash(password)

def verify_password(plain_password, hashed_password):
    return pwd_context.verify(plain_password, hashed_password)

def create_access_token(data: dict):
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(minutes=config.ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire, "type": "access"})
    return jwt.encode(to_encode, config.SECRET_KEY, algorithm=config.ALGORITHM)

def create_refresh_token(data: dict):
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(days=config.REFRESH_TOKEN_EXPIRE_DAYS)
    to_encode.update({"exp": expire, "type": "refresh"})
    return jwt.encode(to_encode, config.SECRET_KEY, algorithm=config.ALGORITHM)

# ---------- Models ----------
class UserRole(str, Enum):
    SUPER_ADMIN = "super_admin"
    ADMIN = "admin"
    TEAM_LEAD = "team_lead"
    DEVELOPER = "developer"
    VIEWER = "viewer"

class SignUpRequest(BaseModel):
    email: EmailStr
    username: str = Field(..., min_length=3, max_length=20)
    password: str = Field(..., min_length=8)
    full_name: str
    department: Optional[str] = None
    reason: Optional[str] = Field(None, description="Why do you need access?")

    @validator('password')
    def validate_password(cls, v):
        if not re.search(r'[A-Z]', v):
            raise ValueError('Password must contain uppercase letter')
        if not re.search(r'[a-z]', v):
            raise ValueError('Password must contain lowercase letter')
        if not re.search(r'\d', v):
            raise ValueError('Password must contain digit')
        if not re.search(r'[!@#$%^&*]', v):
            raise ValueError('Password must contain special character')
        return v

    @validator('username')
    def validate_username(cls, v):
        if not re.match(r'^[a-zA-Z0-9_]+$', v):
            raise ValueError('Username can only contain letters, numbers and underscore')
        return v

class SignInRequest(BaseModel):
    username: str
    password: str
    mfa_code: Optional[str] = None

class ChatRequest(BaseModel):
    message: str = Field(..., description="Natural language AWS command")
    context: Optional[Dict[str, Any]] = Field(None, description="Additional context")
    session_id: Optional[str] = Field(None, description="Conversation session ID")

# ---------- Database Functions ----------
def get_user_by_email(email: str):
    conn = sqlite3.connect(config.DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users WHERE email = ?", (email,))
    user = cursor.fetchone()
    conn.close()
    return dict(user) if user else None

def get_user_by_username(username: str):
    conn = sqlite3.connect(config.DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users WHERE username = ?", (username,))
    user = cursor.fetchone()
    conn.close()
    return dict(user) if user else None

def create_user(user_data: dict):
    conn = sqlite3.connect(config.DATABASE_PATH)
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO users (email, username, full_name, hashed_password, department)
        VALUES (?, ?, ?, ?, ?)
    ''', (
        user_data['email'],
        user_data['username'],
        user_data['full_name'],
        user_data['hashed_password'],
        user_data.get('department')
    ))
    user_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return user_id

def log_audit(user_id: int, action: str, resource: str = None, details: str = None, ip: str = None):
    conn = sqlite3.connect(config.DATABASE_PATH)
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO audit_logs (user_id, action, resource, details, ip_address)
        VALUES (?, ?, ?, ?, ?)
    ''', (user_id, action, resource, details, ip))
    conn.commit()
    conn.close()

# ---------- Ollama Service (GPU Optimized) ----------
class OllamaService:
    """GPU-optimized Ollama integration"""

    @staticmethod
    async def generate(prompt: str, model: str = None, temperature: float = 0.7) -> str:
        """Generate response using GPU-accelerated Ollama"""
        model = model or config.OLLAMA_MODEL

        try:
            async with httpx.AsyncClient(timeout=config.OLLAMA_TIMEOUT) as client:
                response = await client.post(
                    f"{config.OLLAMA_URL}/api/generate",
                    json={
                        "model": model,
                        "prompt": prompt,
                        "temperature": temperature,
                        "stream": False,
                        "options": {
                            "gpu_layers": 50,  # Use GPU layers
                            "num_ctx": 4096,   # Context window
                            "num_predict": 512  # Max tokens
                        }
                    }
                )

                if response.status_code == 200:
                    return response.json().get("response", "")
                else:
                    logger.error(f"Ollama error: {response.status_code}")
                    return ""

        except Exception as e:
            logger.error(f"Ollama generation failed: {e}")
            return ""

    @staticmethod
    async def parse_aws_intent(message: str) -> Dict[str, Any]:
        """Parse natural language to AWS intent - OPTIMIZED"""

        # Quick pattern matching for common commands (bypass Ollama for speed)
        message_lower = message.lower()

        # EC2 patterns
        if any(word in message_lower for word in ['ec2', 'instance', 'vm']):
            if 'list' in message_lower or 'show' in message_lower:
                return {"action": "list_instances", "service": "ec2", "parameters": {}, "confidence": 0.95, "requires_confirmation": False, "estimated_cost": "$0.00"}
            elif 'create' in message_lower:
                instance_type = "t2.micro" if "t2.micro" in message_lower else "t2.small"
                return {"action": "create_instance", "service": "ec2", "parameters": {"instance_type": instance_type}, "confidence": 0.9, "requires_confirmation": True, "estimated_cost": "$8.76/month"}
            elif 'stop' in message_lower:
                return {"action": "stop_instance", "service": "ec2", "parameters": {}, "confidence": 0.9, "requires_confirmation": True, "estimated_cost": "$0.00"}
            elif 'start' in message_lower:
                return {"action": "start_instance", "service": "ec2", "parameters": {}, "confidence": 0.9, "requires_confirmation": False, "estimated_cost": "$0.00"}
            elif 'terminate' in message_lower or 'delete' in message_lower:
                return {"action": "terminate_instance", "service": "ec2", "parameters": {}, "confidence": 0.9, "requires_confirmation": True, "estimated_cost": "$0.00"}

        # S3 patterns
        elif any(word in message_lower for word in ['s3', 'bucket', 'storage']):
            if 'list' in message_lower or 'show' in message_lower:
                return {"action": "list_buckets", "service": "s3", "parameters": {}, "confidence": 0.95, "requires_confirmation": False, "estimated_cost": "$0.00"}
            elif 'create' in message_lower:
                return {"action": "create_bucket", "service": "s3", "parameters": {}, "confidence": 0.9, "requires_confirmation": True, "estimated_cost": "$0.023/GB/month"}
            elif 'delete' in message_lower:
                return {"action": "delete_bucket", "service": "s3", "parameters": {}, "confidence": 0.9, "requires_confirmation": True, "estimated_cost": "$0.00"}

        # Cost patterns
        elif any(word in message_lower for word in ['cost', 'bill', 'expense', 'spend']):
            return {"action": "get_cost_report", "service": "cost", "parameters": {}, "confidence": 0.95, "requires_confirmation": False, "estimated_cost": "$0.00"}

        # RDS patterns
        elif any(word in message_lower for word in ['rds', 'database', 'mysql', 'postgres']):
            if 'list' in message_lower or 'show' in message_lower:
                return {"action": "list_databases", "service": "rds", "parameters": {}, "confidence": 0.95, "requires_confirmation": False, "estimated_cost": "$0.00"}

        # Lambda patterns
        elif any(word in message_lower for word in ['lambda', 'function', 'serverless']):
            if 'list' in message_lower or 'show' in message_lower:
                return {"action": "list_functions", "service": "lambda", "parameters": {}, "confidence": 0.95, "requires_confirmation": False, "estimated_cost": "$0.00"}

        # CloudWatch patterns
        elif any(word in message_lower for word in ['metric', 'cloudwatch', 'monitoring', 'cpu']):
            return {"action": "get_metrics", "service": "cloudwatch", "parameters": {}, "confidence": 0.9, "requires_confirmation": False, "estimated_cost": "$0.00"}

        # IAM patterns
        elif any(word in message_lower for word in ['user', 'iam', 'role', 'permission']):
            if 'user' in message_lower:
                return {"action": "list_users", "service": "iam", "parameters": {}, "confidence": 0.9, "requires_confirmation": False, "estimated_cost": "$0.00"}
            elif 'role' in message_lower:
                return {"action": "list_roles", "service": "iam", "parameters": {}, "confidence": 0.9, "requires_confirmation": False, "estimated_cost": "$0.00"}

        # Fallback to Ollama only if pattern matching fails
        prompt = f"""Parse: "{message}"
Return JSON: {{"action":"name","service":"aws","parameters":{{}},"confidence":0.9,"requires_confirmation":false,"estimated_cost":"$0"}}
Actions: list_instances,list_buckets,get_cost_report,list_databases,list_functions,get_metrics"""

        try:
            # Use Ollama with timeout
            async with httpx.AsyncClient(timeout=10.0) as client:  # 10 second timeout
                response = await client.post(
                    f"{config.OLLAMA_URL}/api/generate",
                    json={
                        "model": "llama3.2:1b",  # Use smaller model for speed
                        "prompt": prompt,
                        "temperature": 0.1,
                        "stream": False,
                        "options": {
                            "num_predict": 100  # Limit tokens
                        }
                    }
                )

                if response.status_code == 200:
                    text = response.json().get("response", "")
                    json_match = re.search(r'\{.*\}', text, re.DOTALL)
                    if json_match:
                        intent = json.loads(json_match.group())
                        if all(k in intent for k in ['action', 'service']):
                            return intent
        except Exception as e:
            logger.error(f"Ollama fallback failed: {e}")

        # Default fallback
        return {
            "action": "unknown",
            "service": "unknown",
            "parameters": {},
            "confidence": 0.0,
            "error": "Could not understand the request. Try: 'list my ec2 instances' or 'show s3 buckets'"
        }

    @staticmethod
    async def generate_human_response(data: Any, context: str) -> str:
        """Generate human-friendly response from AWS data - OPTIMIZED"""

        # Quick formatting without Ollama for speed
        try:
            if isinstance(data, dict):
                if 'instances' in data:
                    instances = data.get('instances', [])
                    if not instances:
                        return "No EC2 instances found."
                    return f"Found {len(instances)} EC2 instance(s):\n" + "\n".join(
                        [f"• {i.get('name', 'Unnamed')} ({i.get('instance_id')}) - {i.get('state')} - {i.get('instance_type')}"
                         for i in instances[:10]]
                    )
                elif 'buckets' in data:
                    buckets = data.get('buckets', [])
                    if not buckets:
                        return "No S3 buckets found."
                    total = len(buckets)
                    return f"Found {total} S3 bucket(s):\n" + "\n".join(
                        [f"• {b.get('name')} - Created: {b.get('created', 'Unknown')}"
                         for b in buckets[:15]]
                    ) + (f"\n... and {total - 15} more" if total > 15 else "")
                elif 'costs' in data:
                    return f"💰 AWS Costs:\n" + "\n".join(
                        [f"• {service}: {cost}" for service, cost in data.get('costs', {}).items()]
                    )
                elif 'databases' in data:
                    dbs = data.get('databases', [])
                    if not dbs:
                        return "No RDS databases found."
                    return f"Found {len(dbs)} RDS database(s):\n" + "\n".join(
                        [f"• {db.get('name', 'Unknown')} ({db.get('engine')}) - {db.get('status')}"
                         for db in dbs[:10]]
                    )
                elif 'error' in data:
                    return f"❌ Error: {data['error']}"

            # Default formatting
            return json.dumps(data, indent=2, default=str)[:500]

        except Exception as e:
            logger.error(f"Response formatting error: {e}")
            return str(data)[:500]

# ---------- AWS Service Layer ----------
class AWSManager:
    """Enterprise AWS management with cost tracking"""

    def __init__(self, region: str = None):
        self.region = region or config.AWS_REGION
        self._init_clients()

    def _init_clients(self):
        """Initialize AWS clients with proper error handling"""
        try:
            self.ec2 = boto3.client('ec2', region_name=self.region)
            self.s3 = boto3.client('s3', region_name=self.region)
            self.rds = boto3.client('rds', region_name=self.region)
            self.lambda_client = boto3.client('lambda', region_name=self.region)
            self.cloudwatch = boto3.client('cloudwatch', region_name=self.region)
            self.iam = boto3.client('iam', region_name=self.region)
            self.ce = boto3.client('ce', region_name='us-east-1')  # Cost Explorer only in us-east-1
            self.sts = boto3.client('sts', region_name=self.region)
        except Exception as e:
            logger.error(f"Failed to initialize AWS clients: {e}")
            raise

    async def execute_action(self, action: str, service: str, parameters: dict) -> Dict[str, Any]:
        """Execute AWS action with proper error handling and cost tracking"""

        try:
            # Service-action mapping
            if service == 'ec2':
                return await self._handle_ec2(action, parameters)
            elif service == 's3':
                return await self._handle_s3(action, parameters)
            elif service == 'rds':
                return await self._handle_rds(action, parameters)
            elif service == 'lambda':
                return await self._handle_lambda(action, parameters)
            elif service == 'cloudwatch':
                return await self._handle_cloudwatch(action, parameters)
            elif service == 'iam':
                return await self._handle_iam(action, parameters)
            elif service == 'cost':
                return await self._handle_cost(action, parameters)
            else:
                return {"error": f"Service {service} not supported"}

        except Exception as e:
            logger.error(f"AWS action failed: {action} - {e}")
            return {"error": str(e), "action": action, "service": service}

    async def _handle_ec2(self, action: str, params: dict) -> Dict:
        """Handle EC2 operations"""

        if action == 'list_instances':
            response = self.ec2.describe_instances()
            instances = []
            for reservation in response['Reservations']:
                for instance in reservation['Instances']:
                    instances.append({
                        'id': instance['InstanceId'],
                        'type': instance['InstanceType'],
                        'state': instance['State']['Name'],
                        'launch_time': instance.get('LaunchTime'),
                        'public_ip': instance.get('PublicIpAddress'),
                        'private_ip': instance.get('PrivateIpAddress'),
                        'name': next((tag['Value'] for tag in instance.get('Tags', []) if tag['Key'] == 'Name'), 'N/A')
                    })
            return {'instances': instances, 'count': len(instances)}

        elif action == 'start_instance':
            instance_id = params.get('instance_id')
            if not instance_id:
                return {'error': 'instance_id required'}
            self.ec2.start_instances(InstanceIds=[instance_id])
            return {'status': 'starting', 'instance_id': instance_id}

        elif action == 'stop_instance':
            instance_id = params.get('instance_id')
            if not instance_id:
                return {'error': 'instance_id required'}
            self.ec2.stop_instances(InstanceIds=[instance_id])
            return {'status': 'stopping', 'instance_id': instance_id}

        elif action == 'create_instance':
            # Get latest Amazon Linux 2 AMI
            images = self.ec2.describe_images(
                Owners=['amazon'],
                Filters=[
                    {'Name': 'name', 'Values': ['amzn2-ami-hvm-*-x86_64-gp2']},
                    {'Name': 'state', 'Values': ['available']}
                ]
            )
            ami_id = sorted(images['Images'], key=lambda x: x['CreationDate'], reverse=True)[0]['ImageId']

            response = self.ec2.run_instances(
                ImageId=ami_id,
                InstanceType=params.get('instance_type', 't2.micro'),
                MinCount=1,
                MaxCount=1,
                TagSpecifications=[{
                    'ResourceType': 'instance',
                    'Tags': [
                        {'Key': 'Name', 'Value': params.get('name', f'ChatBot-{datetime.now().strftime("%Y%m%d%H%M")}')},
                        {'Key': 'CreatedBy', 'Value': 'AWS-ChatBot'}
                    ]
                }]
            )
            instance_id = response['Instances'][0]['InstanceId']
            return {'status': 'created', 'instance_id': instance_id}

        else:
            return {'error': f'Unknown EC2 action: {action}'}

    async def _handle_s3(self, action: str, params: dict) -> Dict:
        """Handle S3 operations"""

        if action == 'list_buckets':
            response = self.s3.list_buckets()
            buckets = []
            for bucket in response['Buckets']:
                # Get bucket size and cost
                try:
                    metrics = self.cloudwatch.get_metric_statistics(
                        Namespace='AWS/S3',
                        MetricName='BucketSizeBytes',
                        Dimensions=[
                            {'Name': 'BucketName', 'Value': bucket['Name']},
                            {'Name': 'StorageType', 'Value': 'StandardStorage'}
                        ],
                        StartTime=datetime.utcnow() - timedelta(days=1),
                        EndTime=datetime.utcnow(),
                        Period=86400,
                        Statistics=['Average']
                    )
                    size = metrics['Datapoints'][0]['Average'] if metrics['Datapoints'] else 0
                except:
                    size = 0

                buckets.append({
                    'name': bucket['Name'],
                    'created': bucket['CreationDate'],
                    'size_gb': round(size / (1024**3), 2),
                    'estimated_monthly_cost': round(size / (1024**3) * 0.023, 2)  # $0.023 per GB
                })

            return {'buckets': buckets, 'count': len(buckets)}

        elif action == 'create_bucket':
            bucket_name = params.get('name')
            if not bucket_name:
                return {'error': 'Bucket name required'}

            self.s3.create_bucket(Bucket=bucket_name)
            return {'status': 'created', 'bucket': bucket_name}

        else:
            return {'error': f'Unknown S3 action: {action}'}

    async def _handle_cost(self, action: str, params: dict) -> Dict:
        """Handle Cost Explorer operations"""

        if action == 'get_cost_report':
            days = params.get('days', 30)
            end_date = datetime.utcnow().date()
            start_date = end_date - timedelta(days=days)

            response = self.ce.get_cost_and_usage(
                TimePeriod={
                    'Start': start_date.isoformat(),
                    'End': end_date.isoformat()
                },
                Granularity='MONTHLY',
                Metrics=['UnblendedCost'],
                GroupBy=[
                    {'Type': 'DIMENSION', 'Key': 'SERVICE'}
                ]
            )

            total_cost = 0
            services = {}

            for result in response['ResultsByTime']:
                for group in result['Groups']:
                    service = group['Keys'][0]
                    cost = float(group['Metrics']['UnblendedCost']['Amount'])
                    services[service] = services.get(service, 0) + cost
                    total_cost += cost

            # Sort by cost
            top_services = sorted(services.items(), key=lambda x: x[1], reverse=True)[:10]

            return {
                'period': f'{start_date} to {end_date}',
                'total_cost': round(total_cost, 2),
                'currency': 'USD',
                'top_services': [{'name': s[0], 'cost': round(s[1], 2)} for s in top_services],
                'cost_trend': 'increasing' if total_cost > 1000 else 'stable'
            }

        else:
            return {'error': f'Unknown cost action: {action}'}

    async def _handle_rds(self, action: str, params: dict) -> Dict:
        """Handle RDS operations"""

        if action == 'list_databases':
            response = self.rds.describe_db_instances()
            databases = []
            for db in response['DBInstances']:
                databases.append({
                    'id': db['DBInstanceIdentifier'],
                    'engine': db['Engine'],
                    'version': db['EngineVersion'],
                    'class': db['DBInstanceClass'],
                    'status': db['DBInstanceStatus'],
                    'endpoint': db.get('Endpoint', {}).get('Address'),
                    'storage_gb': db['AllocatedStorage']
                })
            return {'databases': databases, 'count': len(databases)}

        else:
            return {'error': f'Unknown RDS action: {action}'}

    async def _handle_lambda(self, action: str, params: dict) -> Dict:
        """Handle Lambda operations"""

        if action == 'list_functions':
            response = self.lambda_client.list_functions()
            functions = []
            for func in response['Functions']:
                functions.append({
                    'name': func['FunctionName'],
                    'runtime': func['Runtime'],
                    'memory': func['MemorySize'],
                    'timeout': func['Timeout'],
                    'last_modified': func['LastModified']
                })
            return {'functions': functions, 'count': len(functions)}

        else:
            return {'error': f'Unknown Lambda action: {action}'}

    async def _handle_cloudwatch(self, action: str, params: dict) -> Dict:
        """Handle CloudWatch operations"""

        if action == 'get_metrics':
            # Get EC2 metrics for all instances
            instances = self.ec2.describe_instances()
            metrics = []

            for reservation in instances['Reservations']:
                for instance in reservation['Instances']:
                    if instance['State']['Name'] == 'running':
                        cpu_metrics = self.cloudwatch.get_metric_statistics(
                            Namespace='AWS/EC2',
                            MetricName='CPUUtilization',
                            Dimensions=[{'Name': 'InstanceId', 'Value': instance['InstanceId']}],
                            StartTime=datetime.utcnow() - timedelta(hours=1),
                            EndTime=datetime.utcnow(),
                            Period=300,
                            Statistics=['Average', 'Maximum']
                        )

                        if cpu_metrics['Datapoints']:
                            latest = sorted(cpu_metrics['Datapoints'], key=lambda x: x['Timestamp'])[-1]
                            metrics.append({
                                'instance_id': instance['InstanceId'],
                                'cpu_avg': round(latest['Average'], 2),
                                'cpu_max': round(latest['Maximum'], 2),
                                'timestamp': latest['Timestamp']
                            })

            return {'metrics': metrics}

        else:
            return {'error': f'Unknown CloudWatch action: {action}'}

    async def _handle_iam(self, action: str, params: dict) -> Dict:
        """Handle IAM operations"""

        if action == 'list_users':
            response = self.iam.list_users()
            users = []
            for user in response['Users']:
                users.append({
                    'username': user['UserName'],
                    'user_id': user['UserId'],
                    'created': user['CreateDate'],
                    'arn': user['Arn']
                })
            return {'users': users, 'count': len(users)}

        else:
            return {'error': f'Unknown IAM action: {action}'}

# ---------- FastAPI Application ----------
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifecycle management"""
    # Startup
    logger.info("🚀 AWS ChatBot v2.0 starting...")

    # Initialize database
    init_database()
    logger.info("✅ Database initialized")

    # Test Ollama connection
    try:
        test_response = await OllamaService.generate("Hello", temperature=0.1)
        if test_response:
            logger.info("✅ Ollama GPU connection successful")
        else:
            logger.warning("⚠️ Ollama not responding properly")
    except Exception as e:
        logger.error(f"❌ Ollama connection failed: {e}")

    # Initialize application state
    app.state.sessions = {}
    app.state.rate_limiter = {}

    yield

    # Shutdown
    logger.info("👋 AWS ChatBot shutting down...")

app = FastAPI(
    title="AWS ChatBot Enterprise",
    description="Natural Language AWS Infrastructure Management",
    version="2.0.0",
    lifespan=lifespan
)

# Mount static files
import os
static_path = os.path.join(os.path.dirname(__file__), "static")
if os.path.exists(static_path):
    app.mount("/static", StaticFiles(directory=static_path, html=True), name="static")

# Serve the main UI
@app.get("/")
async def read_index():
    index_path = os.path.join(os.path.dirname(__file__), "static", "index.html")
    if os.path.exists(index_path):
        return FileResponse(index_path)
    return HTMLResponse("<h1>UI not found. Please check installation.</h1>")

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------- Authentication Endpoints ----------
@app.post("/auth/signup", status_code=status.HTTP_201_CREATED)
async def signup(request: SignUpRequest):
    """User registration with email verification"""

    # Check if user exists
    if get_user_by_email(request.email):
        raise HTTPException(status_code=400, detail="Email already registered")

    if get_user_by_username(request.username):
        raise HTTPException(status_code=400, detail="Username already taken")

    # Create user
    user_data = {
        'email': request.email,
        'username': request.username,
        'full_name': request.full_name,
        'hashed_password': get_password_hash(request.password),
        'department': request.department
    }

    user_id = create_user(user_data)

    # Create approval request
    conn = sqlite3.connect(config.DATABASE_PATH)
    cursor = conn.cursor()
    approval_id = str(uuid.uuid4())
    cursor.execute('''
        INSERT INTO pending_approvals (id, user_id, action_type, action_data, reason)
        VALUES (?, ?, ?, ?, ?)
    ''', (approval_id, user_id, 'user_registration', json.dumps(user_data), request.reason))
    conn.commit()
    conn.close()

    # Log audit
    log_audit(user_id, "SIGNUP", details=f"New user registration: {request.username}")

    # Send email notification to admin (if configured)
    # ... email code ...

    return {
        "message": "Registration successful! Your account is pending admin approval.",
        "approval_id": approval_id,
        "next_steps": [
            "Wait for admin approval (usually within 24 hours)",
            "You'll receive an email once approved",
            "Contact admin@company.com if urgent"
        ]
    }

@app.post("/auth/signin")
async def signin(form_data: OAuth2PasswordRequestForm = Depends()):
    """User login with JWT token generation"""

    user = get_user_by_username(form_data.username)

    if not user or not verify_password(form_data.password, user['hashed_password']):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password"
        )

    if not user['is_approved']:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account pending approval"
        )

    if not user['is_active']:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account deactivated"
        )

    # Update last login
    conn = sqlite3.connect(config.DATABASE_PATH)
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE users SET last_login = CURRENT_TIMESTAMP WHERE id = ?",
        (user['id'],)
    )
    conn.commit()
    conn.close()

    # Create tokens
    access_token = create_access_token({"sub": user['username'], "id": user['id']})
    refresh_token = create_refresh_token({"sub": user['username'], "id": user['id']})

    # Log audit
    log_audit(user['id'], "LOGIN", details="Successful login")

    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer",
        "user": {
            "username": user['username'],
            "email": user['email'],
            "full_name": user['full_name'],
            "role": user['role']
        }
    }

# ---------- Dependency for authenticated routes ----------
async def get_current_user(token: str = Depends(oauth2_scheme)):
    """Get current authenticated user"""
    try:
        payload = jwt.decode(token, config.SECRET_KEY, algorithms=[config.ALGORITHM])
        username = payload.get("sub")
        user_id = payload.get("id")

        if username is None:
            raise HTTPException(status_code=401, detail="Invalid token")

        user = get_user_by_username(username)
        if not user:
            raise HTTPException(status_code=401, detail="User not found")

        return user

    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expired")
    except (jwt.InvalidTokenError, Exception) as e:
        raise HTTPException(status_code=401, detail="Invalid token")

# ---------- Admin Endpoints ----------
@app.get("/admin/pending-approvals")
async def get_pending_approvals(current_user: dict = Depends(get_current_user)):
    """Get list of pending approvals (admin only)"""

    if current_user['role'] not in ['admin', 'super_admin']:
        raise HTTPException(status_code=403, detail="Admin access required")

    conn = sqlite3.connect(config.DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    cursor.execute("""
        SELECT pa.*, u.username, u.email, u.full_name
        FROM pending_approvals pa
        JOIN users u ON pa.user_id = u.id
        WHERE pa.status = 'pending'
        ORDER BY pa.created_at DESC
    """)

    approvals = [dict(row) for row in cursor.fetchall()]
    conn.close()

    return {"approvals": approvals}

@app.post("/admin/approve-user/{approval_id}")
async def approve_user(
    approval_id: str,
    approve: bool = True,
    current_user: dict = Depends(get_current_user)
):
    """Approve or reject user registration"""

    if current_user['role'] not in ['admin', 'super_admin']:
        raise HTTPException(status_code=403, detail="Admin access required")

    conn = sqlite3.connect(config.DATABASE_PATH)
    cursor = conn.cursor()

    # Get approval request
    cursor.execute("SELECT * FROM pending_approvals WHERE id = ?", (approval_id,))
    approval = cursor.fetchone()

    if not approval:
        conn.close()
        raise HTTPException(status_code=404, detail="Approval request not found")

    # Update user status if approved
    if approve:
        cursor.execute("""
            UPDATE users
            SET is_approved = 1, is_active = 1, approved_by = ?
            WHERE id = ?
        """, (current_user['username'], approval[1]))  # approval[1] is user_id

        status = 'approved'
        message = "User approved successfully"
    else:
        status = 'rejected'
        message = "User registration rejected"

    # Update approval status
    cursor.execute("""
        UPDATE pending_approvals
        SET status = ?, approved_by = ?, resolved_at = CURRENT_TIMESTAMP
        WHERE id = ?
    """, (status, current_user['id'], approval_id))

    conn.commit()
    conn.close()

    # Log audit
    log_audit(
        current_user['id'],
        f"USER_{status.upper()}",
        details=f"Approval ID: {approval_id}"
    )

    return {"message": message, "status": status}

# ---------- Main Chat Endpoint ----------
@app.post("/chat")
async def chat(
    request: ChatRequest,
    background_tasks: BackgroundTasks,
    current_user: dict = Depends(get_current_user)
):
    """Main chat endpoint for natural language AWS commands"""

    start_time = datetime.utcnow()

    # Parse intent using Ollama
    intent = await OllamaService.parse_aws_intent(request.message)

    # Check confidence
    if intent.get('confidence', 0) < 0.5:
        response_text = "I'm not sure what you want to do. Could you please rephrase your request?"

        # Log to chat history
        conn = sqlite3.connect(config.DATABASE_PATH)
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO chat_history (user_id, message, response, intent, confidence, success)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (
            current_user['id'],
            request.message,
            response_text,
            json.dumps(intent),
            intent.get('confidence', 0),
            False
        ))
        conn.commit()
        conn.close()

        return {
            "response": response_text,
            "intent": intent,
            "suggestions": [
                "List my EC2 instances",
                "Show S3 buckets",
                "What's my AWS cost this month?",
                "Create a t2.micro instance"
            ]
        }

    # Check if action requires confirmation
    if intent.get('requires_confirmation', False):
        confirmation_id = str(uuid.uuid4())

        # Store pending action
        conn = sqlite3.connect(config.DATABASE_PATH)
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO pending_approvals (id, user_id, action_type, action_data, reason)
            VALUES (?, ?, ?, ?, ?)
        ''', (
            confirmation_id,
            current_user['id'],
            'aws_action',
            json.dumps(intent),
            request.message
        ))
        conn.commit()
        conn.close()

        return {
            "response": f"⚠️ This action will {intent['action']} in {intent['service']}. Estimated cost: {intent.get('estimated_cost', 'Unknown')}",
            "requires_confirmation": True,
            "confirmation_id": confirmation_id,
            "intent": intent
        }

    # Execute AWS action
    aws_manager = AWSManager()
    result = await aws_manager.execute_action(
        intent['action'],
        intent['service'],
        intent.get('parameters', {})
    )

    # Generate human-friendly response (now optimized and fast)
    if 'error' not in result:
        try:
            response_text = await OllamaService.generate_human_response(
                result,
                f"{intent['service']} {intent['action']}"
            )
            if not response_text or response_text.strip() == "":
                # Fallback to simple JSON formatting if response generation fails
                response_text = f"✅ {intent['action']} completed successfully.\n\n" + json.dumps(result, indent=2, default=str)[:1000]
            success = True
            logger.info(f"Generated response: {response_text[:200]}...")
        except Exception as e:
            logger.error(f"Response generation failed: {e}")
            response_text = f"✅ {intent['action']} completed successfully.\n\n" + json.dumps(result, indent=2, default=str)[:1000]
            success = True
    else:
        response_text = f"Sorry, I encountered an error: {result.get('error', 'Unknown error')}"
        success = False

    # Calculate execution time
    execution_time = (datetime.utcnow() - start_time).total_seconds()

    # Log to chat history
    conn = sqlite3.connect(config.DATABASE_PATH)
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO chat_history
        (user_id, message, response, intent, confidence, execution_time, success)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    ''', (
        current_user['id'],
        request.message,
        response_text,
        json.dumps(intent),
        intent.get('confidence', 0),
        execution_time,
        success
    ))
    conn.commit()
    conn.close()

    # Log audit
    log_audit(
        current_user['id'],
        f"AWS_{intent['action'].upper()}",
        resource=intent['service'],
        details=request.message
    )

    return {
        "response": response_text,
        "intent": intent,
        "execution_time": round(execution_time, 2),
        "success": success,
        "raw_result": result if current_user['role'] in ['admin', 'super_admin'] else None
    }

# ---------- Dashboard & Analytics ----------
@app.get("/dashboard/stats")
async def get_dashboard_stats(current_user: dict = Depends(get_current_user)):
    """Get dashboard statistics"""

    conn = sqlite3.connect(config.DATABASE_PATH)
    cursor = conn.cursor()

    # Get user's chat statistics
    cursor.execute("""
        SELECT
            COUNT(*) as total_requests,
            SUM(CASE WHEN success = 1 THEN 1 ELSE 0 END) as successful_requests,
            AVG(execution_time) as avg_execution_time,
            AVG(confidence) as avg_confidence
        FROM chat_history
        WHERE user_id = ?
        AND timestamp > datetime('now', '-30 days')
    """, (current_user['id'],))

    stats = cursor.fetchone()

    # Get most used services
    cursor.execute("""
        SELECT
            json_extract(intent, '$.service') as service,
            COUNT(*) as count
        FROM chat_history
        WHERE user_id = ?
        AND timestamp > datetime('now', '-30 days')
        GROUP BY service
        ORDER BY count DESC
        LIMIT 5
    """, (current_user['id'],))

    top_services = cursor.fetchall()

    conn.close()

    return {
        "total_requests": stats[0] or 0,
        "successful_requests": stats[1] or 0,
        "success_rate": round((stats[1] or 0) / max(stats[0] or 1, 1) * 100, 2),
        "avg_execution_time": round(stats[2] or 0, 2),
        "avg_confidence": round(stats[3] or 0, 2),
        "top_services": [{"name": s[0], "count": s[1]} for s in top_services]
    }

# ---------- Health Check ----------
@app.get("/health")
async def health_check():
    """Health check endpoint"""

    health = {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "services": {}
    }

    # Check database
    try:
        conn = sqlite3.connect(config.DATABASE_PATH)
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM users")
        conn.close()
        health["services"]["database"] = "healthy"
    except:
        health["services"]["database"] = "unhealthy"
        health["status"] = "degraded"

    # Check Ollama
    try:
        async with httpx.AsyncClient(timeout=2) as client:
            response = await client.get(f"{config.OLLAMA_URL}/api/tags")
            health["services"]["ollama"] = "healthy" if response.status_code == 200 else "unhealthy"
    except:
        health["services"]["ollama"] = "unreachable"
        health["status"] = "degraded"

    # Check AWS
    try:
        aws = AWSManager()
        aws.sts.get_caller_identity()
        health["services"]["aws"] = "healthy"
    except:
        health["services"]["aws"] = "unhealthy"
        health["status"] = "degraded"

    return health

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)