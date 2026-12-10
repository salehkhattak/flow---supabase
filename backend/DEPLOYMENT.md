# Production Deployment Guide

## Docker Deployment

### Building the Image

```bash
# Build the Docker image
docker build -t brydge-backend .

# Run the container
docker run -p 8000:8000 --env-file .env brydge-backend
```

### Docker Compose

```yaml
version: '3.8'
services:
  backend:
    build: ./backend
    ports:
      - "8000:8000"
    environment:
      - ANTHROPIC_API_KEY=${ANTHROPIC_API_KEY}
      - ANTHROPIC_MODEL=claude-3-5-sonnet-20241022
      - CLAUDE_CLI_PATH=claude
    env_file:
      - .env
    depends_on:
      - postgres
      - redis
```

## Heroku Deployment

### Prerequisites

1. **Heroku CLI installed**
2. **Heroku app created**
3. **Environment variables set**

### Setup Steps

1. **Set environment variables in Heroku:**
   ```bash
   heroku config:set ANTHROPIC_API_KEY=your_api_key_here
   heroku config:set ANTHROPIC_MODEL=claude-3-5-sonnet-20241022
   heroku config:set CLAUDE_CLI_PATH=claude
   ```

2. **Deploy to Heroku:**
   ```bash
   git push heroku main
   ```

3. **Run database migrations:**
   ```bash
   heroku run alembic upgrade head
   ```

4. **Verify deployment:**
   ```bash
   heroku logs --tail
   ```

### Heroku Buildpacks

The app uses multiple buildpacks:
- **Python buildpack** (primary)
- **Node.js buildpack** (for Claude CLI)

Set buildpacks in order:
```bash
heroku buildpacks:set heroku/python
heroku buildpacks:add heroku/nodejs
```

## Environment Variables for Production

### Required Variables

```bash
# Anthropic/Claude
ANTHROPIC_API_KEY=your_anthropic_api_key_here
ANTHROPIC_MODEL=claude-3-5-sonnet-20241022
CLAUDE_CLI_PATH=claude

# Database
DATABASE_URL=postgresql://user:pass@host:port/dbname

# Redis
REDIS_URL=redis://host:port/0

# Other required variables...
```

### Security Notes

- Never commit API keys to version control
- Use environment variables for all secrets
- Rotate API keys regularly
- Use different keys for staging/production

## Verification

### Check Claude CLI Installation

```bash
# In Docker container
docker exec -it <container_id> claude --version

# In Heroku
heroku run claude --version
```

### Health Check

The Docker image includes a health check that verifies:
- Claude CLI is installed and accessible
- Node.js is available
- All dependencies are working

## Troubleshooting

### Common Issues

1. **Claude CLI not found**
   - Check Node.js buildpack is installed
   - Verify package.json is in backend directory
   - Check build logs for npm install errors

2. **Permission denied errors**
   - Verify ANTHROPIC_API_KEY is set correctly
   - Check API key has proper permissions
   - Ensure model access in Anthropic console

3. **Git clone failures**
   - Check network connectivity
   - Verify repository URLs are accessible
   - For private repos, ensure proper credentials

### Logs

```bash
# Docker
docker logs <container_id>

# Heroku
heroku logs --tail

# Check specific service
heroku logs --tail --dyno web
```

## Scaling

### Horizontal Scaling

- Use multiple worker dynos for Celery
- Load balance web dynos
- Use Redis for session storage

### Resource Limits

- Monitor memory usage (Claude CLI adds overhead)
- Set appropriate dyno sizes
- Use process monitoring

## Monitoring

### Health Endpoints

- `GET /health` - Application health
- `GET /api/mcp/health` - MCP server health
- Docker health check - Claude CLI verification

### Metrics to Monitor

- API response times
- Claude CLI execution times
- Memory usage
- Error rates
- Queue lengths (Celery)
