#!/usr/bin/env python3
"""
Avaliação em lote das soluções com o checker.py oficial (SBPO 2025).

Para cada instância em datasets/, procura a solução correspondente, roda
`python checker.py <instancia> <solucao>`, extrai o valor da função objetivo,
compara com best_solutions/best_objectives.csv e salva resultados/*.csv.

Uso (na raiz do repositório):
    python scripts/avaliar.py
    python scripts/avaliar.py --subconjunto a
    python scripts/avaliar.py --solucoes minha_pasta --saida resultados/guloso.csv
    python scripts/avaliar.py --cmd "java -jar solver.jar {instancia} {solucao}"

Se --cmd for passado, o script primeiro roda o solver em cada instância
(medindo o tempo) e depois valida com o checker.
Se o formato de saída do checker for diferente do esperado, use --verbose
para ver o texto bruto e ajuste a função extrair_resultado().
"""
import argparse
import csv
import re
import subprocess
import sys
import time
from pathlib import Path

NUM = r"[-+]?\d+(?:[.,]\d+)?(?:[eE][-+]?\d+)?"


def achar_instancias(pasta, subconjunto):
    """Lista as instâncias da pasta, filtrando pelo subconjunto quando informado."""
    base = Path(pasta)
    if subconjunto:
        base = base / subconjunto
    arquivos = sorted(base.rglob("instance_*.txt"))
    if not arquivos:
        arquivos = sorted(base.rglob("*.txt"))
    return arquivos


def achar_solucao(pasta_sol, instancia, pasta_inst):
    """Procura solucoes/<subconjunto>/<nome> e depois solucoes/<nome>."""
    pasta_sol = Path(pasta_sol)
    relativo = instancia.relative_to(pasta_inst)
    candidatos = [pasta_sol / relativo, pasta_sol / instancia.name]
    for c in candidatos:
        if c.exists():
            return c
    return None


def para_float(texto):
    """Converte um número escrito com vírgula ou ponto decimal."""
    return float(texto.replace(",", "."))


def extrair_resultado(saida, returncode):
    """Devolve (factivel, objetivo) lendo a saída exata do checker oficial:
        Is solution feasible: True|False
        Objective function value: <numero>   (só se factível)
    """
    if returncode != 0:
        return False, 0.0
    m_fact = re.search(r"Is solution feasible:\s*(True|False)", saida)
    if not m_fact or m_fact.group(1) != "True":
        return False, 0.0
    m_obj = re.search(r"Objective function value:\s*(" + NUM + ")", saida)
    if not m_obj:
        return False, 0.0
    return True, para_float(m_obj.group(1))


def carregar_melhores(caminho):
    """Lê best_objectives.csv (colunas: dataset,instance,best_objective).
    Retorna {(dataset, nome_sem_extensao): valor}. O nome sozinho NÃO basta,
    porque instance_0001 existe em a, b e x."""
    caminho = Path(caminho)
    if not caminho.exists():
        print(f"[aviso] {caminho} não encontrado; gap não será calculado.")
        return {}
    melhores = {}
    with caminho.open(newline="", encoding="utf-8-sig") as f:
        for linha in csv.DictReader(f):
            try:
                chave = (linha["dataset"].strip().lower(), Path(linha["instance"].strip()).stem.lower())
                melhores[chave] = para_float(linha["best_objective"].strip())
            except (KeyError, ValueError):
                continue
    return melhores


