#!/bin/bash

# GitHub OAuth Test Examples
# Make sure your backend is running on http://localhost:8000

echo "🔧 GitHub OAuth Test Examples"
echo "=============================="

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo -e "${YELLOW}Prerequisites:${NC}"
echo "1. Backend running on http://localhost:8000"
echo "2. You have a valid JWT token from /api/auth/token"
echo "3. GitHub OAuth app configured with correct callback URL"
echo ""

# Replace with your actual JWT token
JWT_TOKEN="your_jwt_token_here"

echo -e "${YELLOW}1. Check OAuth Status${NC}"
echo "curl -H \"Authorization: Bearer $JWT_TOKEN\" \\"
echo "     http://localhost:8000/api/oauth/status"
echo ""

echo -e "${YELLOW}2. Initiate GitHub OAuth${NC}"
echo "curl -H \"Authorization: Bearer $JWT_TOKEN\" \\"
echo "     http://localhost:8000/api/oauth/github/authorize"
echo ""

echo -e "${YELLOW}3. Disconnect GitHub (if connected)${NC}"
echo "curl -X DELETE \\"
echo "     -H \"Authorization: Bearer $JWT_TOKEN\" \\"
echo "     http://localhost:8000/api/oauth/github/disconnect"
echo ""

echo -e "${YELLOW}4. Test with actual token (replace YOUR_TOKEN):${NC}"
echo ""
echo "# Get OAuth status"
echo "curl -H \"Authorization: Bearer YOUR_TOKEN\" \\"
echo "     http://localhost:8000/api/oauth/status"
echo ""
echo "# Start OAuth flow"
echo "curl -H \"Authorization: Bearer YOUR_TOKEN\" \\"
echo "     http://localhost:8000/api/oauth/github/authorize"
echo ""

echo -e "${GREEN}Expected Response from /api/oauth/github/authorize:${NC}"
echo "{"
echo "  \"authorization_url\": \"https://github.com/login/oauth/authorize?client_id=...&redirect_uri=...&scope=repo,read:user,user:email&state=...\""
echo "}"
echo ""

echo -e "${YELLOW}5. Manual OAuth Flow Test:${NC}"
echo ""
echo "# Step 1: Get authorization URL"
echo "AUTH_URL=\$(curl -s -H \"Authorization: Bearer YOUR_TOKEN\" \\"
echo "                   http://localhost:8000/api/oauth/github/authorize | \\"
echo "                   jq -r '.authorization_url')"
echo ""
echo "# Step 2: Open the URL in browser"
echo "echo \"Open this URL in your browser: \$AUTH_URL\""
echo ""
echo "# Step 3: After authorization, GitHub will redirect to:"
echo "# http://localhost:8000/api/oauth/github/callback?code=...&state=..."
echo ""

echo -e "${YELLOW}6. Check Brydge Status:${NC}"
echo "curl -H \"Authorization: Bearer YOUR_TOKEN\" \\"
echo "     http://localhost:8000/api/brydges/"
echo ""

echo -e "${RED}Note:${NC} Replace YOUR_TOKEN with your actual JWT token from /api/auth/token"
