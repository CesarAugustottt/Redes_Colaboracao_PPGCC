# Cálculo dos Pesquisadores com maior número de publicações, força e citações
# Inclui a FORÇA de cada nó (soma dos pesos das arestas = nº de coautorias dentro do PPGCC) e as citações.

import os
import pandas as pd
import networkx as nx
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ARQUIVO = "resultados/rede_interna.graphml"
PASTA_SAIDA = "imagens/05_publicacoes"


def gerar_grafico_barras(df, coluna_valor, xlabel, titulo, cor, nome_arquivo):
    # Ordena do maior para o menor pela métrica desejada e inverte para o barh (maior no topo)
    df_ordenado = df.sort_values([coluna_valor, "Pesquisador"], ascending=[False, True]).iloc[::-1]

    fig, ax = plt.subplots(figsize=(10, 0.4 * len(df_ordenado) + 2), dpi=200)
    barras = ax.barh(df_ordenado["Pesquisador"], df_ordenado[coluna_valor], color=cor)
    
    # Adiciona o valor numérico ao lado de cada barra para facilitar a leitura
    ax.bar_label(barras, padding=4, fontsize=8.5)
    
    # Aumenta um pouco o limite direito do eixo X para o número não cortar na borda
    ax.set_xlim(0, df_ordenado[coluna_valor].max() * 1.12)
    ax.set_xlabel(xlabel)
    ax.set_title(titulo, fontweight="bold")
    plt.tight_layout()

    caminho_img = os.path.join(PASTA_SAIDA, nome_arquivo)
    plt.savefig(caminho_img, bbox_inches="tight")
    plt.close()
    return caminho_img


def main():
    os.makedirs(PASTA_SAIDA, exist_ok=True)
    G = nx.read_graphml(ARQUIVO)
    forca = dict(G.degree(weight="weight"))

    df = pd.DataFrame({
        "Pesquisador": [G.nodes[n]["nome"] for n in G.nodes()],
        "Publicações": [int(G.nodes[n]["n_publicacoes"]) for n in G.nodes()],
        "Força (coautorias internas)": [int(forca[n]) for n in G.nodes()],
        "Citações": [int(G.nodes[n]["citacoes"]) for n in G.nodes()],
    }).sort_values(["Publicações", "Pesquisador"], ascending=[False, True]) \
      .reset_index(drop=True)
    df.index += 1

    csv = os.path.join(PASTA_SAIDA, "publicacoes_rede_interna.csv")
    df.to_csv(csv, index_label="Posição", encoding="utf-8-sig")
    print(df.to_string())

    # 1. Gráfico de Publicações
    img_pub = gerar_grafico_barras(
        df=df,
        coluna_valor="Publicações",
        xlabel="Nº de publicações",
        titulo="Publicações por pesquisador (rede interna)",
        cor="#1565C0",
        nome_arquivo="publicacoes_rede_interna.png"
    )

    # 2. Gráfico de Força do Nó (Coautorias Internas)
    img_forca = gerar_grafico_barras(
        df=df,
        coluna_valor="Força (coautorias internas)",
        xlabel="Força (Nº de coautorias internas)",
        titulo="Força de colaboração interna por pesquisador (PPGCC)",
        cor="#2E7D32",
        nome_arquivo="forca_rede_interna.png"
    )

    # 3. Gráfico de Citações
    img_cit = gerar_grafico_barras(
        df=df,
        coluna_valor="Citações",
        xlabel="Nº total de citações",
        titulo="Citações por pesquisador (rede interna)",
        cor="#EF6C00",
        nome_arquivo="citacoes_rede_interna.png"
    )

    print(f"\nTabela: {csv}")
    print(f"Imagem Publicações: {img_pub}")
    print(f"Imagem Força:       {img_forca}")
    print(f"Imagem Citações:    {img_cit}")


if __name__ == "__main__":
    main()