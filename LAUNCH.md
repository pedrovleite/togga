# Togga — Checklist de Launch Oficial

Tudo o que precisas de fazer para abrir o Togga ao público depois do beta privado fechado.

> Pré-requisito: app já em produção em `togga.pt` em modo beta (ver `DEPLOY.md`).

---

## 1. Recolher feedback do beta e iterar

- [ ] Compilar feedback das 8 advogadas (WhatsApp → notas)
- [ ] Priorizar bugs e melhorias bloqueantes para o launch
- [ ] Implementar e testar
- [ ] Fechar feedback antes de avançar para o passo 2

---

## 2. Stripe

> ⚠️ **Antes de ativar:** atualizar CSP em `nginx/nginx.conf` para incluir Stripe:
> - `script-src` adicionar `https://js.stripe.com`
> - `frame-src 'self' https://js.stripe.com` (nova diretiva)
> - `connect-src` adicionar `https://api.stripe.com`
> Sem isto o Checkout fica bloqueado pelo browser.

- [ ] Criar conta em https://dashboard.stripe.com/register
- [ ] **Test mode** primeiro:
  - Products → Add Product **Togga Pro**
  - Preço mensal: **€2.00/mês recurring** → anotar `price_xxx`
  - Preço anual: **€20.00/ano recurring** → anotar `price_xxx`
- [ ] Developers → API Keys → anotar `sk_test_xxx`
- [ ] Developers → Webhooks → Add Endpoint:
  - URL: `https://togga.pt/payments/webhook`
  - Eventos: `checkout.session.completed`, `invoice.paid`, `invoice.payment_failed`, `customer.subscription.deleted`
  - Anotar `whsec_xxx`
- [ ] Atualizar `.env` no VPS com as 4 chaves Stripe
- [ ] Reiniciar stack: `docker compose -f docker-compose.prod.yml restart api`
- [ ] **Testar end-to-end com cartão de teste Stripe** (4242 4242 4242 4242):
  - Registar conta nova → upgrade para Pro mensal → confirmar `plano=pro` na DB
  - Cancelar subscrição → confirmar `cancel_at_period_end=true`
  - Testar webhook (Stripe CLI ou via dashboard)
- [ ] **Live mode:** ativar conta no Stripe (verificação de identidade), gerar `sk_live_xxx` e `whsec_live_xxx`
- [ ] Atualizar `.env` com chaves live + reiniciar

---

## 3. Resend (emails transacionais)

- [ ] Criar conta em https://resend.com (grátis até 3000 emails/mês)
- [ ] Settings → API Keys → criar `re_xxx`
- [ ] Domains → Add `togga.pt` → adicionar records DNS pedidos (SPF, DKIM, DMARC)
- [ ] Aguardar verificação (~10 min)
- [ ] Atualizar `.env`: `RESEND_API_KEY=re_xxx` e `EMAIL_FROM=alertas@togga.pt`
- [ ] Reiniciar stack
- [ ] Testar `/auth/forgot-password` end-to-end (deve chegar email)

---

## 4. Desligar modo beta

- [ ] Editar `.env` no VPS: `BETA_MODE=false`
- [ ] `docker compose -f docker-compose.prod.yml restart api frontend`
- [ ] Confirmar:
  - `/auth/register` deixa de mostrar "Beta privado" e permite criar contas
  - Footer volta a mostrar link "Pro"
  - `/pro` mostra a página de checkout
  - `POST /payments/checkout` deixa de devolver 503

---

## 5. Backup do Postgres

> Não é bloqueante para o beta mas **é bloqueante para o launch público**.

- [ ] Criar `/opt/togga/scripts/backup.sh`:
  ```bash
  #!/bin/bash
  set -e
  BACKUP_DIR=/var/backups/togga
  mkdir -p $BACKUP_DIR
  STAMP=$(date +%Y%m%d_%H%M)
  docker compose -f /opt/togga/docker-compose.prod.yml exec -T db \
    pg_dump -U postgres togga | gzip > $BACKUP_DIR/togga_$STAMP.sql.gz
  # Retenção: últimos 7 dias
  find $BACKUP_DIR -name 'togga_*.sql.gz' -mtime +7 -delete
  ```
- [ ] `chmod +x` + crontab diário às 4h:
  ```
  0 4 * * * /opt/togga/scripts/backup.sh
  ```
- [ ] (Opcional mas recomendado) sincronizar `/var/backups/togga/` para storage externo (Hetzner Storage Box, S3, etc.)

---

## 6. RGPD / Legal

- [ ] Página de **Política de Privacidade** publicada em `/privacidade`
- [ ] Página de **Termos de Utilização** publicada em `/termos`
- [ ] Checkbox de aceitação dos termos no `/auth/register`
- [ ] Confirmar com Mariana (advogada) o conteúdo dos documentos
- [ ] Endpoint para o utilizador exportar / apagar os seus dados (direito ao esquecimento)

---

## 7. Verificar limites

- [ ] Confirmar rate limit free (3 pesquisas/dia) é o que queres no launch — talvez subir para 10 ou outro valor
- [ ] Verificar capacidade do VPS (CX32) com >50 utilizadores ativos; considerar upgrade

---

## 8. Comunicação do launch

- [ ] Anúncio (LinkedIn, redes sociais, email para a base de testers)
- [ ] Atualizar página inicial (remover "beta")
- [ ] Press release (opcional — bom para SEO se interessar)

---

## Variáveis de ambiente — diff beta vs. launch

| Variável | Beta | Launch |
|---|---|---|
| `BETA_MODE` | `true` | `false` |
| `STRIPE_SECRET_KEY` | vazio | `sk_live_xxx` |
| `STRIPE_WEBHOOK_SECRET` | vazio | `whsec_xxx` |
| `STRIPE_PRICE_MENSAL` | vazio | `price_xxx` |
| `STRIPE_PRICE_ANUAL` | vazio | `price_xxx` |
| `RESEND_API_KEY` | vazio | `re_xxx` |
| `EMAIL_FROM` | placeholder | `alertas@togga.pt` |

Resto fica igual.
