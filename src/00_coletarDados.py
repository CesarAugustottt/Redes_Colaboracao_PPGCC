"""
00_coletar_openalex.py
Coleta dados do OpenAlex e gera:
    resultados/rede_completa.graphml   docentes do PPGCC + todos os seus coautores
    resultados/rede_interna.graphml    somente os docentes do PPGCC

Entrada: dados.txt  (colunas: Nome  <tab/espaços>  https://openalex.org/Axxxx)

Como a rede é construída (mesma estrutura dos seus arquivos atuais):
  * Para cada docente baixa TODAS as obras (works) dele no OpenAlex.
  * Cada obra gera uma aresta entre TODOS os pares de autores da obra
    (docente-docente, docente-coautor e coautor-coautor).
  * peso da aresta = nº de obras escritas em conjunto.
  * Nó: id (A5...), nome, ppgcc (bool), n_publicacoes, citacoes
        (do perfil do autor no OpenAlex), instituicao, pais, categoria.
  * categoria: "PPGCC" | "UFOP (fora do PPGCC)" | "Brasil (outra instituição)"
               | "Internacional" | "Desconhecido"
      - UFOP (fora do PPGCC): autor que aparece afiliado à UFOP em alguma obra
        coletada ou na instituição atual (ver UFOP_CRITERIO).
      - Internacional/Brasil: pelo país da instituição (atual; se não houver,
        a mais recente nas obras).
      - Desconhecido: sem instituição/país em nenhuma fonte.
  * rede_interna = subgrafo induzido pelos docentes do PPGCC (mesmos pesos).

Uso:
    python3 00_coletar_openalex.py --email seu@email.com
Opções:
    --dados dados.txt        arquivo de entrada
    --max-autores 100        ignora obras com mais autores que isso (megacolaborações
                             criam cliques enormes). 0 = não ignorar.
    --ano-minimo 0           só obras a partir deste ano (0 = todas)
    --sem-cache              ignora o cache e baixa tudo de novo

Os downloads ficam em cache_openalex/ (re-executar é rápido e retoma de onde parou).
Só usa a biblioteca padrão + networkx.
"""
import argparse
import itertools
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter, defaultdict

import networkx as nx

API = "https://api.openalex.org"
PASTA_CACHE = "cache_openalex"
PASTA_SAIDA = "resultados"
UFOP_CRITERIO = "qualquer"   # "qualquer" = afiliado à UFOP em alguma obra OU instituição atual
                             # "atual"    = só pela instituição atual do perfil
TIPOS_IGNORADOS = {"paratext", "erratum", "retraction"}
PAUSA = 0.25                 # s entre requisições (limite do OpenAlex: 10/s)


# ---------------------------------------------------------------------------
# Utilidades
# ---------------------------------------------------------------------------
def limpar(s):
    return re.sub(r"\s+", " ", (s or "").strip())


def id_curto(url_ou_id):
    m = re.search(r"(A\d+)$", url_ou_id or "")
    return m.group(1) if m else None


def eh_ufop(nome_inst):
    n = (nome_inst or "").lower()
    return "ouro preto" in n


def api_get(caminho, params, email, api_key="CcRfhrkJVxkqkumwJnT38F", tentativas=6):
    params = dict(params)
    if email:
        params["mailto"] = email
    if api_key:
        params["api_key"] = api_key

    url = f"{API}{caminho}?{urllib.parse.urlencode(params, safe='|:,')}"
    espera = 1.5
    for t in range(tentativas):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "ppgcc-rede/1.0"})
            with urllib.request.urlopen(req, timeout=60) as r:
                dados = json.loads(r.read().decode("utf-8"))
            time.sleep(PAUSA)
            return dados if dados is not None else {}
        except urllib.error.HTTPError as e:
            if e.code in (401, 429, 500, 502, 503, 504) and t < tentativas - 1:
                print(f"   [aviso HTTP {e.code}] aguardando {espera}s...")
                time.sleep(espera)
                espera *= 2
                continue
            raise
        except (urllib.error.URLError, TimeoutError):
            if t < tentativas - 1:
                time.sleep(espera)
                espera *= 2
                continue
            raise
    return {}


