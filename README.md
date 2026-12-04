# Challenge SBPO 2025 - APA (UNIPAMPA)

Repositório dedicado à resolução do desafio de otimização de *Wave Order Picking* (inspirado no SBPO 2025) para a disciplina de **Análise e Projeto de Algoritmos (APA)** da Universidade Federal do Pampa (UNIPAMPA).

## 📋 Sobre o Projeto
O objetivo deste projeto é resolver o problema de *Wave Order Picking*: escolher um conjunto de pedidos (a onda) e os corredores do armazém de onde os itens serão coletados, de modo a **maximizar o número de itens coletados por corredor visitado**. A onda precisa respeitar um tamanho mínimo e máximo de itens, e os corredores visitados precisam ter estoque para tudo o que foi pedido. Todas as soluções são validadas com o `checker.py` oficial.

## 🗂️ Estrutura do Repositório
```text
challenge-sbpo-2025-apa/
├── best_solutions/   # Melhores soluções conhecidas (a, b, x) e best_objectives.csv
├── datasets/         # Instâncias de teste (.txt), divididas em a, b e x
├── docs/             # Descrição do problema e regras do desafio (PT e ES)
├── results/          # Resultados oficiais das fases do desafio (PDF)
├── resultados/       # Tabelas geradas pelo avaliar.py (gap por instância)
├── scripts/          # Scripts auxiliares (avaliar.py: avaliação em lote com o checker)
├── solucoes/         # Soluções geradas pelo nosso algoritmo
├── src/              # Código-fonte (solver.py)
├── checker.py        # Validador oficial de soluções
├── requirements.txt  # Dependências Python
└── README.md         # Documentação do projeto
```

## 💡 Como funciona

Descobrimos que, com os corredores definidos, escolher os pedidos é simples: pegamos os maiores que ainda cabem. O difícil é escolher **quais corredores** visitar. Por isso o solver se concentra nisso, em quatro passos:

1. **Ranquear:** cada corredor ganha uma nota pelo quanto ajuda a atender a demanda.
2. **Construir:** coloca um corredor por vez, sempre o que mais aumenta os itens coletados.
3. **Melhorar:** tenta tirar, colocar ou trocar corredores enquanto a razão itens/corredores sobe.
4. **Chacoalhar:** mexe aleatoriamente na melhor solução e tenta melhorar de novo, até acabar o tempo.

Para ser rápido, a busca considera só os 80 corredores mais bem ranqueados. Testamos 60, 80, 100, 120 e 140, e 80 deu o menor gap médio.

## ▶️ Como rodar

### 1. Preparar o ambiente

```text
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
