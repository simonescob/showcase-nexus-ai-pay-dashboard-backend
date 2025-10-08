#!/bin/bash

# Setup script for ProdDash Backend API

echo "Setting up ProdDash Backend API..."

# Create .env file from example
if [ ! -f .env ]; then
    cp .env.example .env
    echo "Created .env file from example"
    echo "Please update .env with your specific configuration before proceeding"
else
    echo ".env file already exists"
fi

# Build and start Docker containers
echo "Building and starting Docker containers..."
docker-compose up --build -d

# Wait for database to be ready
echo "Waiting for database to be ready..."
sleep 10

# Run database migrations
echo "Running database migrations..."
docker-compose exec api alembic upgrade head

echo "Setup complete!"
echo "The API is available at: http://localhost:8000"
echo "API Documentation: http://localhost:8000/docs"
echo ""
echo "To stop the services: docker-compose down"
echo "To view logs: docker-compose logs -f api"