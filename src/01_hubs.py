
#Calcular hubs: nó cujo grau é muito acima da média, ou seja,  k >= <k> + FATOR * desvio_padrao(k).

import os
import numpy as np
import pandas as pd
import networkx as nx

CONFIG = {
    "interna":  {"arquivo": "resultados/rede_interna.graphml",  "fator": 1.0},
    "completa": {"arquivo": "resultados/rede_completa.graphml", "fator": 2.0},
}
PASTA_SAIDA = "imagens/01_hubs"


def tabela_hubs(G, fator):
    graus = dict(G.degree())
    valores = np.array(list(graus.values()), dtype=float)
    media, desvio = valores.mean(), valores.std()
    limiar = media + fator * desvio

    linhas = []
    for no, k in graus.items():
        linhas.append({
            "Pesquisador": G.nodes[no].get("nome", no),
            "Conexões (grau)": k,
            "É hub?": "Sim" if k >= limiar else "Não",
            "ID": no,
        })
    df = pd.DataFrame(linhas).sort_values(
        by=["Conexões (grau)", "Pesquisador"], ascending=[False, True]
    ).reset_index(drop=True)
    df.index += 1
    return df, media, desvio, limiar


def main():
    os.makedirs(PASTA_SAIDA, exist_ok=True)
    for nome_rede, cfg in CONFIG.items():
        G = nx.read_graphml(cfg["arquivo"])
        df, media, desvio, limiar = tabela_hubs(G, cfg["fator"])
        saida = os.path.join(PASTA_SAIDA, f"hubs_rede_{nome_rede}.csv")
        df.to_csv(saida, index_label="Posição", encoding="utf-8-sig")

        n_hubs = int((df["É hub?"] == "Sim").sum())
        print("=" * 78)
        print(f"REDE {nome_rede.upper()}  |  <k> = {media:.2f}  σ = {desvio:.2f}  "
              f"limiar de hub: k >= {limiar:.2f}  ->  {n_hubs} hub(s)")
        print("=" * 78)
        print(df.drop(columns="ID").head(30).to_string())
        if len(df) > 30:
            print(f"... ({len(df)} linhas no total, tabela completa em {saida})")
        print(f"\nTabela salva em: {saida}\n")


if __name__ == "__main__":
    main()
