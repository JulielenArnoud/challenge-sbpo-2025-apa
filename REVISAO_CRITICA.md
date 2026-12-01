# Revisão crítica — challenge-sbpo-2025-apa

> Data da revisão: 01/12/2026 · Branch analisada: `matheus` (HEAD `30f5326` + alterações locais não commitadas)
>
> Escopo: `src/solver.py`, `scripts/avaliar.py`, `checker.py`, `README.md`, `requirements.txt`, `resultados/`, `solucoes/`, `solucoes_teste/` e histórico git.
> **Nenhum arquivo do projeto foi modificado.** Todos os testes abaixo foram executados com arquivos temporários fora do repositório.

---

## Sumário executivo

| # | Achado | Severidade | Onde |
|---|--------|-----------|------|
| 1 | Seleção gulosa de pedidos falha em instâncias factíveis quando `LB` está próximo de `UB` (o solver diz "Não achei solução válida") | **Crítica** | `src/solver.py:78-97`, `:170`, `:302`, `:315` |
| 2 | Seleção gulosa "maior pedido primeiro" é subótima mesmo com os corredores corretos (perda comprovada de 25% num caso mínimo) | **Alta** | `src/solver.py:78-97`, `:133` |
| 3 | Pool fixo de 140 corredores torna o ótimo inalcançável em algumas instâncias (41 dos 98 corredores da melhor solução de `a/0010` estão fora do pool) | **Alta** | `src/solver.py:16`, `:278` |
| 4 | Busca local estagna: com 6× mais tempo (30 s vs 5 s) o resultado de `a/0010` é idêntico | **Alta** | `src/solver.py:205-252`, `:299-312` |
| 5 | `POOL_SIZE = 140` foi adotado embora os próprios experimentos mostrem que é o **pior** dos pools testados | **Alta** | `src/solver.py:16`, `resultados/pool*.csv` |
| 6 | Construção passo a passo para quando nenhum corredor isolado aumenta o total (platô) — devolve `None` | Média | `src/solver.py:176-202` |
| 7 | Quando nenhuma solução factível é encontrada, o tempo restante é desperdiçado (a perturbação só roda se já houver solução factível) | Média | `src/solver.py:302` |
| 8 | Avaliação completa (`evaluate(ranking)`) roda fora de qualquer controle de prazo | Média | `src/solver.py:272` |
| 9 | Ranking de corredores estático e métrica `help` ignora a sobreposição entre corredores | Média | `src/solver.py:136-148` |
| 10 | Script de avaliação: `shell=True`, sem aspas, saída do solver descartada, checker sem timeout, fallback pode pegar solução de outro subconjunto | Média | `scripts/avaliar.py` |
| 11 | `checker.py` "oficial" foi modificado; aceita índices negativos, quebra com zero corredores; inconsistências de leitura com o solver | Média | `checker.py` |
| 12 | Metodologia experimental frágil (5 s vs 10 min da competição, execução única, CSVs mistos Windows/Linux) | Média | `resultados/` |
| 13 | README com informações incorretas (versão do Python, tabela quebrada, estrutura desatualizada, descrição do problema) | Baixa | `README.md` |
| 14 | Higiene do repositório (soluções geradas versionadas e sobrescritas, mensagem de merge com template, ausência de testes) | Baixa | geral |

Estado atual medido (soluções em `solucoes/` no working tree): **50/50 factíveis, gap médio 1,83 %**, soma obtida/soma referência = 0,9860. Esse número é **pior** que o `baseline.csv` (1,39 %) e que `pool80_corrigido.csv` (1,22 %).

---

## 1. Falhas de lógica e formulação no solver (`src/solver.py`)

### 1.1 [CRÍTICA] Instâncias factíveis declaradas como "sem solução" quando `LB ≈ UB`

`pick_orders` (`src/solver.py:78-97`) percorre os pedidos do maior para o menor e **pula** qualquer pedido que ultrapasse `UB`. Não há nenhum mecanismo que tente atingir `LB`: se a soma gulosa ficar abaixo de `LB`, `evaluate` (`:170`) marca a solução como infactível. Como todos os passos do algoritmo usam o mesmo `pick_orders`, nenhum deles consegue sair dessa situação.

Contraexemplo executado (1 corredor com estoque suficiente para tudo; pedidos de tamanho 3, 2 e 2; `LB = UB = 4`):

