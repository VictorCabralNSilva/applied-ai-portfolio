# Integrações e consistência de dados

Estas demos independentes mostram dois problemas recorrentes em produtos para operação e marketing. As implementações e os dados foram criados para o portfólio.

## Eventos de pagamento

Uma aplicação precisa manter o pedido consistente quando o provedor reenvia uma notificação ou quando um evento antigo chega tarde. A demo usa mensagens fictícias, assinatura HMAC e persistência SQLite.

```mermaid
flowchart LR
    A[Evento fictício] --> B[Validação da assinatura]
    B --> C[Registro e atualização na mesma transação]
    C --> D[Estado do pedido]
    C --> E[Resultado da entrega]
```

Execute `python -m demos.payment_events`. Quatro entregas geram três eventos registrados e mantêm o pagamento fictício no estado `refunded` da revisão 3. Os testes cobrem corpo adulterado, conflito de IDs e reversão em caso de falha na atualização. O processamento roda localmente como chamada de função. [Código](demos/payment_events.py) · [Testes](tests/test_payment_events.py)

## Conciliação de leads e vendas

Um relatório só credita a campanha quando consegue ligar uma venda confirmada ao lead e ao clique correspondentes. A demo cruza identificadores no escopo do anunciante, respeita uma janela temporal e mantém a origem de cada vínculo. Vendas com dados insuficientes aparecem para revisão.

```mermaid
flowchart LR
    A[Clique] --> B[Lead]
    B --> C[Venda confirmada]
    C --> D{Identificadores e janela válidos?}
    D -- Sim --> E[Atribuição com evidência]
    D -- Não --> F[Revisão com motivo]
```

Execute `python -m demos.lead_attribution` para ver uma atribuição com as três fontes e três casos deixados em aberto. Com `--window-days 1`, a venda que ocorreu dois dias depois do clique também fica fora da atribuição. [Código](demos/lead_attribution.py) · [Testes](tests/test_lead_attribution.py)
