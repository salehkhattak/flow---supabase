# Slack OAuth Setup Guide

This guide will help you set up Slack OAuth integration for Brydge.

## Prerequisites

1. A Slack workspace where you have admin permissions
2. Access to your Heroku app configuration
3. Your Brydge app deployed and running

## Step 1: Create a Slack App

1. Go to [Slack API](https://api.slack.com/apps)
2. Click "Create New App"
3. Choose "From scratch"
4. Enter app name: "Brydge AI Knowledge Hub"
5. Select your workspace
6. Click "Create App"

## Step 2: Configure OAuth & Permissions

### Basic Information
1. Go to "Basic Information" in the left sidebar
2. Note down your **Client ID** and **Client Secret**
3. Add a description: "AI-powered knowledge orchestration for engineering teams"

### OAuth & Permissions
1. Go to "OAuth & Permissions" in the left sidebar
2. Add the following redirect URLs:
   - `https://your-app-name.herokuapp.com/api/oauth/slack/callback`
   - Replace `your-app-name` with your actual Heroku app name

3. Scroll down to "Scopes" and add these **User Token Scopes**:
   ```
   channels:read      # View basic information about public channels
   groups:read        # View basic information about private channels  
   im:read           # View basic information about direct messages
   mpim:read         # View basic information about group direct messages
   users:read        # View people in a workspace
   channels:history  # View messages in public channels
   groups:history    # View messages in private channels
   im:history        # View messages in direct messages
   mpim:history      # View messages in group direct messages
   im:write          # Start direct messages with people
   ```

4. **Important**: Do NOT add any Bot Token Scopes for this integration

## Step 3: Configure Heroku Environment Variables

Set the following environment variables in your Heroku app:

```bash
# Slack OAuth credentials
heroku config:set SLACK_CLIENT_ID="your_slack_client_id"
heroku config:set SLACK_CLIENT_SECRET="your_slack_client_secret"

# Optional: Slack signing secret (for webhooks if you add them later)
heroku config:set SLACK_SIGNING_SECRET="your_slack_signing_secret"
```

## Step 4: Test the Integration

1. Deploy your updated code to Heroku
2. Go to your Brydge app
3. Navigate to the Brydges page
4. Click "Connect" on the Slack brydge
5. Complete the OAuth flow
6. Check the sync status

## Troubleshooting

### Common Issues

#### 1. "Invalid redirect URI" error
- Ensure the redirect URI in your Slack app exactly matches: `https://your-app-name.herokuapp.com/api/oauth/slack/callback`
- Check for typos in the URL
- Make sure you're using HTTPS

#### 2. "Missing scope" error
- Verify all required scopes are added in your Slack app
- Make sure you're using **User Token Scopes**, not Bot Token Scopes
- Reinstall the app to your workspace after adding scopes

#### 3. "No conversations found" warning
- Check if your Slack token has access to channels
- Verify the user has joined some channels
- Check if the workspace has any public channels

#### 4. Sync shows as "syncing" but no documents appear
- Check the Heroku logs: `heroku logs --tail --app your-app-name`
- Look for Slack API errors in the logs
- Verify the access token is valid and not expired

#### 5. "Invalid authentication token" error
- The user needs to reconnect their Slack account
- The token may have expired or been revoked
- Check if the user has the necessary permissions in Slack

### Debugging Steps

1. **Check Heroku logs**:
   ```bash
   heroku logs --tail --app your-app-name
   ```

2. **Verify environment variables**:
   ```bash
   heroku config --app your-app-name
   ```

3. **Test Slack API directly**:
   - Use the Slack API tester: https://api.slack.com/methods/conversations.list/test
   - Use your access token to test the API

4. **Check database for brydges**:
   ```bash
   heroku run "cd backend && python -c \"
   from app.db.database import SessionLocal
   from app.models.brydge import Brydge
   db = SessionLocal()
   slack_brydges = db.query(Brydge).filter(Brydge.brydge_type == 'slack').all()
   for brydge in slack_brydges:
       print(f'Brydge ID: {brydge.id}, Status: {brydge.sync_status}, Error: {brydge.sync_error}')
   db.close()
   \""
   ```

## Security Considerations

1. **Token Storage**: Access tokens are stored encrypted in the database
2. **Scope Limitation**: Only request the minimum required scopes
3. **Token Refresh**: Implement token refresh if needed for long-term access
4. **User Consent**: Ensure users understand what data will be accessed

## Production Checklist

- [ ] Slack app created and configured
- [ ] All required scopes added
- [ ] Redirect URI set correctly
- [ ] Heroku environment variables set
- [ ] App deployed to Heroku
- [ ] OAuth flow tested
- [ ] Sync functionality verified
- [ ] Error handling tested
- [ ] Logs monitored for issues

## Support

If you encounter issues not covered in this guide:

1. Check the Heroku logs for detailed error messages
2. Verify your Slack app configuration matches this guide
3. Test the Slack API directly with your access token
4. Ensure your Heroku app has the latest code deployed
