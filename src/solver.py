# Solver do Wave Order Picking.
# Dado um conjunto de corredores, escolher os pedidos é fácil (pega os maiores
# que ainda cabem). O difícil é escolher QUAIS corredores visitar, então o
# código vai montando e mexendo nesse conjunto: coloca, tira, troca, e fica
# com o que der mais itens por corredor.
#
# Uso:
#   python src/solver.py datasets/a/instance_0001.txt solucoes/a/instance_0001.txt
#   python src/solver.py <instance> <output> <seconds>     (padrão: 10 segundos)

import os
import random
import sys
import time

POOL_SIZE = 140  # quantos corredores candidatos a gente considera


def read_instance(path):
    """Lê e valida uma instância no formato oficial."""
    try:
        with open(path, encoding="utf-8-sig") as file:
            lines = [line.split() for line in file if line.strip()]
    except OSError as exc:
        raise ValueError(f"Não foi possível ler a instância {path}: {exc}") from exc

    if not lines or len(lines[0]) != 3:
        raise ValueError("A primeira linha deve conter pedidos, itens e corredores.")
    try:
        n_orders, n_items, n_aisles = map(int, lines[0])
    except ValueError as exc:
        raise ValueError("Dimensões da instância devem ser inteiros.") from exc
    if min(n_orders, n_items, n_aisles) <= 0:
        raise ValueError("A instância deve ter pedidos, itens e corredores positivos.")
    expected = 1 + n_orders + n_aisles + 1
    if len(lines) != expected:
        raise ValueError(f"Esperadas {expected} linhas não vazias; encontradas {len(lines)}.")

    def read_line(tokens, label):
        """Valida os pares de item e quantidade de um pedido ou corredor."""
        try:
            count = int(tokens[0])
            if count < 0 or len(tokens) != 1 + 2 * count:
                raise ValueError
            result = {}
            for k in range(count):
                item, amount = int(tokens[1 + 2*k]), int(tokens[2 + 2*k])
                if not 0 <= item < n_items or amount <= 0 or item in result:
                    raise ValueError
                result[item] = amount
            return result
        except (ValueError, IndexError) as exc:
            raise ValueError(f"Linha inválida para {label}: {' '.join(tokens)}") from exc

    orders = [read_line(lines[1+i], f"pedido {i}") for i in range(n_orders)]
    offset = 1 + n_orders
    aisles = [read_line(lines[offset+i], f"corredor {i}") for i in range(n_aisles)]
    try:
        if len(lines[-1]) != 2:
            raise ValueError
        lb, ub = map(int, lines[-1])
        if lb < 0 or ub < lb:
            raise ValueError
    except ValueError as exc:
        raise ValueError("Limites da wave inválidos; esperado 0 <= LB <= UB.") from exc
    return orders, aisles, lb, ub


def stock_of(aisles, chosen):
    """Soma o estoque dos corredores escolhidos."""
    stock = {}
    for a in chosen:
        for item, amount in aisles[a].items():
            stock[item] = stock.get(item, 0) + amount
    return stock


def pick_orders(orders, aisles, chosen, order_ranking, ub):
    """Com esses corredores, pega os pedidos que couberem (maiores primeiro)."""
    stock = stock_of(aisles, chosen)
    picked = []
    total = 0
    for o in order_ranking:
        size = sum(orders[o].values())
        if total + size > ub:
            continue
        fits = True
        for item, amount in orders[o].items():
            if stock.get(item, 0) < amount:
                fits = False
                break
        if fits:
            for item, amount in orders[o].items():
                stock[item] -= amount
            picked.append(o)
            total += size
    return picked, total