```
3 3 1
1 0 3
1 1 2
1 2 2
3 0 3 1 2 2 2
4 4
```

- Solução factível óbvia: pedidos {1, 2} → 4 unidades / 1 corredor = **4,0**.
- Saída do solver: `Não achei solução válida.` (código de saída 1, nenhum arquivo gerado).

Pelo regulamento, isso vale **0 pontos** na instância. O problema de atingir `LB` é um *subset-sum*/mochila e não pode ser resolvido com um guloso de passada única.

**O que corrigir:** tratar o `LB` explicitamente — por exemplo, uma fase de reparo (trocar pedidos grandes por combinações menores até cair em `[LB, UB]`), uma DP de mochila sobre o tamanho dos pedidos quando o estoque não é o gargalo, ou um modelo de programação inteira para a seleção de pedidos.

### 1.2 [ALTA] O guloso "maior pedido primeiro" é subótimo mesmo com os corredores certos

O comentário do topo do arquivo afirma que, dados os corredores, "escolher os pedidos é fácil (pega os maiores que ainda cabem)". **Isso é falso**: com corredores fixos, maximizar as unidades sob restrição de estoque por item e de `UB` é uma **mochila multidimensional** (NP-difícil). Pedidos grandes que consomem itens escassos bloqueiam combinações melhores.

Contraexemplo executado (estoque {item0: 2, item1: 2}; pedidos O0 = {0:2, 1:1} (3 un.), O1 = O2 = {0:1, 1:1} (2 un. cada)):

- Guloso escolhe O0 → 3 unidades → objetivo **3,0**.
- Ótimo: O1 + O2 → 4 unidades → objetivo **4,0** (o solver perde 25 %).

Como **toda** a busca por corredores (`evaluate`) depende desse guloso, a avaliação de cada vizinho é enviesada: um conjunto de corredores bom pode receber nota ruim e ser descartado.

**O que corrigir:** usar ordenação mais inteligente (por exemplo, unidades por "escassez" dos itens consumidos), uma passada de melhoria (trocar 1 pedido por 2), ou resolver a seleção de pedidos para o conjunto final de corredores com LP/MIP.

### 1.3 [ALTA] Formulação: o problema é fracionário e o algoritmo não explora isso

O objetivo é `max Σ unidades / |A'|` (programação fracionária 0-1). A abordagem atual mistura "maximizar unidades" (no guloso de pedidos e na construção passo a passo, que escolhe o corredor que **mais aumenta o total**, `:190-194`) com "maximizar a razão" (no `evaluate`). Os dois critérios não coincidem: o passo a passo pode adicionar corredores que aumentam o total mas pioram a razão.

Alternativas mais bem formuladas:
- **Dinkelbach / busca paramétrica**: resolver iterativamente `max Σ unidades − λ·|A'|`, atualizando λ — é a abordagem padrão para esse problema.
- **Enumerar o número de corredores k**: para k fixo, a razão vira "maximizar unidades com exatamente k corredores", que tem estrutura mais simples.

### 1.4 [ALTA] Pool fixo de candidatos torna o ótimo inalcançável

`POOL_SIZE = 140` (`:16`) e `candidates = ranking[:POOL_SIZE]` (`:278`): depois do passo 1, nenhuma busca considera corredores fora desse conjunto. O ranking usa uma métrica estática (`help`, ver 1.8).

Verificação contra `best_solutions/`:

| Instância | Corredores na melhor solução | Fora do top-140 | Pior posição no ranking |
|---|---|---|---|
| a/instance_0010 | 98 | **41** | 323 |
| b/instance_0012 | 11 | **1** | 253 |
| a/instance_0013 | 13 | 0 | 64 |
| b/instance_0015 | 14 | 0 | 103 |
| b/instance_0008 | 10 | 0 | 39 |
| x/instance_0007 | 13 | 0 | 47 |

Em `a/0010` (pior gap do projeto, ~10,7 %) e `b/0012` (~6,75 %), **o ótimo conhecido é estruturalmente inalcançável**, não importa quanto tempo o solver rode.

**O que corrigir:** pool adaptativo (proporcional ao número de corredores ou ao tamanho da solução), renovação periódica do pool, ou permitir que a perturbação sorteie corredores de fora do pool com alguma probabilidade.

### 1.5 [ALTA] Busca local estagna e mais tempo não ajuda

