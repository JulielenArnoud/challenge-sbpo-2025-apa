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

## ▶️ Como rodar

> [!NOTE]
> Para execução deste repositório necessita das seguintes ferramentas que já vem definidas no `requirements.txt`.  
| Nome | versão|
|---|--|
|python | 3.15.3|
|git| 2.43.0|
|numpy|2.5.5|

### 1. Preparar o ambiente

```bash
git clone https://github.com/JulielenArnoud/challenge-sbpo-2025-apa
cd challenge-sbpo-2025-apa
git checkout dev
pip install -r requirements.txt
```

### 2. Resolver e validar uma instância

```bash
python src/solver.py datasets/a/instance_0001.txt solucoes/a/instance_0001.txt 5
python checker.py datasets/a/instance_0001.txt solucoes/a/instance_0001.txt
```

O checker deve imprimir `Is solution feasible: True` e o valor da função objetivo. O `5` no final é o tempo limite do solver, em segundos.

### 3. Rodar todas as instâncias

```bash
python scripts/avaliar.py --cmd "python src/solver.py {instancia} {solucao} 5"
```

A tabela com o gap em relação ao melhor valor conhecido é salva em `resultados/`.

> [!TIP]
> Para testar só um conjunto, acrescente `--subconjunto a` (ou `b`, `x`). Para avaliar soluções que já existem, sem rodar o solver de novo, use apenas `python scripts/avaliar.py`.

## 🧰 Comandos úteis

| O que fazer | Comando |
|---|---|
| Resolver uma instância | `python src/solver.py <instância> <saída> [segundos]` |
| Validar uma solução | `python checker.py <instância> <solução>` |
| Avaliar todas | `python scripts/avaliar.py --cmd "python src/solver.py {instancia} {solucao} 5"` |
| Só um conjunto | `python scripts/avaliar.py --subconjunto a` |
