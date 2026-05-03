# Togga — Guia de Deploy Produção

> **Modo atual:** beta privado (8 advogadas testers).
> Stripe e Resend não são necessários para o beta — ficam para a fase pública.

## Passo 1: VPS (5 min)

1. Ir a https://www.hetzner.com/cloud
2. Criar conta (email + cartão)
3. Criar servidor:
   - **Localização:** Falkenstein (DE) ou Helsinki (FI)
   - **Imagem:** Ubuntu 24.04
   - **Tipo:** CX32 (4 vCPU, 8GB RAM, 80GB SSD) — ~€7/mês
   - **Networking:** IPv4 público (incluído)
   - **SSH Key:** adicionar a tua chave pública (`cat ~/.ssh/id_ed25519.pub`)
   - SSH key já gerada (ed25519, pedro@togga.pt) ✅
4. Anotar o **IP público** do servidor (ex: `65.108.xxx.xxx`)

## Passo 2: Domínio (5 min)

1. Comprar domínio em https://www.ptisp.pt ou https://www.namecheap.com
   - Sugestões: togga.pt (~€15/ano), togga.com.pt, usetogga.com
2. No painel do registrar, apontar DNS:
   - **A record:** `@` → IP do VPS
   - **A record:** `www` → IP do VPS
3. Alternativamente, usar Cloudflare (grátis) como proxy:
   - Criar conta em https://dash.cloudflare.com
   - Adicionar domínio, apontar nameservers
   - Criar A records para `@` e `www` → IP do VPS
   - SSL mode: **Full (Strict)**

## Passo 3: Stripe — _PULAR (beta privado)_

Em beta privado as subscrições estão bloqueadas (`BETA_MODE=true`). Saltar este passo.

Quando avançares para fase pública:

1. Criar conta em https://dashboard.stripe.com/register
2. No Dashboard (em **test mode** para começar):
   - Products → Add Product:
     - Nome: **Togga Pro**
     - Preço 1: **€2.00/mês** (recurring, monthly) → anotar `price_xxx`
     - Preço 2: **€20.00/ano** (recurring, yearly) → anotar `price_xxx`
3. Developers → API Keys → anotar:
   - **Secret key:** `sk_test_xxx`
4. Developers → Webhooks → Add Endpoint:
   - URL: `https://TEUDOMINIO/payments/webhook`
   - Events: `checkout.session.completed`, `invoice.paid`, `invoice.payment_failed`, `customer.subscription.deleted`
   - Anotar **Webhook signing secret:** `whsec_xxx`
5. Definir `BETA_MODE=false` no `.env` e reiniciar o stack

## Passo 4: Resend — _PULAR (beta privado)_

Em beta privado o reset de password e os alertas de email não são necessários (8 testers, contacto direto WhatsApp). Saltar este passo.

Quando avançares para fase pública:

1. Criar conta em https://resend.com (grátis até 3000 emails/mês)
2. Settings → API Keys → Create API Key → anotar `re_xxx`
3. Domains → Add Domain → verificar DNS do teu domínio (adicionar os records que o Resend pedir)

## Passo 5: Configurar o VPS (15 min)

Ligar ao servidor via SSH:
```bash
ssh root@IP_DO_VPS
```

Instalar Docker:
```bash
curl -fsSL https://get.docker.com | sh
```

Clonar o repo:
```bash
cd /opt
git clone https://github.com/pedrovleite/togga.git
cd togga
```

Criar o `.env` de produção:
```bash
cp .env.example .env
nano .env
```

Preencher com os valores reais (versão **beta privado**):
```env
POSTGRES_DB=togga
POSTGRES_USER=postgres
POSTGRES_PASSWORD=<PASSWORD_FORTE_ALEATORIA>
DATABASE_URL=postgresql://postgres:<MESMA_PASSWORD>@db:5432/togga

MEILI_MASTER_KEY=<CHAVE_ALEATORIA_32_CHARS>
MEILISEARCH_URL=http://meilisearch:7700

REDIS_URL=redis://redis:6379

# Stripe — vazio em beta (BETA_MODE=true bloqueia checkout)
STRIPE_SECRET_KEY=
STRIPE_WEBHOOK_SECRET=
STRIPE_PRICE_MENSAL=
STRIPE_PRICE_ANUAL=

# Resend — vazio em beta (sem reset password / alertas)
RESEND_API_KEY=
EMAIL_FROM=alertas@togga.pt

FRONTEND_URL=https://togga.pt
ENVIRONMENT=production

# Beta privado: bloqueia /auth/register e /payments/checkout
# Admins continuam a poder criar contas via /admin
BETA_MODE=true
```

Para gerar passwords/chaves aleatórias:
```bash
openssl rand -base64 32
```

## Passo 6: Deploy (5 min)

```bash
chmod +x scripts/init-production.sh
./scripts/init-production.sh
```

Isto vai:
1. Levantar PostgreSQL, Meilisearch, Redis
2. Levantar API + Frontend + nginx
3. Fazer scrape inicial de 100 acórdãos (STJ)
4. Indexar no Meilisearch

Verificar que está tudo a correr:
```bash
docker compose -f docker-compose.prod.yml ps
```

Testar no browser: `http://IP_DO_VPS` (sem HTTPS por agora)

## Passo 7: HTTPS com Certbot (5 min)

No VPS, instalar certbot:
```bash
apt install -y certbot
certbot certonly --standalone -d teudominio.pt -d www.teudominio.pt
```

