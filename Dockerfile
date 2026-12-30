FROM python:3.12-slim
WORKDIR /app
COPY . .
EXPOSE 8765
CMD ["python3", "-m", "legacy_harness", "serve", "--port", "8765"]
