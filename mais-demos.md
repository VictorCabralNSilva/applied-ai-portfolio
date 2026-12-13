# Relatórios de mídia e triagem de solicitações

Dois exemplos independentes, executados localmente com dados fictícios. O código foi escrito para o portfólio.

## Relatório de mídia com origem verificável

O relatório recebe métricas já normalizadas por fonte, campanha e dia. Filtra pelo período, rejeita registros duplicados e consolida gasto e leads por canal. Quando uma linha não informa o número de leads, o relatório sinaliza a lacuna e omite o custo por lead do canal. Um zero explícito entra no cálculo normalmente.

```bash
python -m demos.media_reporting
```

## Triagem de solicitações com revisão humana

A demo recebe pedidos estruturados de uma reunião fictícia e produz rascunhos com responsável, prazo e fonte. Itens incompletos ou com duplicatas prováveis ficam em uma fila de revisão. A triagem usa regras determinísticas e recebe a extração como entrada.

```bash
python -m demos.request_triage
```

## Testes

```bash
python -m unittest discover -s tests -v
```
