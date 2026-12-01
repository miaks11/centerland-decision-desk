FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 HOST=0.0.0.0 PORT=10000
WORKDIR /app
COPY requirements-web.txt .
RUN pip install --no-cache-dir -r requirements-web.txt \
    && useradd --system --no-create-home centerland
COPY . .
USER centerland
EXPOSE 10000
CMD ["python", "serve.py"]