Execução de `a/instance_0010` com 5 s (duas vezes) e com 30 s: **15,2759 nos três casos**. O tempo extra é inteiramente desperdiçado.

Causas identificadas:
- `improve` (`:205-252`) é *first-improvement* com vizinhanças de **um** corredor (remover, adicionar, trocar 1×1). Em `a/0010` a melhor solução usa 98 corredores e a nossa usa 29 — são regimes completamente diferentes, e a transição exige dezenas de movimentos que individualmente pioram a razão.
- A perturbação do passo 4 (`:302-312`) mexe em apenas 1 a 3 corredores e sempre a partir de `best` — força insuficiente para sair do vale de atração.
- O aceite é apenas por melhoria estrita (`result[0] > best[0]`), sem critério de aceitação de pioras (sem simulated annealing, sem lista tabu).
- Mesmo quando todos os corredores do ótimo estão no pool (`a/0013`, `b/0015`, `b/0008`, `x/0007`), a solução encontrada usa 1 corredor a mais que a melhor conhecida — sinal claro de ótimo local.

**O que corrigir:** perturbação com força adaptativa (crescente quando não há melhoria), aceitação de pioras controlada (SA/Late Acceptance), reinícios a partir de diferentes valores de k, e vizinhança "trocar 2 por 1" para reduzir o número de corredores.

### 1.6 [MÉDIA] Construção passo a passo para em platôs

`build_step_by_step` (`:176-202`) só adiciona um corredor se ele **sozinho** aumentar o total coletado (`if total > best_total`). Se os pedidos precisarem de itens de dois corredores ao mesmo tempo, nenhum corredor isolado aumenta o total e a construção termina imediatamente.

Contraexemplo executado: 1 pedido {item0: 5, item1: 5}, corredor 0 tem só item0, corredor 1 tem só item1. `build_step_by_step(...)` devolve **`None`**. (A instância é resolvida pelo passo 1, mas o passo 2 é inútil em casos assim e, em instâncias reais, para cedo demais.)

Adicionalmente, a construção usa o critério "total", não "razão" (ver 1.3), e cada iteração custa `|candidatos| × pick_orders` — muito caro em Python.

### 1.7 [MÉDIA] Sem solução factível, o tempo restante é jogado fora

`while time.time() < end_time and best[0][0] == 1:` (`:302`). Se até o passo 3 nenhuma solução factível foi encontrada (exatamente o caso de 1.1), o passo 4 **não roda** e o solver termina antes do prazo, retornando `None` (`:315-316`). É justamente o caso em que mais se precisaria de busca.

### 1.8 [MÉDIA] Ranking estático e métrica `help`

`help[a] = Σ min(estoque_a[i], demanda_total[i])` (`:142-148`) é calculado uma única vez e não considera:
- **sobreposição**: dois corredores com os mesmos itens recebem nota alta, mas juntos agregam pouco;
- o `UB`: a demanda total de todos os pedidos é muito maior que o `UB`, então a métrica favorece corredores para itens que nem caberão na wave.

O comentário "Funciona melhor do que olhar só o tamanho do estoque" não tem experimento registrado que o comprove.

### 1.9 [MÉDIA] Controle de tempo

- `evaluate(ranking)` com **todos** os corredores (`:272`) roda incondicionalmente, fora de qualquer verificação de prazo. Em instâncias grandes isso pode estourar o limite. Na maior instância (`x/0014`) com limite de 2 s o solver terminou em 2,03 s — aceitável aqui, mas não há garantia.
- O tempo de leitura da instância e inicialização do Python não é descontado; as verificações de prazo ocorrem só **entre** avaliações, não dentro delas.
- Usa `time.time()` (relógio de parede, sujeito a ajustes de NTP); o correto para medir duração é `time.monotonic()`/`time.perf_counter()`.
- Em `improve`, o `break` do laço interno de troca (`:240-241`) só sai do laço de `c`; o laço externo continua iterando `a` e checando o tempo a cada volta (desperdício pequeno, mas lógica confusa).
- A divisão de tempo entre os inícios do passo 3 (`:294`) é feita, mas os passos 1 e 2 usam frações fixas (25 % e 60 %) calibradas para 5 s; a competição usa 10 min.

### 1.10 [BAIXA] Eficiência

