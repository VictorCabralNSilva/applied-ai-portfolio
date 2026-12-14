# Victor Cabral | IA aplicada e automação

Sou engenheiro de IA e cofundador da V2G. Trabalho na interseção entre produto, engenharia e operações. Estes exemplos mostram como transformo problemas operacionais em fluxos que dão para executar, testar e revisar.

[![Testes do portfólio](https://github.com/VictorCabralNSilva/applied-ai-portfolio/actions/workflows/tests.yml/badge.svg)](https://github.com/VictorCabralNSilva/applied-ai-portfolio/actions/workflows/tests.yml)

**[Testar o Jev no navegador](https://victorcabralnsilva.github.io/applied-ai-portfolio/)** · Alterne entre três briefings fictícios e compare a seleção por regras com a classificação de IA.

Para vagas de IA aplicada, comece pelo **Jev**. Para backend e integrações, veja **eventos de pagamento** e **onboarding**. Para IA aplicada a marketing, veja **conciliação de leads e vendas** e **relatório de mídia**.

[Veja as decisões de arquitetura, os casos de falha testados e como reproduzi-los.](arquitetura.md)

| Projeto | O que você pode conferir | Minha participação no projeto original |
| --- | --- | --- |
| [Jev · Pesquisa de referências](#jev--pesquisa-de-referências) | Classificação, fontes preservadas e reaproveitamento de uma busca | Direção do piloto e critérios de avaliação |
| [Motor de mídia](motor-de-midia.md) | Decisões reproduzíveis em Python e casos de teste | Projeto do time da V2G apresentado como referência |
| [Onboarding de agências](#onboarding-de-agências) | Cadastro em lote, isolamento e vínculo de uma reserva à ficha | Definição da jornada e validação em QA |
| [Eventos de pagamento](integracoes.md#eventos-de-pagamento) | Autenticidade, repetição de eventos e proteção contra regressão por ordem de chegada | Demo independente com dados fictícios |
| [Conciliação de leads e vendas](integracoes.md#conciliação-de-leads-e-vendas) | Identificadores, janela temporal e origem do vínculo por anunciante | Demo independente com dados fictícios |
| [Relatório de mídia](mais-demos.md#relatório-de-mídia-com-origem-verificável) | Consolidação por período e fonte com indicação de dados ausentes | Demo independente com dados fictícios |
| [Triagem de solicitações](mais-demos.md#triagem-de-solicitações-com-revisão-humana) | Rascunhos com origem, responsável e prazo, além de uma fila de revisão | Demo independente com dados fictícios |

## Jev · Pesquisa de referências

O desafio era encontrar referências úteis para um briefing e conseguir explicar por que cada uma entrou na seleção. No projeto original, propus que a pesquisa passasse a ser conduzida pelo próprio fluxo, com menos intervenção manual. Pedi que o piloto cruzasse as referências com o contexto do anunciante e medisse tempo e custo. A implementação e os ensaios envolveram a equipe e apoio de IA.

Na [demo web](https://victorcabralnsilva.github.io/applied-ai-portfolio/), as regras são executadas no navegador e a classificação do ChatGPT é pré-gerada para os três briefings. Os dois métodos usam a mesma escala. Abra uma referência para conferir o texto e a origem fictícia, ou mova o corte para testar o que entra na seleção. Esse catálogo pequeno ilustra divergências e a nota representa aderência ao briefing.

Para rodar a mesma interface localmente com Python 3.11 ou superior:

```bash
python -m demos.jev_browser
```

Abra o endereço que aparece no terminal. Para rodar o modelo ao vivo na interface, configure `OPENAI_API_KEY` no ambiente do servidor e execute `python -m demos.jev_browser --model gpt-4o-mini` ou use outro modelo compatível. O botão **Rodar IA ao vivo** consulta a API com o catálogo fictício. A chave fica no servidor local e chamadas ao provedor podem gerar custo. Resultados válidos são reaproveitados pelo servidor.

A demo original no terminal recebe um briefing fictício de cafeteria e classifica quatro referências inventadas. Para cada item, mostra a fonte cadastrada, a pontuação de pertinência e a justificativa. A aplicação valida os identificadores retornados pelo classificador, aplica o corte de seleção e pede revisão quando há menos de três resultados.

```bash
python -m demos.jev --db jev.sqlite
python -m demos.jev --db jev.sqlite
```

A primeira execução apresenta três referências selecionadas. A segunda devolve o mesmo resultado com `reused: true`. O SQLite identifica a busca pelo conteúdo do briefing e do catálogo, pela versão da demo e pelo classificador. Chamadas simultâneas convergem para um registro persistido, embora possam calcular o ranking em paralelo.

Por padrão, o ranking usa pesos fixos e roda offline. Para experimentar a classificação com IA, configure `OPENAI_API_KEY` no seu ambiente e passe `--model` com um modelo de sua conta que suporte [saída estruturada na API Responses](https://platform.openai.com/docs/guides/structured-outputs). Esse modo envia o catálogo fictício ao provedor e pode gerar custo. O teste automatizado usa uma resposta simulada.

```bash
python -m demos.jev --db jev.sqlite --model gpt-4o-mini
```

## Onboarding de agências

Defini a jornada para que a agência consiga cadastrar um anunciante ou uma carteira inteira pelo mesmo fluxo, reaproveite os dados do cadastro no briefing e agende a reunião vinculada à ficha certa. Também percorri o onboarding em QA e dei feedback sobre a experiência. A implementação envolveu a equipe e apoio de IA.

A demo importa dois anunciantes com o mesmo e-mail fictício, repete o lote sem gerar novos códigos e associa um evento simulado à ficha correta pelo código de reserva. Uma segunda agência recebe uma recusa ao tentar usar o mesmo código. O preparo do briefing é representado pelo segmento já cadastrado que retorna na ficha vinculada. O teste de transação comprova que um conflito no meio do lote reverte a gravação anterior.

```bash
python -m demos.onboarding
```

A agência é um parâmetro explícito do exemplo local. Em um produto com usuários, essa identificação viria de uma sessão autenticada no servidor.

## Rodar os testes

Python 3.11 ou superior. As demos do portfólio usam a biblioteca padrão.

```bash
python -m unittest discover -s tests -v
node --test tests/test_jev_ranking.mjs
```
