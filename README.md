# Observability Demo — Angular + Flask + OpenTelemetry

Projeto de demonstração de **observabilidade ponta‑a‑ponta**:

- **Front‑end**: Angular (SPA) com instrumentação de **tracing** via OpenTelemetry (OTLP/HTTP).
- **Back‑end**: Flask (Python) com **traces** e **métricas** exportadas.
- **Coletor**: OpenTelemetry Collector atrás de um **proxy NGINX** (resolve CORS e encaminha `/v1/traces` para o Collector).
- **Visualização**: Jaeger (traces), Prometheus (métricas) e Grafana (dashboards/Explore).

A SPA permite ajustar **latência simulada** e **taxa de erro** e possui um botão para **gerar tráfego automático** (várias requisições por segundo), perfeito para demos ao vivo.

---

## Arquitetura (visão rápida)

```
Angular (browser) ── OTLP/HTTP ──> http://localhost:8080/v1/traces
Flask API (http://localhost:5000)
   ├─ /api/quote?delay=<ms>&error_rate=<0..1>
   └─ /metrics   (Prometheus)
NGINX (proxy em :8080) ──> OTel Collector (:4318 interno)
OTel Collector ──> Jaeger (traces)
Prometheus coleta métricas (Collector e Backend)
Grafana consome Prometheus (e Loki se ativado)
```

- O **NGINX** (porta **8080**) faz o _reverse proxy_ para o Collector e **trata CORS** (pré‑flight e resposta), simplificando o front‑end.
- O **Collector** pode usar o *processor* `transform` para definir o `service.name` dos traces do browser (ex.: `angular-frontend`) — deixando o Jaeger organizado.

---

## Pré‑requisitos

- **Docker** e **Docker Compose**
- **Python 3.10+**
- **Node.js 18+** e **npm**

---

## Estrutura do repositório (exemplo)

```
backend/
  app.py
  requirements.txt
frontend/
  package.json
  angular.json
  src/...
docker-compose.yml
otel-collector-config.yaml
nginx.conf
prometheus.yml
grafana/
  datasources/datasource.yml
# (opcional) loki-config.yaml
```

---

## Subindo a stack de observability (Collector/Proxy/Jaeger/Prom/Grafana)

> Execute os comandos no **diretório raiz** do projeto (onde está o `docker-compose.yml`).

```bash
docker compose up -d --force-recreate
```

**Portas & UIs:**
- **Jaeger**: http://localhost:16686
- **Prometheus**: http://localhost:9090
- **Grafana**: http://localhost:3000  (login: `admin` / `admin`)
- **Proxy OTLP** (para enviar traces/métricas): http://localhost:8080

> Dica: Para parar tudo, use `docker compose down`.

---

## Back‑end (Flask)

### 1) Criar e ativar o ambiente virtual

**Windows (PowerShell):**
```powershell
cd backend
py -3 -m venv .venv
.venv\Scripts\activate
```

**Linux/macOS:**
```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
```

### 2) Instalar dependências
```bash
pip install -r requirements.txt
```

### 3) Executar a API
```bash
python app.py
```

A API sobe por padrão em **http://localhost:5000**.

**Endpoints principais:**
- `GET /api/quote?delay=<ms>&error_rate=<0..1>`  
  Retorna JSON com:
  - `quote`: rótulo aleatório de entidade sideral (ex.: “Galaxy Andromeda”, “Star Sun”, “Planet Earth”...)
  - (outros campos do exemplo, como latência simulada, timestamp, etc.)
- `GET /metrics`  
  Exposição de métricas para Prometheus.

O back‑end envia **traces** via OTLP/HTTP para `http://localhost:8080/v1/traces` (proxy → Collector).

---

## Front‑end (Angular)

```bash
cd frontend
npm install
npm start
```

A SPA abre em **http://localhost:4200**.

**Recursos na UI:**
- Ajuste **Latency (ms)** e **Error rate** (0–1) para simular comportamento no back‑end.
- **Get quote**: chamada única para a API.
- **Start auto traffic**: ativa chamadas automáticas (ex.: 1 req/s com 1000 ms; ~5 req/s com 200 ms).

O front‑end envia **traces** via OTLP/HTTP para `http://localhost:8080/v1/traces` (proxy → Collector), o que resolve CORS.

---

## Observando os dados

### Jaeger (traces)
- Acesse http://localhost:16686
- **Service**: selecione `angular-frontend` (definido no Collector) ou o nome configurado para o back‑end (ex.: `flask-backend`).
- **Find Traces** e explore spans (document load, XHR/fetch, etc.).

### Prometheus (métricas)
- Acesse http://localhost:9090 → **Status → Targets**
  - `flask-backend` deve estar **UP** (raspando `http://host.docker.internal:5000/metrics` em Windows/Mac; **Linux** pode ser `172.17.0.1:5000`).
  - `otel-collector` deve estar **UP** (métricas internas do Collector em `:8888`).
- Em **Graph**, experimente:
  - `up`
  - `otelcol_receiver_accepted_spans`
  - `otelcol_exporter_sent_spans`

### Grafana
- Acesse http://localhost:3000 (admin/admin).
- **Explore → Prometheus**
  - `sum(rate(otelcol_receiver_accepted_spans[1m])) by (receiver)`
  - `sum(rate(otelcol_exporter_sent_spans[1m])) by (exporter)`
- Crie um dashboard simples com esses gráficos (spans/s e saúde do pipeline).

---

## Solução de problemas comuns

- **CORS no navegador**: já tratado pelo **NGINX em :8080**. Garanta que o front‑end usa exatamente `http://localhost:8080/v1/traces`.
- **HTTP 502 no `/v1/traces`**: normalmente o Collector não está rodando ou o Compose foi executado de outro diretório. Rode `docker compose ps` e `docker logs otel-collector`.
- **Alvo do Prometheus DOWN (404 em /metric)**: certifique‑se de que a rota é **`/metrics`** no Flask e que o `prometheus.yml` aponta para o host correto (`host.docker.internal:5000` no Windows/Mac).
- **Porta em uso**: ajuste portas no `docker-compose.yml`. Lembre que o front envia para o **proxy 8080** (Nginx), não diretamente para 4318.

---

## Personalizações úteis

- **Service name no Jaeger**: ajuste no `otel-collector-config.yaml` via `transform` (ex.: `angular-frontend` para browser e `flask-backend` para Python).
- **Tráfego automático**: altere o intervalo (ex.: `200` ms ≈ **5 req/s**) para variar volume de spans.
- **Logs (Loki)**: há data source no Grafana; adicione um pipeline de logs no Collector se quiser demonstrar logs também.

---

## Comandos rápidos

**Subir toda a stack de observability**
```bash
docker compose up -d --force-recreate
```

**Parar e limpar**
```bash
docker compose down
```

**Back‑end — criar venv, ativar e instalar deps (Windows)**
```powershell
cd backend
py -3 -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

**Back‑end — criar venv, ativar e instalar deps (Linux/macOS)**
```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

**Front‑end — instalar e iniciar**
```bash
cd frontend
npm install
npm start
```

---

## Licença

Projeto para fins educacionais/demonstração 🤪.
