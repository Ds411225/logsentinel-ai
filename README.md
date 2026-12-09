# 🛡️ LogSentinel AI

**Plataforma de AIOps para logs de infraestrutura** na AWS com Red Hat OpenShift: coleta, processa e analisa logs em tempo real, e usa IA para detectar anomalias e explicar o incidente em português.

![Arquitetura do LogSentinel AI](docs/arquitetura.png)

> 🚧 **Projeto em construção.** A demo local (Docker Compose) e o serviço de IA já funcionam. A implantação no OpenShift (ROSA) está sendo validada etapa por etapa; o progresso fica no [roadmap](#-roadmap).

---

## 🎯 O problema

Num incidente, o difícil não é a falta de logs, é o excesso: milhares de linhas por segundo, alertas demais e pouco contexto. O LogSentinel AI agrega os logs por serviço, aprende o comportamento normal de cada um e avisa quando algo foge do padrão, já dizendo **o que mudou** e **o próximo passo**.

## 🏗️ Arquitetura

```
Apps (pods) ──► Fluent Bit ──► Kafka (Strimzi) ──► Logstash ──► Elasticsearch ──► Kibana
                                                                     │
                                                                     ▼
                                              Serviço de IA (Python + FastAPI)
                                              • IsolationForest por serviço
                                              • Resumo do incidente por LLM (opcional)
                                                                     │ /metrics
                                                                     ▼
                                              Prometheus ──► Grafana / Alertmanager ──► Slack
```

| Camada | Tecnologias |
|---|---|
| Infraestrutura | AWS (VPC multi-AZ, S3, IAM, KMS), Red Hat OpenShift **ROSA HCP**, **Terraform** |
| Pipeline de logs | **Fluent Bit**, **Apache Kafka** (Strimzi, KRaft), **Logstash**, **Elasticsearch + Kibana** (ECK) |
| IA / AIOps | Python, **scikit-learn** (IsolationForest), FastAPI, LLM compatível com a API da OpenAI |
| Observabilidade | **Prometheus**, **Grafana**, Alertmanager |
| Entrega | **GitHub Actions**, **Trivy**, GHCR, **Helm**, **ArgoCD** (OpenShift GitOps) |
| Segurança | RBAC, Network Policies, containers non-root, secrets gerenciados pelo cluster |

## 🧠 Como a IA funciona

1. A cada 30 s o serviço consulta o Elasticsearch e agrega a última janela de 60 s **por serviço**: volume de logs, taxa de erro e latência p95.
2. Cada serviço tem seu próprio histórico. Um **IsolationForest** treinado nesse histórico marca janelas fora do padrão; um **z-score** explica quais métricas desviaram (e cobre desvios extremos fora da faixa já vista).
3. Para cada anomalia é gerado um **resumo em português** com o erro mais frequente e o próximo passo. Com `LLM_API_URL` e `LLM_API_KEY` definidos, o resumo vem de uma LLM; sem eles, um resumo por regras garante que a demo funcione sem chave nenhuma.
4. As métricas (`logsentinel_anomaly_score`, `logsentinel_error_rate`, `logsentinel_p95_latency_ms`…) vão para o Prometheus, que dispara os alertas.

Código: [`services/ai-anomaly/app/detector.py`](services/ai-anomaly/app/detector.py) · testes em [`services/ai-anomaly/tests`](services/ai-anomaly/tests).

## 🚀 Rodando a demo local

Pré-requisitos: Docker com ~6 GB de RAM livres.

```bash
git clone https://github.com/Ds411225/logsentinel-ai.git
cd logsentinel-ai
make up            # ou: docker compose up -d --build
```

| Serviço | Endereço |
|---|---|
| Grafana (dashboard "LogSentinel AI - Visão geral") | http://localhost:3000 |
| Kibana (exploração dos logs) | http://localhost:5601 |
| Prometheus | http://localhost:9090 |
| API de anomalias | http://localhost:8000/anomalies |

O `log-generator` simula 4 microsserviços e, **a cada 5 minutos, injeta um incidente** de 60 s em um deles (erros 5xx, timeouts e latência alta). Espere alguns minutos para o detector formar o histórico e veja a anomalia aparecer:

```bash
make anomalies
```

Para usar uma LLM no resumo: `export LLM_API_URL=https://api.openai.com/v1/chat/completions LLM_API_KEY=...` antes do `make up`.

## ☁️ Implantação na AWS + OpenShift

> ⚠️ O ROSA gera custo por hora. Suba, grave a demo e destrua com `terraform destroy`.

```bash
# 1. Infraestrutura (VPC + cluster ROSA HCP + bucket de snapshots)
export RHCS_TOKEN=<token do console.redhat.com/openshift/token>
cd infra/terraform && cp terraform.tfvars.example terraform.tfvars
terraform init && terraform apply

# 2. Operadores (OperatorHub): Streams for Apache Kafka (Strimzi), ECK e OpenShift GitOps

# 3. GitOps: o ArgoCD aplica tudo de deploy/openshift e o chart do serviço de IA
oc apply -f deploy/argocd/app-of-apps.yaml

# 4. Fluent Bit (DaemonSet)
helm repo add fluent https://fluent.github.io/helm-charts
oc adm policy add-scc-to-user privileged -z fluent-bit -n logsentinel
helm install fluent-bit fluent/fluent-bit -n logsentinel -f deploy/openshift/logging/fluent-bit-values.yaml
```

## 📁 Estrutura

```
apps/log-generator/        gerador de logs com injeção de falhas (chaos)
services/ai-anomaly/       serviço de IA (FastAPI, IsolationForest, resumo por LLM) + testes
config/                    Fluent Bit, Logstash, Prometheus, Alertmanager e Grafana da demo local
infra/terraform/           VPC, ROSA HCP e S3 na AWS
deploy/openshift/          Kafka (Strimzi), Elasticsearch/Kibana (ECK), Logstash, apps, regras e segurança
deploy/argocd/             app-of-apps do GitOps
charts/ai-anomaly/         Helm chart do serviço de IA
.github/workflows/ci.yml   testes, validação de Terraform/Helm, build, scan com Trivy e push no GHCR
```

## 🗺️ Roadmap

- [x] Arquitetura e infográfico
- [x] Gerador de logs com injeção de falhas
- [x] Serviço de IA com IsolationForest, explicação por z-score e resumo em português
- [x] Demo local com Docker Compose (Kafka, Logstash, Elasticsearch, Kibana, Prometheus, Grafana)
- [x] Terraform da VPC e do cluster ROSA HCP
- [x] Manifests do OpenShift, Helm chart e GitOps com ArgoCD
- [x] CI com testes, Trivy e publicação de imagens
- [ ] Validar a implantação completa no ROSA e publicar o vídeo da demo
- [ ] OpenTelemetry Collector e traces com Jaeger
- [ ] Previsão de carga com Prophet
- [ ] Painel de FinOps (custo por namespace)
- [ ] Políticas com Kyverno e secrets no Vault

## 👨‍💻 Autor

**Dionatan da Silva Mello**, SRE · DevOps Engineer · Cloud
[LinkedIn](https://www.linkedin.com/in/dionatan-smello-217575383/) · [GitHub](https://github.com/Ds411225)

Licença [MIT](LICENSE).