Copiar certificados para o nginx:
```bash
mkdir -p /opt/togga/nginx/certs
cp /etc/letsencrypt/live/teudominio.pt/fullchain.pem /opt/togga/nginx/certs/
cp /etc/letsencrypt/live/teudominio.pt/privkey.pem /opt/togga/nginx/certs/
```

Editar `nginx/nginx.conf` — descomentar o bloco HTTPS e adicionar:
```nginx
server {
    listen 443 ssl;
    server_name teudominio.pt www.teudominio.pt;

    ssl_certificate /etc/nginx/certs/fullchain.pem;
    ssl_certificate_key /etc/nginx/certs/privkey.pem;

    # ... (copiar location blocks do server :80)
}
```

Reiniciar nginx:
```bash
docker compose -f docker-compose.prod.yml restart nginx
```

Renovação automática do certificado (crontab):
```bash
crontab -e
# Adicionar:
0 3 1 * * certbot renew --quiet && cp /etc/letsencrypt/live/teudominio.pt/*.pem /opt/togga/nginx/certs/ && docker compose -f /opt/togga/docker-compose.prod.yml restart nginx
```

## Passo 8: Criar conta admin + contas tester (beta)

> Como `BETA_MODE=true` bloqueia `/auth/register`, o admin tem de ser criado via SQL direto e a partir daí ele cria as outras contas no painel `/admin`.

**8.1. Criar a conta admin diretamente na DB**

Gerar hash bcrypt da password (no VPS, dentro do container API):
```bash
docker compose -f docker-compose.prod.yml exec api python -c \
  "from services.auth_service import hash_password; print(hash_password('PASSWORD_FORTE'))"
```

Inserir o utilizador admin:
```bash
docker compose -f docker-compose.prod.yml exec db psql -U postgres -d togga -c \
  "INSERT INTO utilizadores (email, nome, password_hash, plano, is_admin) VALUES ('togga.law@gmail.com', 'Togga', '<HASH_DO_COMANDO_ANTERIOR>', 'pro', true);"
```

**8.2. Criar as 8 contas tester via /admin**

1. Aceder a `https://togga.pt/auth/login` e entrar com `togga.law@gmail.com`
2. Clicar no badge **ADMIN** no header → `/admin`
3. **+ Criar utilizador** para cada uma das 8 advogadas:
   - Email + nome + password (anotar para enviar)
   - **Plano:** `pro`
   - **Ativo até:** data ~6 meses no futuro
   - is_admin: false
4. Enviar credenciais por WhatsApp

**8.3. Reset de password**
Se uma tester perder a password, no `/admin` → Editar → preencher "Nova password".

## Passo 9: Scrape completo em background

```bash
cd /opt/togga
docker compose -f docker-compose.prod.yml --profile crawl run -d crawler \
  python -m scripts.crawl_all
```

Monitorizar progresso:
```bash
docker compose -f docker-compose.prod.yml exec db \
  psql -U postgres -d togga -c "SELECT COUNT(*) FROM acordaos;"
```

Re-indexar Meilisearch periodicamente (adicionar ao crontab):
```bash
crontab -e
# Adicionar:
0 */4 * * * cd /opt/togga && docker compose -f docker-compose.prod.yml --profile crawl run --rm crawler python -m scripts.index_meilisearch --full
```

## Passo 10: Daily update (crontab)

```bash
crontab -e
# Adicionar:
0 6 * * * cd /opt/togga && docker compose -f docker-compose.prod.yml --profile crawl run --rm crawler python -m scripts.daily_update
```

## Resumo de custos (beta privado)

| Serviço | Custo |
|---------|-------|
| Hetzner CX32 | ~€7/mês |
| Domínio .pt | ~€15/ano (~€1.25/mês) |
| Cloudflare | Grátis |
| **Total fixo (beta)** | **~€8.25/mês** |

Quando passar a fase pública, somar:
- Stripe: 1.4% + €0.25 por transação
- Resend: grátis até 3000 emails/mês

## Estado atual

- [x] SSH key gerada (ed25519, pedro@togga.pt)
- [x] Código 100% production-ready
- [x] Epic 9 (painel admin) completo — gestão de utilizadores via UI
- [x] Modo beta (`BETA_MODE=true` bloqueia registo e checkout)
- [x] Docker compose prod configurado
- [x] Guia de deploy atualizado para beta privado
- [ ] **Verificar questão legal KPMG** ⚠️ — em standby até confirmação

## Checklist de deploy beta privado (8 testers)

- [ ] Criar conta Hetzner + VPS (CX32, Ubuntu 24.04, ~€7/mês)
- [ ] Comprar domínio (togga.pt)
- [ ] Configurar DNS (A records → IP do VPS)
- [ ] SSH para o VPS e instalar Docker
- [ ] Clonar repo + configurar `.env` (com `BETA_MODE=true`, sem chaves Stripe/Resend)
- [ ] Executar `init-production.sh`
- [ ] Configurar HTTPS com Certbot
- [ ] Criar conta admin (`togga.law@gmail.com`) via SQL
- [ ] Criar 8 contas Pro via `/admin` (passo 8.2)
- [ ] Enviar credenciais às advogadas por WhatsApp
- [ ] Crontab: daily update + re-index Meili + certbot renew

## Checklist de transição beta → público (depois)

- [ ] Criar conta Stripe + produtos (€2/mês, €20/ano) + webhook
- [ ] Criar conta Resend + verificar domínio
- [ ] Atualizar `.env`: chaves Stripe + Resend + `BETA_MODE=false`
- [ ] Reiniciar stack
- [ ] Configurar Stripe webhook para o domínio real
- [ ] Testar registo público, pagamento end-to-end (test mode)
- [ ] Mudar Stripe test mode → live mode
