#!/bin/bash
# Production deployment script for devchatop.petroit.ai

set -e

echo "╔══════════════════════════════════════════════════════════╗"
echo "║     🚀 AWS ChatBot Production Deployment                  ║"
echo "║         Target: devchatop.petroit.ai                      ║"
echo "╠══════════════════════════════════════════════════════════╣"

# Colors
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
BLUE='\033[0;34m'
NC='\033[0m'

print_status() { echo -e "${GREEN}✓${NC} $1"; }
print_warning() { echo -e "${YELLOW}⚠${NC} $1"; }
print_error() { echo -e "${RED}✗${NC} $1"; }
print_info() { echo -e "${BLUE}ℹ${NC} $1"; }

# Check prerequisites
echo "║                                                            ║"
echo "║ 1. Checking prerequisites...                              ║"
echo "║                                                            ║"

# Check if .env exists
if [ ! -f .env ]; then
    print_warning "Creating .env from template..."
    cp .env.example .env
    print_error "Please edit .env with your AWS credentials!"
    echo "║                                                            ║"
    echo "║ Add your credentials to .env:                             ║"
    echo "║   AWS_ACCESS_KEY_ID=your-key                              ║"
    echo "║   AWS_SECRET_ACCESS_KEY=your-secret                       ║"
    echo "╚══════════════════════════════════════════════════════════╝"
    exit 1
fi
print_status ".env file found"

# Check if Ollama is running
if docker ps | grep -q ollama; then
    print_status "Ollama is running"
else
    print_error "Ollama is not running!"
    exit 1
fi

# Check if Nginx Proxy Manager is running
if docker ps | grep -q npm; then
    print_status "Nginx Proxy Manager is running"
else
    print_error "Nginx Proxy Manager is not running!"
    exit 1
fi

# Build and deploy
echo "║                                                            ║"
echo "║ 2. Building Docker image...                               ║"
echo "║                                                            ║"

docker-compose -f docker-compose.prod.yml build
print_status "Docker image built successfully"

echo "║                                                            ║"
echo "║ 3. Deploying application...                               ║"
echo "║                                                            ║"

# Stop any existing container
docker-compose -f docker-compose.prod.yml down 2>/dev/null || true

# Start new container
docker-compose -f docker-compose.prod.yml up -d
print_status "Application deployed"

# Wait for health check
echo "║                                                            ║"
echo "║ 4. Waiting for health check...                            ║"
echo "║                                                            ║"

sleep 10

if curl -f http://localhost:8002/health > /dev/null 2>&1; then
    print_status "Health check passed!"
else
    print_warning "Health check failed, checking logs..."
    docker logs aws_chatbot --tail 50
fi

# Configure Nginx Proxy Manager
echo "║                                                            ║"
echo "║ 5. Nginx Proxy Manager Configuration                      ║"
echo "║                                                            ║"

print_info "Please configure in NPM UI (http://localhost:81):"
echo ""
echo "   Domain: devchatop.petroit.ai"
echo "   Forward Host: aws_chatbot"
echo "   Forward Port: 8000"
echo "   Enable SSL: Yes (Let's Encrypt)"
echo "   Force SSL: Yes"
echo "   Websocket Support: Yes"

# Show status
echo "║                                                            ║"
echo "╠══════════════════════════════════════════════════════════╣"
echo "║           🎉 Deployment Complete!                          ║"
echo "╠══════════════════════════════════════════════════════════╣"
echo "║                                                            ║"
echo "║ Local Access:                                              ║"
echo "║   • API:        http://localhost:8002                     ║"
echo "║   • API Docs:   http://localhost:8002/api/docs            ║"
echo "║   • Dashboard:  http://localhost:8002/dashboard           ║"
echo "║   • Terminal:   http://localhost:8002/terminal            ║"
echo "║                                                            ║"
echo "║ Production Access (after NPM config):                     ║"
echo "║   • Main:       https://devchatop.petroit.ai              ║"
echo "║   • API Docs:   https://devchatop.petroit.ai/api/docs     ║"
echo "║   • Dashboard:  https://devchatop.petroit.ai/dashboard    ║"
echo "║                                                            ║"
echo "║ Container Status:                                          ║"
echo "╚══════════════════════════════════════════════════════════╝"

docker ps --format "table {{.Names}}\t{{.Status}}" | grep -E "(aws_chatbot|ollama|npm)"

echo ""
echo "📋 Next Steps:"
echo "1. Configure NPM: http://localhost:81"
echo "2. Test API: curl http://localhost:8002/health"
echo "3. View logs: docker logs -f aws_chatbot"