- `sum(orders[o].values())` é recalculado a cada chamada de `pick_orders` (`:84`) e a cada ordenação — deveria ser pré-computado uma vez.
- `stock_of` reconstrói o dicionário de estoque do zero a cada avaliação; não há avaliação incremental (adicionar/remover um corredor deveria custar só os itens daquele corredor).
- `kept.remove(a)` em lista (`:121`) é O(n), resultando em O(n²) na remoção.
- `numpy` está em `requirements.txt` mas o solver não o usa; toda a busca roda em Python puro, single-thread, enquanto a máquina de avaliação oficial tem 8 vCPUs.
- `drop_useless_aisles` remove corredores em ordem fixa (do menor para o maior estoque) — é uma heurística de cobertura; a ordem pode deixar corredores redundantes que outra ordem eliminaria.

### 1.11 [BAIXA] Detalhes de implementação

- `start.append(dice.choice(candidates))` (`:308`) pode sortear um corredor já presente; o `set` posterior (`:309`) o descarta silenciosamente, reduzindo a força real da perturbação.
- Semente fixa (`random.Random(1)`, `:301`), mas o resultado continua dependente do tempo/máquina (o número de iterações varia), então a "reprodutibilidade" é ilusória.
- `focus_on` altera estado interno do objeto (`self.active_orders`) — avaliações feitas antes e depois dessa chamada usam conjuntos de pedidos diferentes. Hoje é correto (o pool contém `best[2]`), mas é um efeito colateral frágil: qualquer uso futuro de corredores fora do pool gera avaliações erradas sem aviso.
- Mensagem "Não achei solução válida." vai para **stdout** e "Erro na entrada..." para stderr; mensagens de erro deveriam ir todas para stderr.
- Nenhuma auto-validação antes de `save`: o solver não confere a factibilidade da própria resposta.

---

## 2. Script de avaliação (`scripts/avaliar.py`)

| Linha | Problema | Consequência |
|---|---|---|
| `:123`, `:127-129` | `args.cmd.format(...)` + `shell=True` sem aspas nos caminhos | Caminhos com espaço quebram; injeção de comandos via nome de arquivo |
| `:127-132` | Em `TimeoutExpired`, só o processo do shell é morto | Dependendo do `sh`, o solver filho pode continuar rodando em segundo plano |
| `:128`, `:141` | `stdout`/`stderr` do solver capturados e descartados | Quando o solver falha, o CSV diz só "solver saiu com código 1", sem o motivo |
| `:122` | Apaga a solução existente antes de rodar o solver | Uma solução anterior melhor é perdida (não há "guardar a melhor") |
| `:145-148` | Checker roda sem `timeout` | Um checker travado trava a avaliação inteira |
| `:46` | Fallback `pasta_sol / instancia.name` | Com `solucoes/` "plana", a solução de `a/instance_0001` pode ser usada para `b/instance_0001` (o próprio docstring de `carregar_melhores` alerta que o nome sozinho não basta) |
| `:28`, `:68` | Regex `NUM` não aceita `inf`/`nan` | Resultado degenerado é marcado como "infactível/erro" sem distinção |
| `:153` | `obs = "infactível/erro"` | Não diferencia "infactível" de "checker quebrou" |
| `:158`, `:184` | Gap médio inclui infactíveis (gap 100 %) e é a única métrica-resumo | A competição pontua por **ranking** (`R − n_better`), não por gap; o resumo não reflete a métrica real |
| `:180-186` | `soma_obj` soma todas as instâncias, `soma_best` só as que têm referência | Razão distorcida se faltar referência para alguma instância |
| `:101` | Saída padrão `resultados/resultados.csv` | Cada execução sobrescreve o arquivo anterior sem aviso (hoje o arquivo está não rastreado no git) |
| `:190-191` | CSV com `;` mas decimais com `.` | Excel/LibreOffice em pt-BR interpretam errado os números |
| `:117`, `:165` | `tempo_s` vazio quando sem `--cmd` | Explica por que `pool80_corrigido.csv` não tem tempos; mistura CSVs comparáveis e não comparáveis |

---

## 3. Validador (`checker.py`)

