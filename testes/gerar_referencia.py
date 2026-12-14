"""Gera a referência dos testes rodando o notebook ORIGINAL, sem nenhuma alteração nos cálculos.

Uso (só no desenvolvimento; o programa final não precisa deste script):
    python testes/gerar_referencia.py

O script lê testes/dados/notebook_original.ipynb, executa todas as células de código sobre
testes/dados/planilha_exemplo.xlsx e grava as tabelas finais em
testes/dados/referencia_notebook.json. A única troca feita no código do notebook é tirar a
exibição na tela (display/Markdown do Jupyter) e apontar o caminho da planilha.
"""

import json
import math
import os
import sys
import tempfile
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # sem janela de gráfico

PASTA = Path(__file__).resolve().parent / "dados"
TABELAS = ["tab_resultado", "tab_fatores", "tab_itens", "tab_alfa", "tab_alfa_itens", "tab_cruzada"]


def _valor_json(v):
    """Converte valores do pandas/numpy para algo que o JSON aceita (NaN vira null)."""
    if v is None:
        return None
    if hasattr(v, "item"):
        v = v.item()
    if isinstance(v, float) and math.isnan(v):
        return None
    return v


def main():
    notebook = json.loads((PASTA / "notebook_original.ipynb").read_text(encoding="utf-8"))
    codigo = "\n".join("".join(c["source"]) for c in notebook["cells"] if c["cell_type"] == "code")
    codigo = codigo.replace("from IPython.display import display, Markdown",
                            "display = lambda *a, **k: None\nMarkdown = str")
    planilha = (PASTA / "planilha_exemplo.xlsx").as_posix()
    codigo = codigo.replace('ARQUIVO = "respostas.xlsx"', f'ARQUIVO = "{planilha}"')

    ambiente = {"__name__": "__main__"}
    pasta_original = os.getcwd()
    with tempfile.TemporaryDirectory() as tmp:  # o notebook grava arquivos na pasta atual
        os.chdir(tmp)
        try:
            exec(compile(codigo, "notebook_original", "exec"), ambiente)
        finally:
            os.chdir(pasta_original)

    saida = {}
    for nome in TABELAS:
        tab = ambiente[nome]
        saida[nome] = [{str(k): _valor_json(v) for k, v in linha.items()} for linha in tab.to_dict("records")]
    destino = PASTA / "referencia_notebook.json"
    destino.write_text(json.dumps(saida, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"Referência gravada em {destino}")


if __name__ == "__main__":
    sys.exit(main())
