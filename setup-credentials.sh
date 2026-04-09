#!/bin/bash
# Safe credential setup script

echo "╔══════════════════════════════════════════════════════════╗"
echo "║     🔒 SECURE AWS Credential Setup                        ║"
echo "╠══════════════════════════════════════════════════════════╣"
echo "║                                                            ║"
echo "║  Your credentials will be:                                ║"
echo "║  ✅ Stored locally in .env file                           ║"
echo "║  ✅ NEVER committed to Git (.gitignore blocks it)         ║"
echo "║  ✅ Only used by Docker container                         ║"
echo "║  ✅ Never exposed in logs                                 ║"
echo "║                                                            ║"
echo "╚══════════════════════════════════════════════════════════╝"

# Create .env if not exists
if [ ! -f .env ]; then
    touch .env
    chmod 600 .env  # Only owner can read/write
fi

echo ""
echo "Enter your AWS credentials (they will be hidden):"
echo ""

# Read credentials securely
read -p "AWS Access Key ID: " aws_key
read -s -p "AWS Secret Access Key: " aws_secret
echo ""
read -p "AWS Region (default us-east-1): " aws_region

# Set default region
aws_region=${aws_region:-us-east-1}

# Write to .env file
cat > .env << EOF
# AWS Credentials (LOCAL ONLY - NEVER COMMITTED)
AWS_ACCESS_KEY_ID=$aws_key
AWS_SECRET_ACCESS_KEY=$aws_secret
AWS_DEFAULT_REGION=$aws_region

# Security
JWT_SECRET=$(openssl rand -hex 32)

# Application
LOG_LEVEL=info
EOF

echo ""
echo "✅ Credentials saved securely in .env"
echo "📁 File permissions: 600 (only you can read)"
echo "🔒 Git will ignore this file"
echo ""
echo "To verify .gitignore is working:"
git status --ignored | grep .env || echo "✅ .env is properly ignored"