1. **O validador "oficial" foi modificado** no commit `158d58f` (docstrings em português + newline final). As mudanças são cosméticas, mas o arquivo deixa de ser byte a byte igual ao original, o que compromete a confiança de que é o mesmo validador usado pela organização. Recomenda-se manter o original intacto e documentar à parte.
2. Problemas herdados do original que afetam a avaliação local (não corrigir no checker, mas **cobrir no `avaliar.py` ou no solver**):
   - **Índices negativos são aceitos**: uma solução com pedido `-1` e corredor `-1` foi considerada factível (objetivo 2,0) — o Python indexa a partir do fim da lista.
   - Índices fora do intervalo geram `IndexError` (crash, não "infactível").
   - Solução com **zero corredores** gera `ZeroDivisionError`, porque a função objetivo é calculada **antes** de checar a factibilidade (`:100-101`).
   - Pedidos/corredores duplicados são removidos silenciosamente com `set` (`:48-49`).
3. **Inconsistências de leitura com o solver**:
   - O solver ignora linhas em branco (`src/solver.py:23`); o checker não (`readlines()` com índice fixo). Uma instância com linha em branco é lida corretamente pelo solver e errada pelo checker.
   - Item repetido na mesma linha: o solver rejeita; o checker sobrescreve com o último valor.

---

## 4. Metodologia experimental e resultados

### 4.1 O parâmetro adotado contradiz os próprios experimentos

Gap médio recalculado a partir dos CSVs versionados:

| Arquivo | Gap médio | Piores instâncias |
|---|---|---|
| `pool80_corrigido.csv` | **1,22 %** | a/0010 (11,72), b/0012 (6,75), a/0011 (6,17) |
| `pool100.csv` | 1,30 % | a/0010 (11,93), b/0012 (6,75), a/0011 (6,46) |
| `baseline.csv` | 1,39 % | a/0010 (11,72), a/0011 (8,01), b/0012 (6,75) |
| `pool120.csv` | 1,46 % | a/0010 (11,93), b/0015 (10,92), b/0012 (6,75) |
| `pool60.csv` | 1,60 % | a/0010 (22,75), a/0011 (14,08), b/0012 (6,75) |
| `pool140.csv` | 1,68 % | b/0015 (11,6), a/0010 (10,73), b/0008 (7,33) |
| `resultados.csv` (atual, não versionado) | **1,83 %** | b/0015 (11,6), a/0010 (10,73), a/0013 (7,75) |

O código usa `POOL_SIZE = 140`, que é o **pior** pool testado e pior até que o baseline. O commit `ab29c5a` afirma "gap médio de 11 para 2 %", mas o estado atual está pior que o baseline registrado.

### 4.2 Problemas de método

- **Tempo de teste ≠ tempo real**: todos os experimentos usam 5 s; a competição dá **10 min** por instância. Parâmetros (pool, frações de tempo 25 %/60 %) calibrados para 5 s não necessariamente valem para 600 s — e, pelo item 1.5, o solver nem aproveita tempo extra.
- **Execução única, sem repetição nem variação de semente**: diferenças de 0,1–0,4 p.p. entre pools podem ser ruído (a busca depende do tempo de parede e, portanto, da carga da máquina). Faltam média/desvio sobre várias execuções.
- **CSVs gerados em sistemas diferentes**: os versionados usam `a\instance_0001.txt` (Windows) e o atual usa `a/instance_0001.txt` (Linux), o que impede comparação automática direta.
- **Sem registro** de qual commit/parâmetro gerou cada CSV, nem da máquina utilizada.
- O nome `pool80_corrigido.csv` sugere uma correção, mas não há explicação do que foi corrigido; ele não tem tempos (gerado sem `--cmd`).

### 4.3 Soluções sobrescritas

O working tree tem 10 arquivos de `solucoes/` modificados. Como `avaliar.py --cmd` apaga e regenera as soluções, e o resultado atual (1,83 %) é pior que os anteriores, **soluções melhores podem ter sido substituídas por piores** — commitar o estado atual pioraria o repositório. Recomenda-se um processo de "manter a melhor solução já encontrada por instância".

---

## 5. Documentação (`README.md`, `requirements.txt`)