def ler_docentes(caminho):
    docentes = {}
    with open(caminho, encoding="utf-8") as f:
        for linha in f:
            m = re.search(r"^(.*?)\s*(https?://openalex\.org/(A\d+))\s*$", linha.strip())
            if m and m.group(1):
                docentes[m.group(3)] = limpar(m.group(1))
    if not docentes:
        sys.exit(f"Nenhum docente encontrado em {caminho}.")
    return docentes


# ---------------------------------------------------------------------------
# Coleta
# ---------------------------------------------------------------------------
def baixar_obras(aid, email, ano_minimo, usar_cache):
    """Todas as obras de um autor (com cache em disco)."""
    os.makedirs(PASTA_CACHE, exist_ok=True)
    arq = os.path.join(PASTA_CACHE, f"obras_{aid}_{ano_minimo}.json")
    if usar_cache and os.path.exists(arq):
        with open(arq, encoding="utf-8") as f:
            return json.load(f)

    filtro = f"author.id:{aid}"
    if ano_minimo:
        filtro += f",from_publication_date:{ano_minimo}-01-01"
    obras, cursor = [], "*"
    while cursor:
        d = api_get("/works", {
            "filter": filtro, "per-page": 200, "cursor": cursor,
            "select": "id,type,publication_year,authorships",
        }, email)
        obras.extend(d.get("results", []))
        cursor = d.get("meta", {}).get("next_cursor")
    with open(arq, "w", encoding="utf-8") as f:
        json.dump(obras, f, ensure_ascii=False)
    return obras


def baixar_perfis(ids, email, usar_cache):
    """Perfil (works_count, cited_by_count, instituição atual) em lotes de 50."""
    os.makedirs(PASTA_CACHE, exist_ok=True)
    arq = os.path.join(PASTA_CACHE, "perfis.json")
    perfis = {}
    if usar_cache and os.path.exists(arq):
        with open(arq, encoding="utf-8") as f:
            perfis = json.load(f)

    faltam = [i for i in ids if i not in perfis]
    for i in range(0, len(faltam), 50):
        lote = faltam[i:i + 50]
        d = api_get("/authors", {
            "filter": "openalex:" + "|".join(lote), "per-page": 50,
            "select": "id,display_name,works_count,cited_by_count,last_known_institutions",
        }, email)
        for a in d.get("results", []):
            perfis[id_curto(a["id"])] = a
        # o que o lote não devolveu entra vazio para não ser pedido de novo
        for aid in lote:
            perfis.setdefault(aid, {})
        print(f"  perfis: {min(i + 50, len(faltam))}/{len(faltam)}", end="\r")
        with open(arq, "w", encoding="utf-8") as f:
            json.dump(perfis, f, ensure_ascii=False)
    if faltam:
        print()
    return perfis


# ---------------------------------------------------------------------------
# Construção do grafo
# ---------------------------------------------------------------------------
def construir(docentes, obras_por_obra_id, perfis, max_autores):
    nomes = {}                                   # id -> nome
    insts_obras = defaultdict(list)              # id -> [(ano, nome_inst, pais)]
    teve_ufop = defaultdict(bool)
    pesos = Counter()
    ignoradas = 0

    for obra in obras_por_obra_id.values():
        if obra.get("type") in TIPOS_IGNORADOS:
            continue
        auts = []
        for a in obra.get("authorships", []):
            aid = id_curto((a.get("author") or {}).get("id"))
            if not aid:
                continue
            auts.append((aid, a))
        if max_autores and len(auts) > max_autores:
            ignoradas += 1
            continue
        ano = obra.get("publication_year") or 0
        ids_obra = set()
        for aid, a in auts:
            nomes.setdefault(aid, limpar(a["author"].get("display_name")))
            ids_obra.add(aid)
            for inst in a.get("institutions") or []:
                insts_obras[aid].append((ano, inst.get("display_name") or "",
                                         inst.get("country_code") or ""))
                if eh_ufop(inst.get("display_name")):
                    teve_ufop[aid] = True
        for u, v in itertools.combinations(sorted(ids_obra), 2):
            pesos[(u, v)] += 1

    G = nx.Graph()
    todos = set(nomes) | set(docentes)
    for aid in todos:
        perfil = perfis.get(aid) or {}
        atual = (perfil.get("last_known_institutions") or [None])[0]
        inst_nome = pais = ""
        if atual:
            inst_nome = atual.get("display_name") or ""
            pais = atual.get("country_code") or ""
        elif insts_obras[aid]:
            _, inst_nome, pais = max(insts_obras[aid], key=lambda t: t[0])
        ufop_atual = eh_ufop(inst_nome)

        if aid in docentes:
            categoria = "PPGCC"
        elif ufop_atual or (UFOP_CRITERIO == "qualquer" and teve_ufop[aid]):
            categoria = "UFOP (fora do PPGCC)"
        elif pais == "BR":
            categoria = "Brasil (outra instituição)"
        elif pais:
            categoria = "Internacional"
        else:
            categoria = "Desconhecido"

        G.add_node(
            aid,
            nome=docentes.get(aid) or nomes.get(aid) or limpar(perfil.get("display_name")) or aid,
            ppgcc=aid in docentes,
            n_publicacoes=int(perfil.get("works_count") or 0),
            citacoes=int(perfil.get("cited_by_count") or 0),
            instituicao=inst_nome,
            pais=pais,
            categoria=categoria,
        )
    for (u, v), w in pesos.items():
        G.add_edge(u, v, weight=int(w))
    return G, ignoradas


