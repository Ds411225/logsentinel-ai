FROM python:3.12-slim
# Aplica as correções de segurança do sistema base (o Trivy bloqueia CVEs com correção disponível)
RUN apt-get update && apt-get upgrade -y --no-install-recommends && rm -rf /var/lib/apt/lists/*
RUN useradd --create-home --uid 10001 app
WORKDIR /app
COPY generator.py .
USER 10001
CMD ["python", "-u", "generator.py"]
