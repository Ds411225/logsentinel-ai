.PHONY: up down logs test anomalies tf-plan

up:            ## Sobe a demo local completa
	docker compose up -d --build

down:          ## Derruba a demo local
	docker compose down -v

logs:          ## Acompanha os logs do serviço de IA
	docker compose logs -f ai-anomaly

anomalies:     ## Lista as últimas anomalias detectadas
	curl -s localhost:8000/anomalies | python3 -m json.tool

test:          ## Roda os testes do serviço de IA
	cd services/ai-anomaly && pytest -q

tf-plan:       ## Planeja a infraestrutura na AWS
	terraform -chdir=infra/terraform init && terraform -chdir=infra/terraform plan