def main():
    ap = argparse.ArgumentParser(description="Coleta OpenAlex e gera as redes de coautoria.")
    ap.add_argument("--email", default="", help="e-mail p/ 'polite pool' do OpenAlex (recomendado)")
    ap.add_argument("--dados", default="dados/dados.txt")
    ap.add_argument("--max-autores", type=int, default=100)
    ap.add_argument("--ano-minimo", type=int, default=0)
    ap.add_argument("--sem-cache", action="store_true")
    ap.add_argument("--api-key", default="", help="Chave de API gratuita do OpenAlex")
    args = ap.parse_args()
    usar_cache = not args.sem_cache

    docentes = ler_docentes(args.dados)
    print(f"{len(docentes)} docentes lidos de {args.dados}")

    # 1) obras de cada docente (deduplicadas pelo id da obra)
    obras = {}
    for i, (aid, nome) in enumerate(docentes.items(), 1):
        lista = baixar_obras(aid, args.email, args.ano_minimo, usar_cache)
        for o in lista:
            obras[o["id"]] = o
        print(f"[{i:2d}/{len(docentes)}] {nome}: {len(lista)} obras  (únicas acumuladas: {len(obras)})")

        # alerta de ID que o OpenAlex pode ter mesclado/alterado
        achou = any(id_curto((a.get("author") or {}).get("id")) == aid
                    for o in lista for a in o.get("authorships", []))
        if lista and not achou:
            print(f"   [aviso] {nome}: o ID {aid} não aparece nas obras (autor mesclado?). "
                  "Confira o ID no OpenAlex.")
        if not lista:
            print(f"   [aviso] {nome}: nenhuma obra retornada para {aid}.")

    # 2) perfis de todos os autores (n_publicacoes, citações, instituição atual)
    ids_autores = {id_curto((a.get("author") or {}).get("id"))
                   for o in obras.values() for a in o.get("authorships", [])}
    ids_autores = sorted((ids_autores | set(docentes)) - {None})
    print(f"\nBaixando perfis de {len(ids_autores)} autores...")
    perfis = baixar_perfis(ids_autores, args.email, usar_cache)

    # 3) grafo
    G, ignoradas = construir(docentes, obras, perfis, args.max_autores)
    interna = G.subgraph([n for n, a in G.nodes(data=True) if a["ppgcc"]]).copy()

    os.makedirs(PASTA_SAIDA, exist_ok=True)
    f_completa = os.path.join(PASTA_SAIDA, "rede_completa.graphml")
    f_interna = os.path.join(PASTA_SAIDA, "rede_interna.graphml")
    nx.write_graphml(G, f_completa)
    nx.write_graphml(interna, f_interna)

    cats = Counter(a["categoria"] for _, a in G.nodes(data=True))
    print("\n" + "=" * 60)
    print(f"Obras únicas: {len(obras)}  (ignoradas por > {args.max_autores} autores: {ignoradas})")
    print(f"Rede completa: {G.number_of_nodes()} nós, {G.number_of_edges()} arestas -> {f_completa}")
    print(f"Rede interna : {interna.number_of_nodes()} nós, {interna.number_of_edges()} arestas -> {f_interna}")
    print("Categorias:", dict(cats))
    print("=" * 60)


if __name__ == "__main__":
    main()