# AI Revision Platform Startup Script
# This script helps manage the Docker environment for the AI Revision Platform

param (
    [string]$action = "help",
    [switch]$migrations = $false
)

function Show-Help {
    Write-Host "AI Revision Platform Startup Script" -ForegroundColor Cyan
    Write-Host "=================================" -ForegroundColor Cyan
    Write-Host ""
    Write-Host "Usage: .\start.ps1 [action] [-migrations]" -ForegroundColor Yellow
    Write-Host ""
    Write-Host "Actions:" -ForegroundColor Green
    Write-Host "  start       - Start all Docker containers"
    Write-Host "  stop        - Stop all Docker containers"
    Write-Host "  restart     - Restart all Docker containers"
    Write-Host "  status      - Show status of Docker containers"
    Write-Host "  logs        - Show logs from Docker containers"
    Write-Host "  migrate     - Apply database migrations"
    Write-Host "  build       - Rebuild Docker containers"
    Write-Host "  clean       - Remove all Docker containers and volumes"
    Write-Host "  help        - Show this help message"
    Write-Host ""
    Write-Host "Options:" -ForegroundColor Green
    Write-Host "  -migrations - Apply migrations after starting containers"
    Write-Host ""
    Write-Host "Examples:" -ForegroundColor Yellow
    Write-Host "  .\start.ps1 start -migrations  # Start containers and apply migrations"
    Write-Host "  .\start.ps1 logs               # Show container logs"
    Write-Host ""
}

function Start-Containers {
    Write-Host "Starting Docker containers..." -ForegroundColor Cyan
    docker-compose up -d
    
    if ($LASTEXITCODE -ne 0) {
        Write-Host "Failed to start Docker containers." -ForegroundColor Red
        exit 1
    }
    
    Write-Host "Docker containers started successfully." -ForegroundColor Green
    
    if ($migrations) {
        Apply-Migrations
    }
}

function Stop-Containers {
    Write-Host "Stopping Docker containers..." -ForegroundColor Cyan
    docker-compose down
    
    if ($LASTEXITCODE -ne 0) {
        Write-Host "Failed to stop Docker containers." -ForegroundColor Red
        exit 1
    }
    
    Write-Host "Docker containers stopped successfully." -ForegroundColor Green
}

function Show-Status {
    Write-Host "Docker container status:" -ForegroundColor Cyan
    docker-compose ps
}

function Show-Logs {
    Write-Host "Docker container logs:" -ForegroundColor Cyan
    docker-compose logs
}

function Apply-Migrations {
    Write-Host "Applying database migrations..." -ForegroundColor Cyan
    
    # Wait for the database to be ready
    Write-Host "Waiting for database to be ready..." -ForegroundColor Yellow
    Start-Sleep -Seconds 5
    
    # Run the migration script inside the backend container
    docker-compose exec backend python migrations/apply_user_role_migration.py
    
    if ($LASTEXITCODE -ne 0) {
        Write-Host "Failed to apply migrations." -ForegroundColor Red
    } else {
        Write-Host "Migrations applied successfully." -ForegroundColor Green
    }
}

function Rebuild-Containers {
    Write-Host "Rebuilding Docker containers..." -ForegroundColor Cyan
    docker-compose build --no-cache
    
    if ($LASTEXITCODE -ne 0) {
        Write-Host "Failed to rebuild Docker containers." -ForegroundColor Red
        exit 1
    }
    
    Write-Host "Docker containers rebuilt successfully." -ForegroundColor Green
    Start-Containers
}

function Clean-Environment {
    Write-Host "Cleaning Docker environment..." -ForegroundColor Cyan
    docker-compose down -v
    
    if ($LASTEXITCODE -ne 0) {
        Write-Host "Failed to clean Docker environment." -ForegroundColor Red
        exit 1
    }
    
    Write-Host "Docker environment cleaned successfully." -ForegroundColor Green
}

# Main script execution
switch ($action) {
    "start" {
        Start-Containers
    }
    "stop" {
        Stop-Containers
    }
    "restart" {
        Stop-Containers
        Start-Containers
    }
    "status" {
        Show-Status
    }
    "logs" {
        Show-Logs
    }
    "migrate" {
        Apply-Migrations
    }
    "build" {
        Rebuild-Containers
    }
    "clean" {
        Clean-Environment
    }
    default {
        Show-Help
    }
}
