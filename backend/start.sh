#!/bin/bash

echo "--- Startup Script Started ---"

# Run database migrations and log output/errors
echo "Running database migrations..."
alembic upgrade head >> /app/startup.log 2>&1
MIGRATION_STATUS=$?

if [ $MIGRATION_STATUS -ne 0 ]; then
    echo "!!! Alembic migration failed with status $MIGRATION_STATUS. Check startup.log for details. !!!"
    # Keep the container running for debugging
    tail -f /dev/null
else
    echo "--- Migrations successful ---"
    # Start the application
    echo "Starting application..."
    exec uvicorn app.main:app --host 0.0.0.0 --port 8000
fi
