#Calcula os contatos importantes dos nós da rede ppgcc, contatos da rede completa
#Para cada pesquisador do PPGCC gera UMA imagem: o pesquisador no centro e seus N contatos mais importantes (maior peso de aresta = mais coautorias), a
#espessura da aresta é proporcional ao peso.

import os
import re
import unicodedata
import numpy as np
import pandas as pd
import networkx as nx
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

ARQ_COMPLETA = "resultados/rede_completa.graphml"
ARQ_INTERNA = "resultados/rede_interna.graphml"
PASTA_SAIDA = "imagens/07_contatos_importantes"
TOP_N = 10   # quantos contatos mostrar por pesquisador

CORES = {
    "PPGCC": "#1565C0",
    "UFOP (fora do PPGCC)": "#2E7D32",
    "Brasil (outra instituição)": "#F9A825",
    "Internacional": "#C62828",
    "Desconhecido": "#9E9E9E",
}


def abreviar_nome(nome_completo):
    partes = nome_completo.strip().split()
    if len(partes) <= 1:
        return nome_completo
    prep = {"de", "da", "do", "dos", "das", "e"}
    iniciais = [p[0].upper() + "." for p in partes[1:] if p.lower() not in prep]
    return partes[0] + "\n" + " ".join(iniciais) if iniciais else partes[0]


def nome_curto(nome, instituicao, pais):
    """Nome + instituição (truncada) para o rótulo externo."""
    inst = (instituicao or "").strip() or "instituição desconhecida"
    if len(inst) > 40:
        inst = inst[:38] + "…"
    local = f"{inst}" + (f" ({pais})" if pais else "")
    return f"{nome}\n{local}"


def slug(texto):
    t = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    return re.sub(r"[^A-Za-z0-9]+", "_", t).strip("_")


def desenhar_ego(C, no, caminho_png, top_n):
    vizinhos = sorted(C[no].items(), key=lambda kv: -int(kv[1].get("weight", 1)))[:top_n]
    if not vizinhos:
        return None
    nome_ego = C.nodes[no]["nome"]
    n = len(vizinhos)

    fig, ax = plt.subplots(figsize=(14, 12), dpi=200)
    ax.set_aspect("equal")
    ax.axis("off")

    pesos = np.array([int(d.get("weight", 1)) for _, d in vizinhos], dtype=float)
    pmax = pesos.max()

    # posições: contatos em círculo, o mais forte no topo, sentido horário
    ang = np.pi / 2 - 2 * np.pi * np.arange(n) / n
    R = 1.0
    pos = {viz: (R * np.cos(a), R * np.sin(a)) for (viz, _), a in zip(vizinhos, ang)}

    for (viz, dados), a, w in zip(vizinhos, ang, pesos):
        x, y = pos[viz]
        ax.plot([0, x], [0, y], color="#546E7A", lw=1.5 + 7.0 * w / pmax,
                alpha=0.75, zorder=1, solid_capstyle="round")
        # peso no meio da aresta
        ax.text(x * 0.52, y * 0.52, f"{int(w)}", fontsize=13, fontweight="bold",
                ha="center", va="center", zorder=3,
                bbox=dict(boxstyle="round,pad=0.25", fc="white", ec="#546E7A", lw=1))

    # contatos
    for (viz, dados), a in zip(vizinhos, ang):
        x, y = pos[viz]
        cat = C.nodes[viz].get("categoria", "Desconhecido")
        ax.scatter([x], [y], s=2600, color=CORES.get(cat, "#9E9E9E"),
                   edgecolor="black", linewidth=1.8, zorder=4)
        rotulo = nome_curto(C.nodes[viz].get("nome", viz),
                            C.nodes[viz].get("instituicao", ""),
                            C.nodes[viz].get("pais", ""))
        dx, dy = np.cos(a), np.sin(a)
        ha = "left" if dx > 0.25 else ("right" if dx < -0.25 else "center")
        va = "bottom" if dy > 0.25 else ("top" if dy < -0.25 else "center")
        ax.text(x + 0.17 * dx, y + 0.17 * dy, rotulo, fontsize=10, ha=ha, va=va,
                zorder=5)

    # pesquisador central
    ax.scatter([0], [0], s=14000, color=CORES["PPGCC"], edgecolor="black",
               linewidth=2.5, zorder=6)
    ax.text(0, 0, abreviar_nome(nome_ego), color="white", fontsize=15,
            fontweight="bold", ha="center", va="center", zorder=7)

    handles = [Line2D([0], [0], marker="o", color="w", markerfacecolor=c,
                      markeredgecolor="black", markersize=13, label=k)
               for k, c in CORES.items()]
    ax.legend(handles=handles, loc="lower center", ncol=3, frameon=False,
              fontsize=11, bbox_to_anchor=(0.5, -0.04))
    ax.set_title(f"{nome_ego}\nTop {n} contatos por nº de coautorias (peso da aresta)",
                 fontsize=16, fontweight="bold")
    ax.set_xlim(-1.9, 1.9)
    ax.set_ylim(-1.5, 1.5)
    plt.savefig(caminho_png, bbox_inches="tight")
    plt.close(fig)
    return vizinhos


def main():
    os.makedirs(PASTA_SAIDA, exist_ok=True)
    C = nx.read_graphml(ARQ_COMPLETA)
    I = nx.read_graphml(ARQ_INTERNA)

    linhas = []
    for no in I.nodes():
        if no not in C:
            continue
        nome = C.nodes[no]["nome"]
        png = os.path.join(PASTA_SAIDA, f"contatos_{slug(nome)}.png")
        viz = desenhar_ego(C, no, png, TOP_N)
        if viz is None:
            print(f"[aviso] {nome}: sem contatos na rede completa, imagem não gerada.")
            continue
        print(f"[ok] {nome}  ->  {png}")
        for rank, (v, d) in enumerate(viz, start=1):
            a = C.nodes[v]
            linhas.append({
                "Pesquisador": nome, "Posição": rank,
                "Contato": a.get("nome", v), "Peso (coautorias)": int(d.get("weight", 1)),
                "Categoria": a.get("categoria", ""),
                "Instituição": a.get("instituicao", ""), "País": a.get("pais", ""),
            })

    df = pd.DataFrame(linhas)
    csv = os.path.join(PASTA_SAIDA, "contatos_importantes.csv")
    df.to_csv(csv, index=False, encoding="utf-8-sig")

    # resumo: onde estão os contatos mais importantes de cada pesquisador
    resumo = (df.groupby(["Pesquisador", "Categoria"]).size()
                .unstack(fill_value=0))
    resumo_csv = os.path.join(PASTA_SAIDA, "resumo_onde_estao_os_contatos.csv")
    resumo.to_csv(resumo_csv, encoding="utf-8-sig")
    print("\n=== Onde estão os top contatos de cada pesquisador ===")
    print(resumo.to_string())
    print(f"\nTabelas: {csv}\n         {resumo_csv}")


if __name__ == "__main__":
    main()
