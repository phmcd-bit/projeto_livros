"""
Deduplicação por OBRA (não por edição).

Regra: duas entradas do mesmo autor (nome normalizado) são a mesma obra se
  - a similaridade de cosseno TF-IDF das sinopses >= LIMIAR_SINOPSE, ou
  - os títulos normalizados são quase iguais (>= LIMIAR_TITULO).

Calibração no catálogo semente: as duplicatas reais (Phenotypes/Marrom e Amarelo,
Crooked Plow/Torto Arado) têm cosseno 1.0; o maior valor entre livros distintos
do mesmo autor é ~0.16. Há ampla folga.

Limites conhecidos: não detecta a mesma obra com o autor grafado de formas
diferentes (translit. de nomes) nem sem sinopse. Para esses casos use
data/raw/obras_equivalentes.csv (override manual, tem prioridade).
"""
import itertools
import re
import unicodedata
from collections import defaultdict
from difflib import SequenceMatcher

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

LIMIAR_SINOPSE = 0.6
LIMIAR_TITULO = 0.85


def slug(texto):
    sem_acento = "".join(
        c for c in unicodedata.normalize("NFD", (texto or "").lower()) if not unicodedata.combining(c)
    )
    return re.sub(r"[^a-z0-9]+", "-", sem_acento).strip("-")


def calcular_work_keys(obras, manuais=None):
    """obras: lista de (titulo, autor, sinopse|None). Retorna lista de work_key alinhada.

    manuais: {(titulo, autor): work_key}, aplicado por cima da regra automática.
    """
    manuais = manuais or {}
    n = len(obras)
    pai = list(range(n))

    def achar(i):
        while pai[i] != i:
            pai[i] = pai[pai[i]]
            i = pai[i]
        return i

    def unir(i, j):
        pai[achar(i)] = achar(j)

    sinopses = [(s or "") for _, _, s in obras]
    sim = None
    if any(sinopses):
        sim = cosine_similarity(TfidfVectorizer().fit_transform(sinopses))

    por_autor = defaultdict(list)
    for i, (_, autor, _) in enumerate(obras):
        por_autor[slug(autor)].append(i)

    for idx in por_autor.values():
        for i, j in itertools.combinations(idx, 2):
            mesma_sinopse = sim is not None and sinopses[i] and sinopses[j] and sim[i, j] >= LIMIAR_SINOPSE
            titulos = SequenceMatcher(None, slug(obras[i][0]), slug(obras[j][0])).ratio()
            if mesma_sinopse or titulos >= LIMIAR_TITULO:
                unir(i, j)

    # chave do grupo = a do primeiro membro (ordem do catálogo); manual vence
    chave_grupo = {}
    for i, (titulo, autor, _) in enumerate(obras):
        chave_grupo.setdefault(achar(i), f"{slug(autor)}-{slug(titulo)}")
    chaves = []
    for i, (titulo, autor, _) in enumerate(obras):
        chaves.append(manuais.get((titulo, autor)) or chave_grupo[achar(i)])
    return chaves
