"""
Registra um livro recém-lido e recarrega o banco.

Uso (da raiz do projeto):  python src/ingest/adicionar_leitura.py

Acrescenta uma linha em data/raw/historico_leitura.csv (e a sinopse em
data/interim/sinopses_historico.csv, se informada) e roda load_db.py.
Livro sem sinopse entra no histórico, mas só passa a contar no perfil de gosto
quando a sinopse for preenchida.
"""
import csv
import subprocess
import sys
from datetime import date
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
HISTORICO = RAIZ / "data" / "raw" / "historico_leitura.csv"
SINOPSES = RAIZ / "data" / "interim" / "sinopses_historico.csv"
CAMPOS = ["titulo", "autor", "data_inicio", "data_leitura", "nota", "abandonei", "editora",
          "porte_editora", "pais_autor", "forma", "fonte_descoberta"]
PORTES = ["multinacional", "media", "independente"]
FORMAS = ["romance", "novela", "contos", "ensaio", "poesia", "hibrido", "nao_ficcao_narrativa"]
FONTES = ["booktok", "sistema", "amigo", "livraria", "outro"]


def perguntar(texto, padrao=None, opcoes=None, obrigatorio=True):
    sufixo = f" [{padrao}]" if padrao else ""
    if opcoes:
        sufixo = f" ({'/'.join(opcoes)}){sufixo}"
    while True:
        v = input(f"{texto}{sufixo}: ").strip() or (padrao or "")
        if opcoes and v and v not in opcoes:
            print(f"  valor inválido; use um de: {', '.join(opcoes)}")
            continue
        if obrigatorio and not v:
            continue
        return v


def ler_historico():
    with open(HISTORICO, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def gravar_historico(linhas):
    with open(HISTORICO, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=CAMPOS, extrasaction="ignore", restval="")
        w.writeheader()
        w.writerows(linhas)


def main():
    linhas = ler_historico()
    titulo = perguntar("Título")
    autor = perguntar("Autor")
    if any(l["titulo"].lower() == titulo.lower() and l["autor"].lower() == autor.lower() for l in linhas):
        if input("Esse livro já está no histórico. Adicionar mesmo assim? [s/N] ").lower() != "s":
            return
    anterior = next((l for l in reversed(linhas) if l["autor"].lower() == autor.lower()), {})
    nova = {
        "titulo": titulo, "autor": autor,
        "data_inicio": perguntar("Início (AAAA-MM-DD; Enter se não souber)", obrigatorio=False),
        "data_leitura": perguntar("Término (AAAA-MM-DD ou só o ano)", date.today().isoformat()),
        "nota": perguntar("Nota 1-5 (aceita 0,5)").replace(",", "."),
        "abandonei": "1" if perguntar("Abandonou? (s/n)", "n", ["s", "n"]) == "s" else "0",
        "editora": perguntar("Editora"),
        "porte_editora": perguntar("Porte da editora", opcoes=PORTES),
        "pais_autor": perguntar("País do autor", anterior.get("pais_autor")),
        "forma": perguntar("Forma", opcoes=FORMAS),
        "fonte_descoberta": perguntar("Como descobriu", opcoes=FONTES, obrigatorio=False),
    }
    sinopse = perguntar("Sinopse (Enter para deixar em branco)", obrigatorio=False)

    linhas.append(nova)
    gravar_historico(linhas)
    if sinopse:
        novo = not SINOPSES.exists()
        with open(SINOPSES, "a", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            if novo:
                w.writerow(["titulo", "autor", "sinopse", "confianca"])
            w.writerow([titulo, autor, sinopse, "media"])
    else:
        print("Aviso: sem sinopse, este livro ainda não entra no perfil de gosto.")

    subprocess.run([sys.executable, "-I", str(RAIZ / "src" / "ingest" / "load_db.py")], check=True)
    print(f"Registrado: {titulo} - {autor}  (total no histórico: {len(linhas)})")


if __name__ == "__main__":
    main()
