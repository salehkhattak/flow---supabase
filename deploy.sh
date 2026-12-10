#!/bin/bash

# Brydge Heroku Deployment Script
# Usage: ./deploy.sh <app-name>

set -e

APP_NAME=$1

if [ -z "$APP_NAME" ]; then
    echo "Usage: ./deploy.sh <app-name>"
    echo "Example: ./deploy.sh brydge-ai-hub"
    exit 1
fi

echo "🚀 Deploying Brydge to Heroku as '$APP_NAME'"

# Check if Heroku CLI is installed
if ! command -v heroku &> /dev/null; then
    echo "❌ Heroku CLI is not installed. Please install it first."
    echo "Visit: https://devcenter.heroku.com/articles/heroku-cli"
    exit 1
fi

# Check if logged in to Heroku
if ! heroku auth:whoami &> /dev/null; then
    echo "❌ Not logged in to Heroku. Please run 'heroku login' first."
    exit 1
fi

echo "✅ Heroku CLI is ready"

# Create app if it doesn't exist
if ! heroku apps:info $APP_NAME &> /dev/null; then
    echo "📱 Creating Heroku app: $APP_NAME"
    heroku create $APP_NAME
else
    echo "📱 App $APP_NAME already exists"
fi

# Add required addons
echo "🔧 Adding required addons..."
heroku addons:create heroku-postgresql:mini --app $APP_NAME || echo "PostgreSQL already added"
heroku addons:create heroku-redis:mini --app $APP_NAME || echo "Redis already added"

# Set basic environment variables
echo "⚙️ Setting environment variables..."
heroku config:set SECRET_KEY="$(openssl rand -base64 32)" --app $APP_NAME
heroku config:set ENVIRONMENT=production --app $APP_NAME
heroku config:set LLM_PROVIDER=nvidia --app $APP_NAME
heroku config:set NVIDIA_BASE_URL="https://integrate.api.nvidia.com/v1" --app $APP_NAME
heroku config:set NVIDIA_MODEL="nvidia/llama-3_3-nemotron-super-49b-v1_5" --app $APP_NAME
heroku config:set NVIDIA_EMBEDDING_MODEL="nvidia/nv-embedqa-e5-v5" --app $APP_NAME

# Set app URLs
heroku config:set FRONTEND_URL="https://$APP_NAME.herokuapp.com" --app $APP_NAME
heroku config:set BACKEND_URL="https://$APP_NAME.herokuapp.com" --app $APP_NAME

echo "⚠️  IMPORTANT: You need to set the following environment variables manually:"
echo "   heroku config:set NVIDIA_API_KEY='your_nvidia_api_key' --app $APP_NAME"
echo "   heroku config:set GITHUB_CLIENT_ID='your_github_client_id' --app $APP_NAME"
echo "   heroku config:set GITHUB_CLIENT_SECRET='your_github_client_secret' --app $APP_NAME"
echo "   heroku config:set WEAVIATE_URL='your_weaviate_url' --app $APP_NAME"

# Deploy the app
echo "🚀 Deploying to Heroku..."
git push heroku main

# Run database migrations
echo "🗄️ Running database migrations..."
heroku run "cd backend && alembic upgrade head" --app $APP_NAME

# Scale dynos
echo "📈 Scaling dynos..."
heroku ps:scale web=1 worker=1 beat=1 --app $APP_NAME

echo "✅ Deployment complete!"
echo "🌐 Your app is available at: https://$APP_NAME.herokuapp.com"
echo "📊 Check status with: heroku ps --app $APP_NAME"
echo "📝 View logs with: heroku logs --tail --app $APP_NAME"

echo ""
echo "🔧 Next steps:"
echo "1. Set the required environment variables (see above)"
echo "2. Configure GitHub OAuth callback URL"
echo "3. Set up Weaviate instance"
echo "4. Create an initial user"
echo "5. Test the deployment"
