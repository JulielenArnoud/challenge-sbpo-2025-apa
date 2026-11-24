"""
Solver simples (heurística gulosa + busca local) para o Wave Order Picking.

Ideia em uma frase: escolher um conjunto de corredores e, com ele, pegar o
máximo de itens possível; depois tentar tirar corredores para a razão
(itens coletados / corredores visitados) subir.

Uso:
    python src/solver.py datasets/a/instance_0001.txt solucoes/a/instance_0001.txt
    python src/solver.py <instancia> <saida> [segundos]      (padrão: 10 s)
"""
import os
import sys
import time


def ler_instancia(caminho):
    linhas = open(caminho).read().split("\n")
    o, i, a = map(int, linhas[0].split())

    def ler_linha(txt):
        n = list(map(int, txt.split()))
        return {n[1 + 2 * k]: n[2 + 2 * k] for k in range(n[0])}

    pedidos = [ler_linha(linhas[1 + j]) for j in range(o)]
    corredores = [ler_linha(linhas[1 + o + j]) for j in range(a)]
    lb, ub = map(int, linhas[1 + o + a].split())
    return pedidos, corredores, lb, ub


def escolher_pedidos(corredores_escolhidos, pedidos, ordem, corredores, ub):
    """Dado um conjunto de corredores, pega pedidos (maiores primeiro) enquanto couber."""
    estoque = {}
    for c in corredores_escolhidos:
        for item, qtd in corredores[c].items():
            estoque[item] = estoque.get(item, 0) + qtd

    escolhidos, total = [], 0
    for p in ordem:
        ped = pedidos[p]
        tam = sum(ped.values())
        if total + tam > ub:
            continue
        if all(estoque.get(item, 0) >= qtd for item, qtd in ped.items()):
            for item, qtd in ped.items():
                estoque[item] -= qtd
            escolhidos.append(p)
            total += tam
    return escolhidos, total


def corredores_necessarios(escolhidos, corredores_escolhidos, pedidos, corredores):
    """Tira corredores que não fazem falta para atender os pedidos escolhidos."""
    falta = {}
    for p in escolhidos:
        for item, qtd in pedidos[p].items():
            falta[item] = falta.get(item, 0) + qtd
    estoque = {}
    for c in corredores_escolhidos:
        for item, qtd in corredores[c].items():
            estoque[item] = estoque.get(item, 0) + qtd

    mantidos = list(corredores_escolhidos)
    # tenta tirar primeiro os corredores com menos itens
    for c in sorted(corredores_escolhidos, key=lambda c: sum(corredores[c].values())):
        if len(mantidos) == 1:
            break
        if all(estoque.get(item, 0) - q >= falta.get(item, 0) for item, q in corredores[c].items()
               if item in falta):
            for item, q in corredores[c].items():
                estoque[item] -= q
            mantidos.remove(c)
    return mantidos


def resolver(caminho, limite_s=10):
    inicio = time.time()
    pedidos, corredores, lb, ub = ler_instancia(caminho)

    ordem = sorted(range(len(pedidos)), key=lambda p: -sum(pedidos[p].values()))
    # corredores mais "cheios" primeiro
    ranking = sorted(range(len(corredores)), key=lambda c: -sum(corredores[c].values()))

    melhor = (0, None, None)  # (razao, pedidos, corredores)

    def testar(cors):
        nonlocal melhor
        escolhidos, total = escolher_pedidos(cors, pedidos, ordem, corredores, ub)
        if total < lb or not escolhidos:
            return None
        cors = corredores_necessarios(escolhidos, cors, pedidos, corredores)
        razao = total / len(cors)
        if razao > melhor[0]:
            melhor = (razao, escolhidos, cors)
        return razao

    # 1) testa conjuntos de k corredores (os k mais cheios), com k crescendo
    k = 1
    while k <= len(ranking) and time.time() - inicio < limite_s * 0.5:
        testar(ranking[:k])
        k = k + 1 if k < 20 else int(k * 1.15) + 1
    testar(ranking)  # todos os corredores (garante achar algo factível)

    # 2) busca local: tenta tirar um corredor ou trocar por outro de fora
    if melhor[1] is not None:
        atual = list(melhor[2])
        while time.time() - inicio < limite_s:
            melhorou = False
            for c in list(atual):
                if time.time() - inicio >= limite_s:
                    break
                if len(atual) > 1:
                    r = testar([x for x in atual if x != c])
                    if r is not None and r >= melhor[0] and len(melhor[2]) < len(atual):
                        atual = list(melhor[2])
                        melhorou = True
                        break
            if not melhorou:
                break

    return melhor


def salvar(melhor, saida):
    _, escolhidos, cors = melhor
    os.makedirs(os.path.dirname(saida) or ".", exist_ok=True)
    with open(saida, "w") as f:
        f.write(f"{len(escolhidos)}\n")
        f.writelines(f"{p}\n" for p in escolhidos)
        f.write(f"{len(cors)}\n")
        f.writelines(f"{c}\n" for c in cors)


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit("Uso: python src/solver.py <instancia> <saida> [segundos]")
    limite = float(sys.argv[3]) if len(sys.argv) > 3 else 10
    resultado = resolver(sys.argv[1], limite)
    if resultado[1] is None:
        sys.exit("Não achei solução factível.")
    salvar(resultado, sys.argv[2])
    print(f"Razão (itens / corredores): {resultado[0]:.4f}")
