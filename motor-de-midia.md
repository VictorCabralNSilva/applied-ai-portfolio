# Motor de decisões para mídia paga

O motor da V2G recebe métricas de campanhas e parâmetros econômicos fictícios e produz decisões estruturadas com destinatário e necessidade de aprovação. É um exemplo de regras de negócio testáveis em Python e Pydantic. A execução é local e imprime decisões sobre as amostras.

O projeto foi publicado pela V2G sob licença MIT. O commit de referência credita Gabriel Soares e registra assistência de IA. Apresento o motor como trabalho da equipe. [Repositório e commit verificado](https://github.com/v2gmidia/media-buying-engine/tree/efe9240abaa25f4f9d64286c695a232ec36f4977)

```bash
git clone https://github.com/v2gmidia/media-buying-engine.git
cd media-buying-engine
git checkout efe9240abaa25f4f9d64286c695a232ec36f4977
python -m pip install -e ".[dev]"
python -m engine.run
python -m pytest -q
```

O exemplo percorre cinco campanhas sintéticas. Uma decisão pode representar uma recomendação de pausa, por exemplo. O motor isolado calcula e descreve essa decisão. A execução ocorre sem conexão com a plataforma de anúncios.
