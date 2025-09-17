#!/bin/bash
set -e

# Colors for output
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# Default environment
ENV="staging"
DOMAIN=""
EMAIL=""

# Parse command line arguments
while [[ $# -gt 0 ]]; do
  case $1 in
    --env=*)
      ENV="${1#*=}"
      shift
      ;;
    --domain=*)
      DOMAIN="${1#*=}"
      shift
      ;;
    --email=*)
      EMAIL="${1#*=}"
      shift
      ;;
    *)
      echo "Unknown parameter: $1"
      exit 1
      ;;
  esac
done

# Validate environment
if [[ "$ENV" != "staging" && "$ENV" != "production" ]]; then
  echo -e "${RED}Error: Environment must be either 'staging' or 'production'${NC}"
  exit 1
fi

# Check if domain is provided
if [ -z "$DOMAIN" ]; then
  echo -e "${YELLOW}Warning: No domain provided. Using localhost${NC}"
  DOMAIN="localhost"
fi

# Check if email is provided for Let's Encrypt
if [ -z "$EMAIL" ]; then
  echo -e "${YELLOW}Warning: No email provided for Let's Encrypt. Using admin@$DOMAIN${NC}"
  EMAIL="admin@$DOMAIN"
fi

echo -e "${GREEN}Starting deployment to $ENV environment...${NC}"

# Export environment variables
export DOMAIN_NAME=$DOMAIN
export CERTBOT_EMAIL=$EMAIL

# Create necessary directories
echo -e "${GREEN}Creating directories...${NC}"
mkdir -p deploy/nginx
deploy/ssl/{conf,www,logs}
data/{backend,static,media}

# Copy configuration files
echo -e "${GREEN}Copying configuration files...${NC}"
cp -r deploy/nginx /etc/nginx/conf.d

# Generate a random secret key if not exists
if [ ! -f .env ]; then
  echo -e "${GREEN}Generating .env file...${NC}"
  cat > .env <<EOL
# Database
POSTGRES_USER=ai_revision
POSTGRES_PASSWORD=$(openssl rand -hex 32)
POSTGRES_DB=ai_revision_${ENV}

# Backend
SECRET_KEY=$(openssl rand -hex 32)
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=10080

# Domain
DOMAIN_NAME=${DOMAIN}

# Environment
ENVIRONMENT=${ENV}
EOL
fi

# Load environment variables
set -a
source .env
set +a

# Start services
echo -e "${GREEN}Starting services...${NC}"
if [ "$ENV" = "production" ]; then
  docker-compose -f docker-compose.prod.yml up -d --build
else
  docker-compose -f docker-compose.staging.yml up -d --build
fi

# Set up SSL with Let's Encrypt (only for production and staging with valid domain)
if [ "$DOMAIN" != "localhost" ]; then
  echo -e "${GREEN}Setting up SSL with Let's Encrypt...${NC}"
  
  # Stop nginx temporarily
  docker stop ai_revision_nginx_${ENV}
  
  # Run certbot
  docker-compose -f docker-compose.${ENV}.yml run --rm certbot
  
  # Start nginx
  docker start ai_revision_nginx_${ENV}
  
  # Create a cron job for certificate renewal
  echo -e "${GREEN}Setting up certificate renewal...${NC}"
  (crontab -l 2>/dev/null; echo "0 0 * * 0 docker-compose -f /path/to/docker-compose.${ENV}.yml run --rm certbot renew --quiet --deploy-hook 'docker exec ai_revision_nginx_${ENV} nginx -s reload'") | crontab -
fi

echo -e "${GREEN}Deployment to $ENV environment completed successfully!${NC}"
echo -e "${GREEN}Your application is available at: https://$DOMAIN${NC}"
