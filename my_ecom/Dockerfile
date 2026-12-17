# Dockerfile
FROM python:3.11-slim

# Disable pyc files and enable unbuffered mode
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app

# Install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy all project files
COPY . .

# Collect static files for WhiteNoise
RUN SECRET_KEY=build-only-placeholder python manage.py collectstatic --noinput

EXPOSE 8000

# Run with Gunicorn in production
CMD ["gunicorn", "my_ecom.wsgi:application", "--bind", "0.0.0.0:8000", "--workers", "3"]
