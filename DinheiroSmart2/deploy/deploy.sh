#!/bin/bash
set -e

echo "🚀 Starting Dinheiro Smart Production Deployment..."

if [ ! -f .env ]; then
    echo "❌ Error: .env file not found. Copy .env.example to .env and configure it."
    exit 1
fi

source .env

mkdir -p logs backups data ssl

if [ ! -f ssl/cert.pem ] || [ ! -f ssl/key.pem ]; then
    echo "🔐 Generating SSL certificates..."
    openssl req -x509 -newkey rsa:4096 -keyout ssl/key.pem -out ssl/cert.pem -days 365 -nodes \
        -subj "/C=BR/ST=SP/L=SaoPaulo/O=DinheiroSmart/CN=localhost"
fi

echo "🐳 Building Docker containers..."
docker-compose build --no-cache

echo "🚀 Starting services..."
docker-compose up -d

echo "⏳ Waiting for database..."
sleep 30

echo "🗄️ Running database migrations..."
docker-compose exec app python -c "from config.database import init_db; init_db()"

echo "🏥 Checking service health..."
sleep 10

if curl -f http://localhost:8501/_stcore/health > /dev/null 2>&1; then
    echo "✅ Application is healthy"
else
    echo "❌ Application health check failed"
    exit 1
fi

echo "🎉 Deployment completed successfully!"
echo "📊 Application: https://localhost"
echo "📊 Metrics: http://localhost:9090"
echo "📊 Monitoring: http://localhost:3000"