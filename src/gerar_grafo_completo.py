import networkx as nx
import numpy as np
import matplotlib.pyplot as plt


def abreviar_nome(nome_completo):
    """Formata como 'PrimeiroNome\nIniciais' para caber perfeitamente no círculo."""
    partes = nome_completo.strip().split()
    if len(partes) <= 1:
        return nome_completo

    preposicoes = {"de", "da", "do", "dos", "das", "e"}
    primeiro_nome = partes[0]
    iniciais = []

    for parte in partes[1:]:
        if parte.lower() not in preposicoes:
            iniciais.append(parte[0].upper() + ".")

    if len(iniciais) > 0:
        return primeiro_nome + "\n" + " ".join(iniciais)
    return primeiro_nome


def layout_forca_numpy(G, iteracoes=80, semente=42):
    """Calcula layout de força (Fruchterman-Reingold) usando apenas NumPy,
    evitando o erro de scipy.sparse em grafos com mais de 500 nós."""
    np.random.seed(semente)
    nos = list(G.nodes())
    n = len(nos)
    mapa_idx = {no: i for i, no in enumerate(nos)}

    pos = np.random.uniform(-1.0, 1.0, size=(n, 2))
    k = 1.2 / np.sqrt(max(n, 1))
    temperatura = 0.25

    arestas = []
    for u, v in G.edges():
        if u != v:
            arestas.append((mapa_idx[u], mapa_idx[v]))

    for _ in range(iteracoes):
        # Força de repulsão entre todos os pares
        delta = pos[:, np.newaxis, :] - pos[np.newaxis, :, :]
        dist = np.linalg.norm(delta, axis=2)
        np.fill_diagonal(dist, np.inf)
        dist = np.maximum(dist, 0.01)

        forca_rep = (k ** 2) / (dist ** 2)
        deslocamento = np.sum(delta * forca_rep[:, :, np.newaxis], axis=1)

        # Força de atração nas arestas
        for i, j in arestas:
            diff = pos[i] - pos[j]
            d = max(np.linalg.norm(diff), 0.01)
            atracao = (diff / d) * ((d ** 2) / k) * 0.15
            deslocamento[i] -= atracao
            deslocamento[j] += atracao

        # Aplica deslocamento limitado pela temperatura
        norma = np.linalg.norm(deslocamento, axis=1, keepdims=True)
        norma = np.maximum(norma, 0.01)
        pos += (deslocamento / norma) * np.minimum(norma, temperatura)
        temperatura *= 0.96

    return {nos[i]: pos[i] for i in range(n)}


def separar_nos_ppgcc(pos, nos_ppgcc, distancia_minima=0.22, iteracoes=100):
    """Afasta apenas os círculos grandes do PPGCC para que não se sobreponham."""
    for _ in range(iteracoes):
        moveu = False
        for i in range(len(nos_ppgcc)):
            for j in range(i + 1, len(nos_ppgcc)):
                u, v = nos_ppgcc[i], nos_ppgcc[j]
                delta = pos[u] - pos[v]
                dist = np.linalg.norm(delta)
                if dist < distancia_minima:
                    moveu = True
                    direcao = delta / max(dist, 0.001)
                    empurrao = (distancia_minima - dist) * 0.55
                    pos[u] += direcao * empurrao
                    pos[v] -= direcao * empurrao
        if not moveu:
            break
    return pos


# 1. Carrega o arquivo .graphml da rede completa
caminho_arquivo = "resultados/rede_completa.graphml"
G = nx.read_graphml(caminho_arquivo)

# 2. Separa os docentes do PPGCC dos coautores externos
nos_ppgcc = []
nos_externos = []
rotulos_ppgcc = {}

for no_id, atributos in G.nodes(data=True):
    eh_ppgcc = atributos.get("ppgcc", False)
    if eh_ppgcc is True or str(eh_ppgcc).lower() == "true":
        nos_ppgcc.append(no_id)
        nome_original = atributos.get("nome", no_id)
        rotulos_ppgcc[no_id] = abreviar_nome(nome_original)
    else:
        nos_externos.append(no_id)

# 3. Calcula o layout usando apenas NumPy (sem erro de scipy.sparse)
pos = layout_forca_numpy(G, iteracoes=100, semente=42)

# 4. Garante que os nós do PPGCC não fiquem uns em cima dos outros
pos = separar_nos_ppgcc(pos, nos_ppgcc, distancia_minima=0.20)

# 5. Desenha a figura
fig, ax = plt.subplots(figsize=(22, 18), dpi=300)

# Arestas bem finas e translúcidas para não poluir a imagem
nx.draw_networkx_edges(
    G,
    pos,
    edge_color="#90A4AE",
    width=0.4,
    alpha=0.25,
    ax=ax
)

# Coautores externos (pontos pequenos em cinza/laranja suave)
nx.draw_networkx_nodes(
    G,
    pos,
    nodelist=nos_externos,
    node_size=45,
    node_color="#FF8A65",
    alpha=0.75,
    ax=ax
)

# Docentes do PPGCC (círculos grandes em azul com destaque)
nx.draw_networkx_nodes(
    G,
    pos,
    nodelist=nos_ppgcc,
    node_size=2600,
    node_color="#1565C0",
    edgecolors="white",
    linewidths=2.0,
    ax=ax
)

# Rótulos apenas nos docentes do PPGCC
nx.draw_networkx_labels(
    G,
    pos,
    labels=rotulos_ppgcc,
    font_size=7.5,
    font_weight="bold",
    font_color="white",
    ax=ax
)

ax.margins(0.08)
plt.axis("off")
plt.tight_layout()
plt.savefig("imagens/Grafos/grafo_pesquisadores_global.png", format="png", bbox_inches="tight")
plt.close()