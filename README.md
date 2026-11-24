# Challenge SBPO 2025 - APA (UNIPAMPA)

Repositório dedicado à resolução do desafio de otimização de *Wave Order Picking* (inspirado no SBPO 2025) para a disciplina de **Análise e Projeto de Algoritmos (APA)** da Universidade Federal do Pampa (UNIPAMPA).

## 📋 Sobre o Projeto
O objetivo deste projeto é desenvolver um algoritmo eficiente para o problema de agrupamento e roteamento de pedidos (*Wave Order Picking*), garantindo a viabilidade das soluções através do validador oficial (`checker.py`) e otimizando o desempenho computacional.

## 🗂️ Estrutura do Repositório
```text
challenge-sbpo-2025-apa/
├── best_solutions/   # Melhores soluções conhecidas (a, b, x) e best_objectives.csv
├── datasets/         # Instâncias de teste (.txt), divididas em a, b e x
├── docs/             # Descrição do problema e regras do desafio (PT e ES)
├── results/          # Resultados oficiais das fases do desafio (PDF)
├── scripts/          # Scripts auxiliares (avaliar.py: avaliação em lote com o checker)
├── solucoes/         # Soluções geradas pelo nosso algoritmo
├── src/              # Código-fonte (parser, solver, etc.)
├── checker.py        # Validador oficial de soluções
├── requirements.txt  # Dependências Python
└── README.md         # Documentação do projeto
```