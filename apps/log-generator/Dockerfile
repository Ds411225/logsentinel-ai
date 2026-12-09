FROM python:3.12-slim
RUN useradd --create-home --uid 10001 app
WORKDIR /app
COPY generator.py .
USER 10001
CMD ["python", "-u", "generator.py"]
