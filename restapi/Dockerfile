FROM python:3.12-slim

# Install system dependencies
RUN apt-get update && apt-get install -y \
    build-essential \
    gcc \
    g++ \
    libpq-dev \
    libxml2-dev \
    libxslt-dev \
    libgeos-dev \
    libproj-dev \
    gdal-bin \
    python3-dev \
    curl \
    zlib1g-dev \
    && rm -rf /var/lib/apt/lists/*


# Set workdir
WORKDIR /app

# Copy and install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy project files
COPY . .
RUN chmod +x /app//wait-for-it.sh

# Expose the port FastAPI will run on (default: 8000)
EXPOSE 8001

# Run the FastAPI app with Uvicorn
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8001"]