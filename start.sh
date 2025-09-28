#!/bin/bash
set -e

# Load .env file if it exists
if [ -f .env ]; then
  export $(grep -v '^#' .env | xargs)
fi

# Default environment variables
USE_PSQL=${USE_PSQL:-false}
POSTGRES_DATABASE_URL=${POSTGRES_DATABASE_URL:-sqlite+aiosqlite:///./behemoth_events.db}
SQL_DATABASE_URL=${DATABASE_URL:-sqlite+aiosqlite:///./behemoth_events.db}
DB_HOST=${DB_HOST:-localhost}
DB_USER=${DB_USER:-behemoth}
DB_PASSWORD=${DB_PASSWORD:-behemoth1234}
DB_PORT=${DB_PORT:-5432}
DB_NAME=${DB_NAME:-behemoth_db}
PORT=${PORT:-3000}

echo "USE_PSQL=$USE_PSQL"
echo "POSTGRES_DATABASE_URL=$POSTGRES_DATABASE_URL"
echo "DATABASE_URL=$SQL_DATABASE_URL"
echo "DB_HOST=$DB_HOST"
echo "DB_USER=$DB_USER"
echo "DB_PASSWORD=$DB_PASSWORD"
echo "DB_PORT=$DB_PORT"
echo "DB_NAME=$DB_NAME"
echo "PORT=$PORT"

echo "Starting application with USE_PSQL=$USE_PSQL"

if [ "$USE_PSQL" = "true" ] && [ "$USE_SQL" = "true" ]; then
    echo "❌ ERROR: Both USE_PSQL and USE_SQL are set to true. Please choose only one."
    exit 1

elif [ "$USE_PSQL" = "true" ]; then
    echo "Using PostgreSQL database..."

    # Construct the PostgreSQL database URL
    export DATABASE_URL="postgresql+asyncpg://$DB_USER:$DB_PASSWORD@$DB_HOST:$DB_PORT/$DB_NAME"

    echo "Waiting for PostgreSQL to be ready on $DB_HOST:$DB_PORT..."
    until pg_isready -h "$DB_HOST" -p "$DB_PORT" -U postgres; do
        echo "Waiting for PostgreSQL..."
        sleep 2
    done
    echo "PostgreSQL is ready!"

    # Ensure role exists
    echo "Ensuring role $DB_USER exists..."
    psql -h "$DB_HOST" -p "$DB_PORT" -U postgres -tc "SELECT 1 FROM pg_roles WHERE rolname='$DB_USER'" | grep -q 1 \
        || psql -h "$DB_HOST" -p "$DB_PORT" -U postgres -c "CREATE ROLE $DB_USER WITH LOGIN PASSWORD '$DB_PASSWORD'"

    # Ensure database exists, owned by $DB_USER
    echo "Ensuring database $DB_NAME exists..."
    psql -h "$DB_HOST" -p "$DB_PORT" -U postgres -tc "SELECT 1 FROM pg_database WHERE datname = '$DB_NAME'" | grep -q 1 \
        || createdb -h "$DB_HOST" -p "$DB_PORT" -U postgres -O "$DB_USER" "$DB_NAME"
else
    echo "Using SQLite database..."
    export DATABASE_URL=$SQL_DATABASE_URL
fi

echo "Database URL: $DATABASE_URL"

# Run Alembic migrations
echo "Running database migrations..."
uv run alembic upgrade head

# Create admin user
echo "Creating admin user..."
uv run python create_admin.py

# Start the FastAPI application
echo "Starting FastAPI server on port $PORT..."
uv run fastapi run --port "$PORT"