- **Versão do Python incorreta**: o README (alteração não commitada) diz Python **3.15.3**; o `.venv` do projeto usa **3.13.15**.
- A frase "ferramentas que já vem definidas no `requirements.txt`" é falsa para Python e git, que não estão (nem podem estar) no `requirements.txt`.
- A tabela de versões está logo após um bloco `> [!NOTE]`, sem linha em branco e sem o prefixo `>`; na maioria dos renderizadores ela não será exibida como tabela dentro da nota (provavelmente vira texto da citação ou quebra a nota).
- Estrutura do repositório desatualizada: `src/` é descrito como "(parser, solver, etc.)", mas o parser foi removido (`7336eb8`); `resultados/` e `solucoes_teste/` não aparecem.
- Descrição do problema imprecisa: "agrupamento e **roteamento** de pedidos". O desafio é **seleção** de pedidos e corredores (maximizar unidades/corredor); não há roteamento.
- Instrução `git checkout dev`, enquanto o trabalho atual está em `matheus` — não há explicação do fluxo de branches.
- Não menciona que o regulamento oficial exige **Java 17** (seção 2.5/4 de `docs/pt_challenge_rules.pdf`) nem o limite de **10 min**; se a disciplina permite Python, isso deveria estar explícito.
- `requirements.txt` fixa `numpy==2.5.5`, usado somente pelo checker; vale documentar isso.

---

## 6. Higiene do repositório e processo

- **Arquivos gerados versionados**: 50 arquivos em `solucoes/` e 250 em `solucoes_teste/` (5 pools × 50). Aumentam o repositório e geram diffs enormes (o working tree atual tem +2.754/−3.031 linhas só de soluções).
- `resultados/resultados.csv` é saída padrão do script e não está nem versionado nem no `.gitignore`.
- **Mensagem de commit de merge** (`30f5326`) contém o template do git (`# Please enter a commit message...`) — mensagem não editada.
- Mensagens de commit misturam padrões (`fix:`, `feat:`, `[feat] -`, texto livre).
- **Não há testes automatizados**: nenhum teste para `read_instance`, `pick_orders`, `drop_useless_aisles` ou para o parsing do `avaliar.py`. Os contraexemplos deste documento (seções 1.1, 1.2, 1.6 e 3) são candidatos naturais a testes de regressão.
- Não há CI rodando o checker sobre as soluções versionadas.

---

## 7. Prioridade sugerida de correções

1. **Garantir factibilidade com `LB`** (1.1) e **usar o tempo restante quando não houver solução factível** (1.7) — protege contra 0 ponto em instâncias.
2. **Rever `POOL_SIZE`** com base nos próprios dados (1.4, 4.1) — no mínimo voltar para 80/100 ou torná-lo adaptativo.
3. **Melhorar a seleção de pedidos** (1.2) — afeta a qualidade de todas as avaliações.
4. **Fortalecer a busca** (1.5): perturbação adaptativa, aceitação de pioras, ou reformular via Dinkelbach (1.3).
5. **Refazer a metodologia de teste** (4.2): rodar com o tempo real ou pelo menos com vários tempos, repetir execuções, registrar commit/parâmetros, guardar a melhor solução por instância.
6. **Robustecer `avaliar.py`** (seção 2) e validar índices/duplicatas antes de chamar o checker (seção 3).
7. **Restaurar o `checker.py` original** e corrigir o README (seções 3 e 5).
8. Higiene: parar de versionar saídas geradas, adicionar testes de regressão.

---

## Apêndice — reprodução dos testes

Os contraexemplos foram executados com `.venv/bin/python src/solver.py <instância> <saída> 1` e validados com `checker.py`, sempre com arquivos fora do repositório.

| Teste | Instância | Esperado | Obtido |
|---|---|---|---|
| LB = UB (subset-sum) | ver 1.1 | objetivo 4,0 | "Não achei solução válida." |
| Guloso bloqueante | `3 2 1` / `2 0 2 1 1` / `2 0 1 1 1` / `2 0 1 1 1` / `2 0 2 1 2` / `1 10` | 4,0 | 3,0 |
| Platô na construção | `1 2 2` / `2 0 5 1 5` / `1 0 5` / `1 1 5` / `1 10` | construção encontra {0,1} | `build_step_by_step` → `None` |
| Checker, índice negativo | solução `1 / -1 / 1 / -1` na instância "guloso" | infactível | factível, objetivo 2,0 |
| Checker, zero corredores | solução `0 / 0` | infactível | `ZeroDivisionError` |
| Estagnação | `a/instance_0010`, 5 s ×2 e 30 s | melhora com mais tempo | 15,2759 nas três execuções |
| Avaliação das soluções atuais | `scripts/avaliar.py --saida <tmp>` | — | 50/50 factíveis, gap médio 1,83 % |
