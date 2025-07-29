#!/bin/bash

# EC2 Initial Setup Script for Tubewise Backend
# This script prepares an EC2 instance for application deployment.
# It should be run once per instance.
# Usage: ./setup-ec2.sh your-domain.com your-email@example.com

set -euo pipefail

if [ "$#" -ne 2 ]; then
    echo "Usage: $0 <DOMAIN_NAME> <ADMIN_EMAIL>"
    exit 1
fi

DOMAIN_NAME=$1
ADMIN_EMAIL=$2

echo "🔧 Starting EC2 setup for domain: $DOMAIN_NAME"

# --- Install Dependencies ---
echo "📦 Installing system packages (Python, Nginx, Certbot)..."
sudo apt-get update
sudo apt-get install -y python3.11 python3.11-venv nginx certbot python3-certbot-nginx

# --- Create Application Directories ---
echo "📁 Creating application directories..."
mkdir -p /home/ubuntu/app/{active,backup}
sudo chown -R ubuntu:ubuntu /home/ubuntu/app

# --- Setup Nginx and SSL ---
echo "🌐 Configuring Nginx and obtaining SSL certificate..."

# Create the complete Nginx config (HTTPS-ready)
sudo tee /etc/nginx/sites-available/backend > /dev/null <<EOF
server {
    listen 80;
    server_name ${DOMAIN_NAME};
    return 301 https://\$host\$request_uri;
}

server {
    listen 443 ssl;
    server_name ${DOMAIN_NAME};

    client_max_body_size 10M;

    # SSL certificates (Certbot will add the actual paths)
    ssl_certificate /etc/letsencrypt/live/${DOMAIN_NAME}/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/${DOMAIN_NAME}/privkey.pem;
    include /etc/letsencrypt/options-ssl-nginx.conf;
    ssl_dhparam /etc/letsencrypt/ssl-dhparams.pem;

    # WebSocket endpoint
    location /ws/ {
        proxy_pass http://127.0.0.1:8000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade \$http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_set_header Host \$host;
        proxy_set_header X-Real-IP \$remote_addr;
        proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto \$scheme;
        proxy_buffering off;
    }

    # Regular HTTP endpoints
    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host \$host;
        proxy_set_header X-Real-IP \$remote_addr;
        proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto \$scheme;
    }
}
EOF

# Enable the site
if [ ! -L /etc/nginx/sites-enabled/backend ]; then
  sudo ln -s /etc/nginx/sites-available/backend /etc/nginx/sites-enabled/
fi
sudo rm -f /etc/nginx/sites-enabled/default

# Test and restart nginx
sudo nginx -t && sudo systemctl restart nginx

# Obtain SSL certificate in cert-only mode (doesn't modify config)
echo "🔒 Obtaining SSL certificate with Certbot..."
sudo certbot certonly --nginx -d "$DOMAIN_NAME" --non-interactive --agree-tos --email "$ADMIN_EMAIL"

# Certbot automatically creates a renewal cronjob/systemd timer.
# The deployment workflow will now place the final nginx config.

echo "✅ EC2 setup complete. The instance is ready for deployment." 