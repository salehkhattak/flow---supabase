#!/bin/bash

# Verify Claude CLI installation
echo "Verifying Claude CLI installation..."

if command -v claude &> /dev/null; then
    echo "✅ Claude CLI is installed"
    claude --version
else
    echo "❌ Claude CLI is not installed or not in PATH"
    exit 1
fi

# Verify Node.js installation
if command -v node &> /dev/null; then
    echo "✅ Node.js is installed"
    node --version
else
    echo "❌ Node.js is not installed"
    exit 1
fi

echo "✅ All dependencies verified successfully"
