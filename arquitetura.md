# Decisões técnicas e como verificar

As demos rodam em Python com dados fictícios. A classificação por modelo no Jev é opcional. Os testes usam uma resposta simulada para verificar a integração com a API.

## Jev

A [interface web](https://victorcabralnsilva.github.io/applied-ai-portfolio/) compara a correspondência exata dos campos com uma leitura semântica da descrição. A versão pública calcula as regras no navegador e carrega as notas pré-geradas com ChatGPT. O servidor local oferece a mesma interface e, com um modelo configurado, usa o adaptador da API. O navegador recebe IDs, notas e justificativas. Título e fonte vêm do catálogo fictício.

- [Interface e cálculo local](docs/jev-app.mjs)
- [Servidor local e integração ao vivo](demos/jev_browser.py)

O classificador offline e o adaptador para a API Responses entregam a mesma estrutura, com ID, pontuação e justificativa. O fluxo valida IDs e cobertura do catálogo, recupera título e URL da referência original e aplica o corte em código. Buscas com poucas referências elegíveis ficam marcadas para revisão. A chave de reaproveitamento combina versão da demo, modo de classificação, briefing e catálogo. Um resultado válido fica no SQLite e pode ser recuperado depois de reiniciar o processo. Chamadas simultâneas podem calcular o ranking em paralelo antes de gravar.

- [Implementação do ranking e da persistência](demos/jev.py)
- [Testes de reaproveitamento, saída inválida, revisão e integração simulada](tests/test_demos.py)

```bash
python -m demos.jev --db jev.sqlite
python -m demos.jev --db jev.sqlite
```

Com um banco novo, a segunda execução retorna `reused: true` com as mesmas referências.

## Onboarding

O lote e o registro da solicitação são persistidos na mesma transação SQLite. Repetir o mesmo identificador e conteúdo devolve os mesmos códigos. Se algum cadastro conflitar com um registro existente, o lote inteiro é revertido. O vínculo da reunião usa o código de reserva no escopo da agência. A demo passa a agência explicitamente, e o teste confirma que outra agência recebe uma recusa ao tentar usar o código.

- [Esquema, transações e vínculo de reservas](demos/onboarding.py)
- [Testes de repetição, reversão, dois anunciantes com o mesmo e-mail e isolamento](tests/test_demos.py)

```bash
python -m demos.onboarding
```

O exemplo vincula a reunião ao anunciante `A02` e retorna `cross_agency_blocked: true`.

## Relatório de mídia e triagem de solicitações

O relatório rejeita duplicatas por fonte, campanha e dia. Um volume de leads indisponível deixa o custo por lead em aberto mesmo quando o gasto é conhecido. A triagem só produz rascunhos com tarefa, responsável e data válida. Registros incompletos e duplicatas prováveis vão para revisão com a referência de origem.

- [Agregação de métricas](demos/media_reporting.py)
- [Regras de triagem](demos/request_triage.py)
- [Testes de cobertura, duplicatas e revisão](tests/test_reporting_and_triage.py)

```bash
python -m demos.media_reporting
python -m demos.request_triage
python -m unittest discover -s tests -v
```

## Eventos de pagamento e conciliação de leads

Os dois fluxos trabalham com eventos que podem chegar repetidos, incompletos ou fora de ordem. A demo de pagamentos verifica autenticidade e mantém um estado consistente. Na conciliação, uma venda só fica atribuída quando há uma cadeia explícita e válida entre clique, lead e venda dentro do anunciante. [Veja os fluxos, o código e os comandos para reproduzir os exemplos.](integracoes.md)

## Motor de mídia

O projeto público da equipe V2G recebe métricas sintéticas e retorna recomendações estruturadas. O [guia do motor](motor-de-midia.md) fixa o commit de referência, credita a autoria e mostra como executar o exemplo e os testes diretamente no repositório original.