def drop_useless_aisles(orders, aisles, chosen, picked):
    """Tira os corredores que não fazem falta para os pedidos escolhidos."""
    needed = {}
    for o in picked:
        for item, amount in orders[o].items():
            needed[item] = needed.get(item, 0) + amount

    stock = stock_of(aisles, chosen)
    kept = list(chosen)
    # tenta tirar primeiro os corredores com menos itens
    for a in sorted(chosen, key=lambda a: sum(aisles[a].values())):
        if len(kept) == 1:
            break
        can_drop = True
        for item, amount in aisles[a].items():
            if stock[item] - amount < needed.get(item, 0):
                can_drop = False
                break
        if can_drop:
            for item, amount in aisles[a].items():
                stock[item] -= amount
            kept.remove(a)
    return kept


class Problem:
    """Guarda os dados da instância e sabe avaliar um conjunto de corredores."""

    def __init__(self, path):
        """Carrega a instância e ordena os pedidos e corredores para a busca."""
        self.orders, self.aisles, self.lb, self.ub = read_instance(path)

        # pedidos maiores primeiro
        self.order_ranking = sorted(range(len(self.orders)),
                                    key=lambda o: -sum(self.orders[o].values()))

        # Quanto cada corredor ajuda a atender a demanda total de cada item.
        # (Funciona melhor do que olhar só o tamanho do estoque do corredor.)
        demand = {}
        for order in self.orders:
            for item, amount in order.items():
                demand[item] = demand.get(item, 0) + amount
        self.help = []
        for aisle in self.aisles:
            value = 0
            for item, amount in aisle.items():
                value += min(amount, demand.get(item, 0))
            self.help.append(value)
        self.aisle_ranking = sorted(range(len(self.aisles)), key=lambda a: -self.help[a])
        self.active_orders = self.order_ranking

    def focus_on(self, pool):
        """Passa a olhar só os pedidos que os corredores do 'pool' conseguem atender.
        (Fica mais rápido. Só vale se a gente só usar corredores desse pool.)"""
        stock = stock_of(self.aisles, pool)
        self.active_orders = []
        for o in self.order_ranking:
            ok = True
            for item, amount in self.orders[o].items():
                if stock.get(item, 0) < amount:
                    ok = False
                    break
            if ok:
                self.active_orders.append(o)

    def evaluate(self, chosen):
        """Devolve (nota, pedidos, corredores). Nota maior = melhor.
        Se não alcança o mínimo (lb), a nota é só a quantidade de itens."""
        picked, total = pick_orders(self.orders, self.aisles, chosen,
                                    self.active_orders, self.ub)
        if total < self.lb or len(picked) == 0:
            return (0, total), picked, list(chosen)
        kept = drop_useless_aisles(self.orders, self.aisles, chosen, picked)
        return (1, total / len(kept)), picked, kept


def build_step_by_step(problem, candidates, deadline):
    """Começa sem corredor nenhum e vai colocando, a cada passo, o corredor que
    mais aumenta os itens coletados. Guarda a melhor razão que passou por aqui."""
    chosen = []
    current_total = 0
    best = None
    while time.time() < deadline:
        best_total = current_total
        best_aisle = None
        for c in candidates:
            if c in chosen:
                continue
            if time.time() > deadline:
                break
            picked, total = pick_orders(problem.orders, problem.aisles, chosen + [c],
                                        problem.active_orders, problem.ub)
            if total > best_total:
                best_total = total
                best_aisle = c
        if best_aisle is None:
            break
        chosen.append(best_aisle)
        current_total = best_total
        result = problem.evaluate(chosen)
        if best is None or result[0] > best[0]:
            best = result
    return best


def improve(problem, start, candidates, deadline):
    """Mexe nos corredores (tirar, colocar, trocar) e fica com o primeiro que melhora."""
    best = problem.evaluate(start)
    while time.time() < deadline:
        chosen = best[2]
        found = None

        # 1) tirar um corredor
        if len(chosen) > 1:
            for a in chosen:
                if time.time() > deadline:
                    break
                result = problem.evaluate([x for x in chosen if x != a])
                if result[0] > best[0]:
                    found = result
                    break

        # 2) colocar um corredor
        if found is None:
            for c in candidates:
                if c in chosen:
                    continue
                if time.time() > deadline:
                    break
                result = problem.evaluate(chosen + [c])
                if result[0] > best[0]:
                    found = result
                    break

        # 3) trocar um corredor por outro
        if found is None:
            for a in chosen:
                for c in candidates:
                    if c in chosen:
                        continue
                    if time.time() > deadline:
                        break
                    result = problem.evaluate([x for x in chosen if x != a] + [c])
                    if result[0] > best[0]:
                        found = result
                        break
                if found is not None:
                    break

        if found is None:
            break
        best = found
    return best


