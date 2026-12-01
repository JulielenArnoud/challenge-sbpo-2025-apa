# O Problema da Seleção de Pedidos Ótima (Wave Order Picking)

Resumo de trabalho do problema do Desafio SBPO 2025 / Mercado Livre.

Fontes consultadas:

- `docs/pt_problem_description.pdf`: definição formal, objetivo e restrições.
- `docs/pt_challenge_rules.pdf`: formato de entrada e saída, tempo limite e pontuação.
- README oficial (`github.com/mercadolibre/challenge-sbpo-2025`): explicação das pontuações positivas, zero e negativas, além dos datasets.
- `results/final_phase.pdf`: ranking da fase final e melhores valores por instância dos conjuntos B e X.
- `checker.py`: validador oficial. A lógica é idêntica à do repositório oficial; a cópia local só ganhou docstrings.

---

## 1. Ideia em uma frase

Escolher um subconjunto de pedidos (a **wave**) e um subconjunto de **corredores** de onde os itens serão coletados, de modo a **maximizar o número médio de unidades coletadas por corredor visitado**, respeitando o tamanho da wave e o estoque dos corredores.

## 2. Conjuntos e constantes

| Símbolo | Significado |
|---|---|
| `O` | Pedidos do backlog, indexados de `0` a `o-1` |
| `I` | Itens, indexados de `0` a `i-1` |
| `A` | Corredores, indexados de `0` a `a-1` |
| `I_o` | Itens solicitados pelo pedido `o` |
| `A_i` | Corredores que têm pelo menos uma unidade do item `i` |
| `u_oi` | Unidades do item `i` solicitadas pelo pedido `o` |
| `u_ai` | Unidades do item `i` disponíveis no corredor `a` |
| `LB`, `UB` | Limites inferior e superior do tamanho da wave, **em unidades** (não em número de pedidos) |

Variáveis de decisão: `O' ⊆ O` (pedidos da wave) e `A' ⊆ A` (corredores visitados).

## 3. Função objetivo

```
           Σ_{o ∈ O'} Σ_{i ∈ I_o} u_oi        (total de unidades coletadas)
max  ─────────────────────────────────────
                    |A'|                     (número de corredores visitados)
```

Observações:

- É uma **razão** (programação fracionária), não uma soma. Por isso a função não é linear nem monótona: incluir um pedido aumenta o numerador, mas pode obrigar a abrir mais um corredor.
- O numerador conta **unidades**, não pedidos nem itens distintos. Um pedido com `3 × item 0` vale 3.
- O denominador é `|A'|`, o número de corredores **listados na saída**, mesmo que algum deles não seja necessário. Um corredor supérfluo só piora o objetivo.
- Para uma wave `O'` fixa, ainda é preciso escolher o **menor** conjunto de corredores que cubra a demanda. Isso já é um problema de cobertura por multiconjuntos, que é NP-difícil.
- Dado `|A'| = k` fixo, o problema vira "maximizar unidades com no máximo `k` corredores". Essa observação é a base das abordagens por enumeração de `k`, Dinkelbach e busca paramétrica.

## 4. Restrições

Um par `(O', A')` é **viável** se, e somente se, satisfaz as três famílias abaixo:

| # | Restrição | Fórmula | Como o `checker.py` verifica |
|---|---|---|---|
| (2) | Tamanho mínimo da wave | `Σ_{o∈O'} Σ_{i∈I_o} u_oi ≥ LB` | `wave_size_lb <= total_units_picked` |
| (3) | Tamanho máximo da wave | `Σ_{o∈O'} Σ_{i∈I_o} u_oi ≤ UB` | `total_units_picked <= wave_size_ub` |
| (4) | Estoque suficiente | `Σ_{o∈O'} u_oi ≤ Σ_{a∈A'} u_ai`, para todo item `i` pedido por algum `o ∈ O'` | Soma por item da demanda contra a soma da oferta nos corredores visitados |

Restrições implícitas, decorrentes do modelo e do formato:

- **Pedidos são indivisíveis**: um pedido entra inteiro na wave ou não entra. Não há atendimento parcial.
- **Cada pedido e cada corredor conta uma vez**: o checker remove repetições (`set`) dos índices na saída.
- **O estoque é agregado por item** sobre todos os corredores visitados. Não é preciso dizer de qual corredor sai cada unidade nem respeitar qualquer roteamento.
- **Índices devem estar no intervalo válido**: pedidos em `[0, o-1]` e corredores em `[0, a-1]`. O checker **não** valida isso. Um índice negativo é aceito silenciosamente pelo Python e acessa o elemento do fim da lista; um índice grande demais causa `IndexError`.
- **`|A'| ≥ 1`**: com zero corredores o checker faz uma divisão por zero (`ZeroDivisionError`). Na competição isso contaria como erro.
- **`LB` pode ser 0** (ex.: `a/instance_0002`, `LB=0, UB=2`). Nesse caso uma wave vazia é tecnicamente viável, mas tem objetivo 0.
- Corredores que não contribuem para nenhum item não invalidam a solução; apenas aumentam o denominador.

