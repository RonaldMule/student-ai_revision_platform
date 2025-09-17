# Stage 1: Build stage with dependencies
FROM python:3.11-slim as builder

# Create and activate virtual environment
ENV VIRTUAL_ENV=/opt/venv
RUN python3 -m venv $VIRTUAL_ENV
ENV PATH="$VIRTUAL_ENV/bin:$PATH"

# Install dependencies into the virtual environment
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Stage 2: Final stage
FROM python:3.11-slim

# Create a non-root user
RUN useradd -m myuser
WORKDIR /home/myuser/app

# Copy virtual environment from builder stage
COPY --chown=myuser:myuser --from=builder /opt/venv /opt/venv

# Copy application code
COPY --chown=myuser:myuser . .

# Set path to use venv
ENV VIRTUAL_ENV=/opt/venv
ENV PATH="$VIRTUAL_ENV/bin:$PATH"

# Create uploads directory
RUN mkdir -p /home/myuser/app/uploads

# Switch to the non-root user
USER myuser

# Expose the port the app runs on
EXPOSE 8000

# Command to run the application
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