def solve(path, seconds):
    """Busca uma onda dentro do tempo disponível e devolve a melhor solução factível encontrada."""
    start_time = time.time()
    problem = Problem(path)
    ranking = problem.aisle_ranking
    best = None

    # Passo 1: testa com os 1, 2, 3... melhores corredores (depois pula de 15% em 15%)
    sweep_deadline = start_time + seconds * 0.25
    k = 1
    while k <= len(ranking) and time.time() < sweep_deadline:
        result = problem.evaluate(ranking[:k])
        if best is None or result[0] > best[0]:
            best = result
        k = k + 1 if k < 20 else int(k * 1.15) + 1

    # garante uma resposta: tenta usar todos os corredores
    result = problem.evaluate(ranking)
    if best is None or result[0] > best[0]:
        best = result

    # Daqui pra frente a gente só mexe com os melhores corredores
    # (mais os que já estão na melhor resposta), e isso deixa tudo mais rápido.
    candidates = ranking[:POOL_SIZE]
    pool = list(set(candidates) | set(best[2]))
    problem.focus_on(pool)
    end_time = start_time + seconds

    # Passo 2: constrói uma resposta colocando um corredor de cada vez
    result = build_step_by_step(problem, candidates, start_time + seconds * 0.6)
    if result is not None and result[0] > best[0]:
        best = result

    # Passo 3: melhora o que achou, mexendo nos corredores (tirar, colocar, trocar)
    starts = [best[2]] + [[a] for a in ranking[:3]]
    for n, start in enumerate(starts):
        left = end_time - time.time()
        if left <= 0:
            break
        deadline = time.time() + left / (len(starts) - n)
        result = improve(problem, start, candidates, deadline)
        if result[0] > best[0]:
            best = result

    # Passo 4: se ainda sobrou tempo, chacoalha a melhor resposta (troca alguns
    # corredores por outros sorteados) e tenta melhorar de novo.
    dice = random.Random(1)
    while time.time() < end_time and best[0][0] == 1:
        start = list(best[2])
        for _ in range(dice.randint(1, 3)):
            if len(start) > 1 and dice.random() < 0.5:
                start.remove(dice.choice(start))
            else:
                start.append(dice.choice(candidates))
        start = list(set(start))
        result = improve(problem, start, candidates, end_time)
        if result[0] > best[0]:
            best = result

    score, picked, chosen = best
    if score[0] == 0:
        return None
    return score[1], picked, chosen


def save(path, picked, chosen):
    """Grava no formato do checker: qtd de pedidos, os pedidos, qtd de corredores, os corredores."""
    folder = os.path.dirname(path)
    if folder != "":
        os.makedirs(folder, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(f"{len(picked)}\n")
        for o in picked:
            f.write(f"{o}\n")
        f.write(f"{len(chosen)}\n")
        for a in chosen:
            f.write(f"{a}\n")


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Uso: python src/solver.py <instance> <output> [seconds]")
        sys.exit(1)

    try:
        seconds = float(sys.argv[3]) if len(sys.argv) > 3 else 10.0
        if seconds <= 0:
            raise ValueError("O limite de tempo deve ser positivo.")
        answer = solve(sys.argv[1], seconds)
    except (ValueError, OSError) as exc:
        print(f"Erro na entrada ou execução: {exc}", file=sys.stderr)
        sys.exit(2)
    if answer is None:
        print("Não achei solução válida.")
        sys.exit(1)

    ratio, picked, chosen = answer
    save(sys.argv[2], picked, chosen)
    print("Itens por corredor:", round(ratio, 4))

