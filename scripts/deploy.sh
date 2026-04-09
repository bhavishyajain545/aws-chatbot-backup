#!/bin/bash
# Deployment script for AWS ChatBot

set -e

echo "╔══════════════════════════════════════════════════════════╗"
echo "║           🚀 AWS ChatBot Deployment Script                ║"
echo "╠══════════════════════════════════════════════════════════╣"

# Colors
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

# Function to print colored output
print_status() {
    echo -e "${GREEN}✓${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}⚠${NC} $1"
}

print_error() {
    echo -e "${RED}✗${NC} $1"
}

# Check prerequisites
check_prerequisites() {
    echo "║ Checking prerequisites...                                 ║"

    # Check Docker
    if ! command -v docker &> /dev/null; then
        print_error "Docker not found. Please install Docker first."
        exit 1
    fi
    print_status "Docker found"

    # Check Docker Compose
    if ! command -v docker-compose &> /dev/null; then
        print_error "Docker Compose not found. Please install Docker Compose."
        exit 1
    fi
    print_status "Docker Compose found"

    # Check .env file
    if [ ! -f .env ]; then
        print_warning ".env file not found. Creating from template..."
        cp .env.example .env
        print_warning "Please edit .env file with your AWS credentials"
        exit 1
    fi
    print_status ".env file found"
}

# Check ports
check_ports() {
    echo "║                                                            ║"
    echo "║ Checking port availability...                             ║"

    ./scripts/check_ports.sh || {
        print_error "Port check failed. Please free up required ports."
        exit 1
    }
}

# Pull Ollama models
setup_ollama() {
    echo "║                                                            ║"
    echo "║ Setting up Ollama...                                      ║"

    # Start Ollama container first
    docker-compose up -d ollama
    sleep 5

    # Pull mistral model
    print_status "Pulling Mistral model..."
    docker exec ollama ollama pull mistral || print_warning "Could not pull Mistral model"
}

# Build and deploy
deploy() {
    echo "║                                                            ║"
    echo "║ Building and deploying...                                 ║"

    # Build images
    print_status "Building Docker images..."
    docker-compose build

    # Start services
    print_status "Starting services..."
    docker-compose up -d

    # Wait for services to be healthy
    print_status "Waiting for services to be healthy..."
    sleep 10

    # Check health
    if curl -f http://localhost:8000/health > /dev/null 2>&1; then
        print_status "API is healthy!"
    else
        print_warning "API health check failed. Check logs with: docker-compose logs"
    fi
}

# Show status
show_status() {
    echo "║                                                            ║"
    echo "╠══════════════════════════════════════════════════════════╣"
    echo "║                  Deployment Complete! 🎉                  ║"
    echo "╠══════════════════════════════════════════════════════════╣"
    echo "║                                                            ║"
    echo "║ Access points:                                            ║"
    echo "║   • API:        http://localhost:8000                     ║"
    echo "║   • API Docs:   http://localhost:8000/api/docs            ║"
    echo "║   • Health:     http://localhost:8000/health              ║"
    echo "║                                                            ║"
    echo "║ Useful commands:                                          ║"
    echo "║   • View logs:     docker-compose logs -f                 ║"
    echo "║   • Stop services: docker-compose down                    ║"
    echo "║   • Restart:       docker-compose restart                 ║"
    echo "║                                                            ║"
    echo "╚══════════════════════════════════════════════════════════╝"
}

# Main execution
main() {
    check_prerequisites
    check_ports
    setup_ollama
    deploy
    show_status
}

# Run main function
main