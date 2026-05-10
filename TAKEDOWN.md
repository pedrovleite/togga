# Pedidos de remoção (takedown) — Togga

A Togga indexa acórdãos públicos do dgsi.pt, que são publicados pelo
Ministério da Justiça por mandato legal de publicidade da justiça. O
DGSI faz anonimização dos acórdãos antes da publicação. Mesmo assim, se
um acórdão na Togga contiver dados pessoais que escaparam à anonimização
ou que de outra forma justifiquem remoção, podes pedir takedown.

## Como pedir

Envia email para **takedown@togga.pt** com:

1. URL do acórdão na Togga (ex.: `https://togga.pt/acordao/12345`)
2. Razão concreta do pedido (uma das seguintes):
   - Dados pessoais identificáveis (nome, NIF, morada, etc.) que
     deveriam ter sido anonimizados.
   - Erro factual no conteúdo apresentado vs. o original do DGSI.
   - Decisão judicial específica obrigando à remoção (anexar referência).
   - Outro motivo (descrever).
3. Identificação básica do requerente (nome + email para resposta) —
   não é necessário enviar prova de identidade salvo se o pedido for
   contestado.

## SLA

- **Recepção:** confirmação por email em até 48h.
- **Análise + remoção (se procedente):** até 7 dias úteis.
- **Recurso de decisão:** podes contestar via mesmo email.

## O que acontece tecnicamente

Pedido procedente → admin executa soft-delete:
- Row em `acordaos` fica com `removed_at` e `removed_reason` preenchidos
  (preserva auditoria).
- Documento removido do índice Meilisearch (deixa de aparecer em
  pesquisa).
- Detalhe `/acordao/{id}` retorna 404.
- Acção registada em `admin_audit_log`.

A versão original mantém-se acessível no DGSI — a Togga apenas remove
o seu próprio espelho indexado.

## Origem dos dados

Todos os acórdãos provêm de https://www.dgsi.pt/. A Togga é um
agregador independente sem afiliação ao MJ ou DGSI; o link "Ver original
na DGSI" presente em cada acórdão aponta para a fonte primária.
