# Use the full Python 3.10 image which includes build tools
FROM python:3.10

# Set the working directory in the container
WORKDIR /app

# Copy the requirements file first to leverage Docker cache
# This assumes your requirements.txt is in the 'backend' directory
COPY ./backend/requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy the rest of the backend application source code
COPY ./backend .

# Expose the port the app runs on
EXPOSE 8000

# The command to run when the container starts
# This assumes your main FastAPI file is at backend/app/main.py
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]