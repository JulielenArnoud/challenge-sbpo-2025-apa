import os

def carregar_instancia(caminho_arquivo):
    """
    Carrega o arquivo .txt da instância do desafio de Order Picking.
    Lê cada linha e converte os valores separados por espaço em listas de números.
    """
    if not os.path.exists(caminho_arquivo):
        raise FileNotFoundError(f"Arquivo não encontrado: {caminho_arquivo}")

    with open(caminho_arquivo, 'r', encoding='utf-8') as f:
        linhas = f.readlines()

    dados = []
    for linha in linhas:
        # Remove espaços extras e quebras de linha, dividindo por espaços
        elementos = linha.strip().split()
        if elementos:
            # Converte os valores para inteiros (ou float se houver decimais)
            dados.append([int(x) for x in elementos])

    return dados

if __name__ == "__main__":
    # Teste rápido de leitura
    caminho_exemplo = "datasets/a/instance_0001.txt"

    if os.path.exists(caminho_exemplo):
        instancia = carregar_instancia(caminho_exemplo)
        print(f"Instância carregada com sucesso! Total de linhas: {len(instancia)}")
        print("Exemplo (primeira linha):", instancia[0])
    else:
        print(f"Aviso: Coloca o arquivo 'instance_0001.txt' dentro da pasta 'datasets/a/' para testar.")