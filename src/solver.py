# Solver do Wave Order Picking.
# Escolhe alguns corredores, pega os pedidos que cabem neles
# e vê quanto dá de itens por corredor. Testa com mais corredores
# e fica com a melhor. No final tenta tirar corredores que sobram.
#
# Uso:
#   python src/solver.py datasets/a/instance_0001.txt solucoes/a/instance_0001.txt
#   python src/solver.py <instancia> <saida> <segundos>     (padrão: 10 segundos)

import os
import sys
import time


def ler_instancia(arquivo):
    """Lê o arquivo. Cada pedido e cada corredor vira um dicionário {item: quantidade}."""
    linhas = open(arquivo).read().split("\n")
    n_pedidos, n_itens, n_corredores = map(int, linhas[0].split())

    def ler_linha(texto):
        numeros = list(map(int, texto.split()))
        dic = {}
        for i in range(numeros[0]):
            item = numeros[1 + 2 * i]
            qtd = numeros[2 + 2 * i]
            dic[item] = qtd
        return dic

    pedidos = []
    for i in range(n_pedidos):
        pedidos.append(ler_linha(linhas[1 + i]))

    corredores = []
    for i in range(n_corredores):
        corredores.append(ler_linha(linhas[1 + n_pedidos + i]))

    minimo, maximo = map(int, linhas[1 + n_pedidos + n_corredores].split())
    return pedidos, corredores, minimo, maximo


def estoque_dos(corredores, lista):
    """Soma o estoque dos corredores da lista."""
    estoque = {}
    for c in lista:
        for item, qtd in corredores[c].items():
            estoque[item] = estoque.get(item, 0) + qtd
    return estoque


def escolher_pedidos(pedidos, corredores, lista, ordem, maximo):
    """Com esses corredores, pega os pedidos que couberem (sem passar do máximo)."""
    estoque = estoque_dos(corredores, lista)
    escolhidos = []
    total = 0
    for p in ordem:
        tamanho = sum(pedidos[p].values())
        if total + tamanho > maximo:
            continue
        cabe = True
        for item, qtd in pedidos[p].items():
            if estoque.get(item, 0) < qtd:
                cabe = False
                break
        if cabe:
            for item, qtd in pedidos[p].items():
                estoque[item] -= qtd
            escolhidos.append(p)
            total += tamanho
    return escolhidos, total


def tirar_corredores_sobrando(pedidos, corredores, lista, escolhidos):
    """Tira os corredores que não fazem falta para os pedidos escolhidos."""
    precisa = {}
    for p in escolhidos:
        for item, qtd in pedidos[p].items():
            precisa[item] = precisa.get(item, 0) + qtd

    estoque = estoque_dos(corredores, lista)
    ficam = list(lista)
    # tenta tirar primeiro os corredores com menos itens
    for c in sorted(lista, key=lambda c: sum(corredores[c].values())):
        if len(ficam) == 1:
            break
        pode_tirar = True
        for item, qtd in corredores[c].items():
            if estoque[item] - qtd < precisa.get(item, 0):
                pode_tirar = False
                break
        if pode_tirar:
            for item, qtd in corredores[c].items():
                estoque[item] -= qtd
            ficam.remove(c)
    return ficam


def avaliar(pedidos, corredores, lista, ordem, minimo, maximo):
    """Testa uma lista de corredores. Devolve (razão, pedidos, corredores) ou None se não der."""
    escolhidos, total = escolher_pedidos(pedidos, corredores, lista, ordem, maximo)
    if total < minimo or len(escolhidos) == 0:
        return None
    lista = tirar_corredores_sobrando(pedidos, corredores, lista, escolhidos)
    return total / len(lista), escolhidos, lista


def resolver(arquivo, segundos):
    inicio = time.time()
    pedidos, corredores, minimo, maximo = ler_instancia(arquivo)

    # pedidos maiores primeiro, corredores mais cheios primeiro
    ordem = sorted(range(len(pedidos)), key=lambda p: -sum(pedidos[p].values()))
    ranking = sorted(range(len(corredores)), key=lambda c: -sum(corredores[c].values()))

    melhor = None  # (razão, pedidos, corredores)

    # Passo 1: testa com 1 corredor, 2, 3... (depois de 20, pula de 15% em 15%)
    k = 1
    while k <= len(ranking) and time.time() - inicio < segundos / 2:
        resultado = avaliar(pedidos, corredores, ranking[:k], ordem, minimo, maximo)
        if resultado is not None and (melhor is None or resultado[0] > melhor[0]):
            melhor = resultado
        if k < 20:
            k = k + 1
        else:
            k = int(k * 1.15) + 1

    # garante uma resposta: tenta usar todos os corredores
    resultado = avaliar(pedidos, corredores, ranking, ordem, minimo, maximo)
    if resultado is not None and (melhor is None or resultado[0] > melhor[0]):
        melhor = resultado

    if melhor is None:
        return None

    # Passo 2: tenta tirar um corredor de cada vez e ver se melhora
    mudou = True
    while mudou and time.time() - inicio < segundos:
        mudou = False
        for c in list(melhor[2]):
            if len(melhor[2]) == 1 or time.time() - inicio > segundos:
                break
            sem_c = [x for x in melhor[2] if x != c]
            resultado = avaliar(pedidos, corredores, sem_c, ordem, minimo, maximo)
            if resultado is not None and resultado[0] >= melhor[0] and len(resultado[2]) < len(melhor[2]):
                melhor = resultado
                mudou = True
                break

    return melhor


def salvar(arquivo, pedidos, corredores):
    """Grava no formato do checker: qtd de pedidos, os pedidos, qtd de corredores, os corredores."""
    pasta = os.path.dirname(arquivo)
    if pasta != "":
        os.makedirs(pasta, exist_ok=True)
    f = open(arquivo, "w")
    f.write(str(len(pedidos)) + "\n")
    for p in pedidos:
        f.write(str(p) + "\n")
    f.write(str(len(corredores)) + "\n")
    for c in corredores:
        f.write(str(c) + "\n")
    f.close()


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Uso: python src/solver.py <instancia> <saida> [segundos]")
        sys.exit(1)

    segundos = 10
    if len(sys.argv) > 3:
        segundos = float(sys.argv[3])

    melhor = resolver(sys.argv[1], segundos)
    if melhor is None:
        print("Não achei solução válida.")
        sys.exit(1)

    razao, pedidos, corredores = melhor
    salvar(sys.argv[2], pedidos, corredores)
    print("Itens por corredor:", round(razao, 4))