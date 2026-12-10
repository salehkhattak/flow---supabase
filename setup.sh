#!/bin/bash

echo "Setting up Brydge..."
echo ""

# Check if Docker is installed
if ! command -v docker &> /dev/null; then
    echo "Docker is not installed. Please install Docker first."
    exit 1
fi

# Check if Docker Compose is installed
if ! command -v docker-compose &> /dev/null; then
    echo "Docker Compose is not installed. Please install Docker Compose first."
    exit 1
fi

# Create .env file if it doesn't exist
if [ ! -f .env ]; then
    echo "Creating .env file from .env.example..."
    cp .env.example .env
    echo ""
    echo "IMPORTANT: Please edit .env and add your OpenAI API key!"
    echo "   Open .env in your editor and set: OPENAI_API_KEY=sk-..."
    echo ""
    read -p "Press Enter after you've added your API key to continue..."
fi

# Check if OPENAI_API_KEY is set in .env
if ! grep -q "OPENAI_API_KEY=sk-" .env; then
    echo ""
    echo "WARNING: OPENAI_API_KEY doesn't appear to be set in .env"
    echo "   The application won't work without a valid OpenAI API key."
    echo ""
    read -p "Do you want to continue anyway? (y/n) " -n 1 -r
    echo ""
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        echo "Setup cancelled. Please add your API key to .env and run this script again."
        exit 1
    fi
fi

# Build containers
echo "Building Docker containers..."
docker-compose build

# Start services
echo "Starting services..."
docker-compose up -d

# Wait for services to be ready
echo "Waiting for services to start..."
sleep 10

# Run database migrations
echo "Running database migrations..."
docker-compose exec -T backend alembic upgrade head

echo ""
echo "Setup complete!"
echo ""
echo "Brydge is now running:"
echo "   Frontend:  http://localhost:8501"
echo "   API:       http://localhost:8000"
echo "   API Docs:  http://localhost:8000/docs"
echo ""
echo "To view logs:"
echo "   docker-compose logs -f"
echo ""
echo "To stop:"
echo "   docker-compose down"
echo ""
echo "Setup successful!"