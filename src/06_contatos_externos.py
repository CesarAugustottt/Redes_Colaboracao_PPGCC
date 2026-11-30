
#Analise dos contatos dos nós da rede ppgcc, contatos vindos da rede completa
 # - Tabela 1: fora da UFOP  (categoria "Brasil (outra instituição)" ou "Internacional")
 # - Tabela 2: internacionais (categoria "Internacional")

import os
import pandas as pd
import networkx as nx
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ARQ_COMPLETA = "resultados/rede_completa.graphml"
ARQ_INTERNA = "resultados/rede_interna.graphml"
PASTA_SAIDA = "imagens/06_contatos_externos"

CAT_FORA = {"Brasil (outra instituição)", "Internacional"}
CAT_INTERNACIONAL = {"Internacional"}


def eh_ppgcc(v):
    return v is True or str(v).lower() == "true"


def contar(G, no, categorias):
    n = soma = 0
    for viz in G.neighbors(no):
        if G.nodes[viz].get("categoria") in categorias:
            n += 1
            soma += int(G[no][viz].get("weight", 1))
    return n, soma


def grafico(df, coluna, titulo, arquivo, cor):
    d = df[df[coluna] > 0].iloc[::-1]
    fig, ax = plt.subplots(figsize=(10, 0.4 * len(d) + 2), dpi=200)
    ax.barh(d["Pesquisador"], d[coluna], color=cor)
    ax.set_xlabel(coluna)
    ax.set_title(titulo, fontweight="bold")
    plt.tight_layout()
    plt.savefig(arquivo, bbox_inches="tight")
    plt.close()


def main():
    os.makedirs(PASTA_SAIDA, exist_ok=True)
    C = nx.read_graphml(ARQ_COMPLETA)
    I = nx.read_graphml(ARQ_INTERNA)

    linhas = []
    for no in I.nodes():
        nome = I.nodes[no]["nome"]
        if no not in C:
            continue
        n_fora, s_fora = contar(C, no, CAT_FORA)
        n_int, s_int = contar(C, no, CAT_INTERNACIONAL)
        n_desc, _ = contar(C, no, {"Desconhecido"})
        linhas.append({
            "Pesquisador": nome,
            "Contatos fora da UFOP": n_fora,
            "Coautorias fora da UFOP": s_fora,
            "Contatos internacionais": n_int,
            "Coautorias internacionais": s_int,
            "Contatos desconhecidos (não contados)": n_desc,
            "Total de contatos": C.degree(no),
        })
    df = pd.DataFrame(linhas)

    t1 = df.sort_values(["Contatos fora da UFOP", "Coautorias fora da UFOP"],
                        ascending=False).reset_index(drop=True)
    t1 = t1[["Pesquisador", "Contatos fora da UFOP", "Coautorias fora da UFOP",
             "Contatos desconhecidos (não contados)", "Total de contatos"]]
    t1.index += 1

    t2 = df.sort_values(["Contatos internacionais", "Coautorias internacionais"],
                        ascending=False).reset_index(drop=True)
    t2 = t2[["Pesquisador", "Contatos internacionais", "Coautorias internacionais",
             "Total de contatos"]]
    t2.index += 1

    c1 = os.path.join(PASTA_SAIDA, "contatos_fora_da_ufop.csv")
    c2 = os.path.join(PASTA_SAIDA, "contatos_internacionais.csv")
    t1.to_csv(c1, index_label="Posição", encoding="utf-8-sig")
    t2.to_csv(c2, index_label="Posição", encoding="utf-8-sig")

    print("=== CONTATOS FORA DA UFOP ===")
    print(t1.to_string())
    print("\n=== CONTATOS INTERNACIONAIS ===")
    print(t2.to_string())

    grafico(t1, "Contatos fora da UFOP", "Contatos fora da UFOP por pesquisador",
            os.path.join(PASTA_SAIDA, "contatos_fora_da_ufop.png"), "#E64A19")
    grafico(t2, "Contatos internacionais", "Contatos internacionais por pesquisador",
            os.path.join(PASTA_SAIDA, "contatos_internacionais.png"), "#6A1B9A")
    print(f"\nTabelas e imagens salvas em: {PASTA_SAIDA}")


if __name__ == "__main__":
    main()
