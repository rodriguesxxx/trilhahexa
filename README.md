# Trilha do Hexa

Dashboard analitico em Streamlit sobre a Copa do Mundo FIFA 2026, com foco na campanha do Brasil, classificacao por grupos, jogos, chaveamento, jogadores e visualizacoes estatisticas.

## Requisitos

- Python 3.11 ou superior
- pip

## Instalacao

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Atualizacao dos dados

```bash
python -m src.scraping.sync
```

O comando coleta as paginas configuradas, atualiza o cache local e gera os arquivos processados em `data/processed`.

## Execucao

```bash
streamlit run app.py
```

## Estrutura

- `app.py`: entrada principal do dashboard.
- `src/scraping`: coleta, cache e parsing das fontes.
- `src/data`: carregamento, validacao e transformacao dos dados.
- `src/charts`: graficos analiticos.
- `src/pages`: paginas do dashboard.
- `src/ui`: componentes visuais reutilizaveis.
- `data/processed`: datasets usados pela aplicacao.
