# Brydge Heroku Deployment Guide

This guide will help you deploy Brydge to Heroku.

## Prerequisites

1. **Heroku CLI** installed and logged in
2. **Git** repository initialized
3. **Required API Keys**:
   - NVIDIA API key (for LLM)
   - GitHub OAuth credentials
   - Weaviate instance URL (or use Weaviate Cloud Services)

## Step 1: Prepare Your Repository

Make sure your code is committed to Git:

```bash
git add .
git commit -m "Prepare for Heroku deployment"
```

## Step 2: Create Heroku App

```bash
# Create the app
heroku create your-app-name

# Add required addons
heroku addons:create heroku-postgresql:mini
heroku addons:create heroku-redis:mini
```

## Step 3: Set Environment Variables

Set all required environment variables:

```bash
# Core settings
heroku config:set SECRET_KEY="$(openssl rand -base64 32)"
heroku config:set ENVIRONMENT=production
heroku config:set LLM_PROVIDER=nvidia

# NVIDIA API
heroku config:set NVIDIA_API_KEY="your_nvidia_api_key"
heroku config:set NVIDIA_BASE_URL="https://integrate.api.nvidia.com/v1"
heroku config:set NVIDIA_MODEL="nvidia/llama-3_3-nemotron-super-49b-v1_5"
heroku config:set NVIDIA_EMBEDDING_MODEL="nvidia/nv-embedqa-e5-v5"

# GitHub OAuth
heroku config:set GITHUB_CLIENT_ID="your_github_client_id"
heroku config:set GITHUB_CLIENT_SECRET="your_github_client_secret"

# Slack OAuth
heroku config:set SLACK_CLIENT_ID="your_slack_client_id"
heroku config:set SLACK_CLIENT_SECRET="your_slack_client_secret"
heroku config:set SLACK_SIGNING_SECRET="your_slack_signing_secret"

# Weaviate (use Weaviate Cloud Services or self-hosted)
heroku config:set WEAVIATE_URL="https://your-weaviate-instance.weaviate.network"

# Application URLs
heroku config:set FRONTEND_URL="https://your-app-name.herokuapp.com"
heroku config:set BACKEND_URL="https://your-app-name.herokuapp.com"
```

## Step 4: Configure OAuth Providers

### GitHub OAuth
1. Go to GitHub Developer Settings
2. Create a new OAuth App
3. Set Authorization callback URL to: `https://your-app-name.herokuapp.com/api/oauth/github/callback`
4. Copy the Client ID and Secret to Heroku config

### Slack OAuth
1. Go to [Slack API](https://api.slack.com/apps)
2. Create a new app and configure OAuth
3. Set redirect URL to: `https://your-app-name.herokuapp.com/api/oauth/slack/callback`
4. Add required scopes (see SLACK_SETUP.md for details)
5. Copy the Client ID and Secret to Heroku config

## Step 5: Set Up Weaviate

### Option A: Weaviate Cloud Services (Recommended)
1. Sign up at [Weaviate Cloud Services](https://console.weaviate.cloud/)
2. Create a new cluster
3. Get the cluster URL and set it as `WEAVIATE_URL`

### Option B: Self-hosted Weaviate
You'll need to deploy Weaviate separately (not on Heroku due to resource constraints).

## Step 6: Deploy to Heroku

```bash
# Deploy the app
git push heroku main

# Run database migrations
heroku run "cd backend && alembic upgrade head"

# Scale the dynos
heroku ps:scale web=1 worker=1 beat=1
```

## Step 7: Create Initial User

```bash
# Create a test user (optional)
heroku run "cd backend && python -c \"
from app.db.database import SessionLocal
from app.models.user import User
from app.api.auth import get_password_hash
db = SessionLocal()
user = User(
    email='admin@yourdomain.com',
    hashed_password=get_password_hash('your_secure_password'),
    full_name='Admin User',
    is_active=True
)
db.add(user)
db.commit()
db.close()
print('User created successfully')
\""
```

## Step 8: Verify Deployment

1. Open your app: `https://your-app-name.herokuapp.com`
2. Check health endpoint: `https://your-app-name.herokuapp.com/health`
3. Test login with the user you created
4. Try connecting a GitHub brydge

## Troubleshooting

### Common Issues

1. **Build Failures**: Check the build logs with `heroku logs --tail`
2. **Database Connection**: Ensure PostgreSQL addon is provisioned
3. **Redis Connection**: Ensure Redis addon is provisioned
4. **Weaviate Connection**: Verify WEAVIATE_URL is correct and accessible
5. **OAuth Issues**: Check callback URLs match exactly

### Useful Commands

```bash
# View logs
heroku logs --tail

# Check dyno status
heroku ps

# Access database
heroku pg:psql

# Run one-off commands
heroku run "cd backend && python -c 'print(\"Hello\")'"

# Scale dynos
heroku ps:scale web=1 worker=1 beat=1
```

## Production Considerations

1. **Security**: Use strong SECRET_KEY and secure all API keys
2. **Monitoring**: Set up Heroku monitoring and alerts
3. **Backups**: Configure automated PostgreSQL backups
4. **Scaling**: Monitor usage and scale dynos as needed
5. **Custom Domain**: Configure custom domain if needed

## Cost Estimation

- **Basic Dyno**: $7/month per dyno (web, worker, beat = $21/month)
- **PostgreSQL Mini**: $5/month
- **Redis Mini**: $3/month
- **Total**: ~$29/month for basic setup

## Next Steps

1. Set up monitoring and alerts
2. Configure custom domain
3. Set up CI/CD pipeline
4. Add additional OAuth providers (Jira, Confluence, Slack)
5. Implement user registration
6. Add admin dashboard
