FROM python:3.11-slim
WORKDIR /app
COPY . .
ENV PORT=8080
EXPOSE ${PORT}
CMD ["python3", "serve.py"]