## 5. Exemplo da descrição (verificado com o checker)

5 pedidos, 5 itens, 5 corredores, `LB = 5`, `UB = 12`.

| Wave | Corredores | Unidades | `|A'|` | Objetivo |
|---|---|---|---|---|
| {0, 4} | {0, 1} | 5 | 2 | 2,5 |
| {0, 2, 3} | {1, 3, 4} | 12 | 3 | 4 |
| **{0, 1, 2, 4}** | **{1, 3}** | **10** | **2** | **5 (ótimo)** |

Rodar `checker.py` com a última solução retorna `Is solution feasible: True` e `Objective function value: 5.0`.

## 6. Formato de entrada

Arquivo texto, valores separados por espaço:

```
o i a                          ← nº de pedidos, nº de itens, nº de corredores
k  item qtd  item qtd ...      ← o linhas: pedido 0 .. o-1 (k pares item/quantidade)
l  item qtd  item qtd ...      ← a linhas: corredor 0 .. a-1 (l pares item/quantidade)
LB UB                          ← limites da wave, em unidades
```

Exemplo (instância da Seção 5):

```
5 5 5
2 0 3 2 1
2 1 1 3 1
2 2 1 4 2
4 0 1 2 2 3 1 4 1
1 1 1
4 0 2 1 1 2 1 4 1
4 0 2 1 1 2 2 4 1
3 1 2 3 1 4 2
4 0 2 1 1 3 1 4 1
4 1 1 2 2 3 1 4 2
5 12
```

Conferido em todas as 50 instâncias de `datasets/` (a, b, x):

- Todas têm exatamente `o + a + 2` linhas não vazias.
- Cada linha de pedido ou corredor tem exatamente `1 + 2k` inteiros.
- Nenhum item aparece repetido dentro da mesma linha, e todos os índices de item estão em `[0, i-1]`.
- As linhas terminam com espaço em branco (ex.: `3 13 1 36 1 135 1 `). Use `split()`, não `split(' ')`.

Ordem de grandeza das instâncias:

| Conjunto | Uso na competição | Pedidos | Itens | Corredores |
|---|---|---|---|---|
| A (20) | sprint e qualificação; pequenas e médias | 5 – 12.402 | 5 – 10.974 | 5 – 413 |
| B (15) | qualificação e final | 1.841 – 45.112 | 1.621 – 37.820 | 163 – 483 |
| X (15) | apenas final (eram ocultas) | 1.949 – 68.064 | 2.485 – 54.106 | 164 – 483 |

O número de corredores é sempre pequeno (≤ 483) comparado ao de pedidos e itens.

## 7. Formato de saída

```
n            ← nº de pedidos na wave
idx_pedido   ← n linhas, um índice por linha
m            ← nº de corredores visitados
idx_corredor ← m linhas, um índice por linha
```

Exemplo (solução ótima da Seção 5):

```
4
0
1
2
4
2
1
3
```

O checker lê exatamente `n` e `m` índices. Repetições são removidas, mas a ordem é irrelevante. Uso:

```bash
python checker.py <instancia> <solucao>
# Is solution feasible: True
# Objective function value: 5.0
```

Todas as 50 soluções em `best_solutions/` passam no checker como viáveis.

## 8. Regras de avaliação relevantes para o projeto

- **Tempo limite: 10 minutos por instância.** Uma única execução por instância, em uma máquina com 8 vCPUs a 3,3 GHz, 16 GB de RAM, Linux e sem GPU. Nenhuma semente é fornecida.
- No desafio original o código tinha de ser **Java 17** (Maven), com uso opcional de CPLEX 22.11 ou OR-Tools 9.11. Na disciplina de APA estamos usando Python, então essa regra não se aplica a nós; vale apenas como referência de comparação.
- Pontuação por instância: `max(0, R − n_better)` se a solução é viável; `0` se é inviável, vazia ou passou do tempo; `−1` se o programa travou. `R` é o número de equipes. O desempate é pelo número de melhores soluções.
- Melhores valores conhecidos: `best_solutions/best_objectives.csv`. Os de B e X coincidem com a tabela "Best Solutions Per Instance" de `results/final_phase.pdf` (ex.: `b/0001 = 631,50`, `b/0002 = 180,64`, `b/0003 = 149,60`).
