FROM python:3.13-slim

WORKDIR /app

COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

WORKDIR /app/backend

CMD ["sh", "-c", "exec gunicorn --bind 0.0.0.0:${PORT:-8080} 'app:create_app()'"]