def main():
    """Avalia as soluções, compara os objetivos com as referências e grava o relatório em CSV."""
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--instancias", default="datasets")
    ap.add_argument("--subconjunto", default=None, help="ex.: a, b ou x")
    ap.add_argument("--solucoes", default="solucoes")
    ap.add_argument("--checker", default="checker.py")
    ap.add_argument("--best", default="best_solutions/best_objectives.csv")
    ap.add_argument("--saida", default="resultados/resultados.csv")
    ap.add_argument("--cmd", default=None, help="comando do solver com {instancia} e {solucao}")
    ap.add_argument("--timeout", type=int, default=600, help="timeout do solver (s)")
    ap.add_argument("--verbose", action="store_true", help="mostra a saída bruta do checker")
    args = ap.parse_args()

    instancias = achar_instancias(args.instancias, args.subconjunto)
    if not instancias:
        sys.exit(f"Nenhuma instância encontrada em {args.instancias}")
    melhores = carregar_melhores(args.best)

    linhas = []
    for inst in instancias:
        nome = inst.stem
        rel = inst.relative_to(args.instancias)
        solucao = Path(args.solucoes) / rel
        tempo = ""

        if args.cmd:
            solucao.parent.mkdir(parents=True, exist_ok=True)
            # Evita validar uma resposta antiga se o solver falhar ou expirar.
            solucao.unlink(missing_ok=True)
            comando = args.cmd.format(instancia=str(inst), solucao=str(solucao))
            ini = time.time()
            codigo_solver = None
            try:
                proc_solver = subprocess.run(
                    comando, shell=True, timeout=args.timeout, capture_output=True, text=True
                )
                codigo_solver = proc_solver.returncode
            except subprocess.TimeoutExpired:
                print(f"[timeout] {nome}")
            tempo = round(time.time() - ini, 2)
        else:
            achada = achar_solucao(args.solucoes, inst, args.instancias)
            if achada is not None:
                solucao = achada

        if args.cmd and codigo_solver != 0:
            factivel, objetivo = False, 0.0
            obs = "timeout" if codigo_solver is None else f"solver saiu com código {codigo_solver}"
        elif not solucao.exists():
            factivel, objetivo, obs = False, 0.0, "sem solução"
        else:
            proc = subprocess.run(
                [sys.executable, args.checker, str(inst), str(solucao)],
                capture_output=True, text=True,
            )
            saida = (proc.stdout or "") + (proc.stderr or "")
            if args.verbose:
                print(f"--- {nome} ---\n{saida}")
            factivel, objetivo = extrair_resultado(saida, proc.returncode)
            obs = "" if factivel else "infactível/erro"

        melhor = melhores.get((rel.parts[0].lower(), nome.lower())) if len(rel.parts) > 1 else None
        gap = ""
        if melhor:
            gap = round((melhor - objetivo) / melhor * 100, 2)

        linhas.append({
            "instancia": str(rel),
            "factivel": "sim" if factivel else "não",
            "objetivo": round(objetivo, 4),
            "melhor_conhecido": melhor if melhor is not None else "",
            "gap_%": gap,
            "tempo_s": tempo,
            "obs": obs,
        })

    # tabela no terminal
    cab = ["instancia", "factivel", "objetivo", "melhor_conhecido", "gap_%", "tempo_s", "obs"]
    larg = {c: max(len(c), *(len(str(l[c])) for l in linhas)) for c in cab}
    print("  ".join(c.ljust(larg[c]) for c in cab))
    for l in linhas:
        print("  ".join(str(l[c]).ljust(larg[c]) for c in cab))

    # resumo (a nota da disciplina compara o desempenho com a melhor da turma)
    ok = [l for l in linhas if l["factivel"] == "sim"]
    gaps = [l["gap_%"] for l in linhas if l["gap_%"] != ""]
    soma_obj = sum(l["objetivo"] for l in linhas)
    soma_best = sum(l["melhor_conhecido"] for l in linhas if l["melhor_conhecido"] != "")
    print(f"\nFactíveis: {len(ok)}/{len(linhas)}  |  Soma dos objetivos: {soma_obj:.2f}")
    if gaps:
        print(f"Gap médio: {sum(gaps) / len(gaps):.2f}%")
    if soma_best:
        print(f"Soma obtida / soma referência: {soma_obj / soma_best:.4f}")

    saida = Path(args.saida)
    saida.parent.mkdir(parents=True, exist_ok=True)
    with saida.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=cab, delimiter=";")
        w.writeheader()
        w.writerows(linhas)
    print(f"Resultados salvos em {saida}")


if __name__ == "__main__":
    main()
