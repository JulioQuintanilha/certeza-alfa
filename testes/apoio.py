"""Funções de apoio usadas pelos testes."""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parent.parent
DADOS = Path(__file__).resolve().parent / "dados"
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

from openpyxl.utils import column_index_from_string  # noqa: E402

from nucleo.configuracao import Configuracao, Fator, Grupo  # noqa: E402

PLANILHA_EXEMPLO = DADOS / "planilha_exemplo.xlsx"
TOLERANCIA = 1e-4  # diferença máxima aceita (critério de aceite)


def colunas(intervalo):
    """'I:S' → posições 8..18 (igual à função colunas do notebook)."""
    ini, fim = intervalo.split(":")
    return list(range(column_index_from_string(ini) - 1, column_index_from_string(fim)))


def configuracao_do_notebook():
    """A mesma configuração da célula 6 do notebook original."""
    return Configuracao(
        coluna_grupo=column_index_from_string("F") - 1,
        grupos=[
            Grupo("Funcionários", "Funcionário(a)", [
                Fator("Organização", colunas("I:S")),
                Fator("Colaboração", colunas("T:Y")),
                Fator("Resultados", colunas("Z:AG")),
            ]),
            Grupo("Supervisores", "Supervisor(a)", [
                Fator("Organização", colunas("AH:AU")),
                Fator("Colaboração", colunas("AV:BA")),
                Fator("Resultados", colunas("BB:BI")),
                Fator("Habilidades", colunas("BJ:BS")),
            ]),
        ],
        invertidas=[],
        modo_rede="artigo",
        incluir_total_alfa=True,
    )


def referencia_notebook():
    return json.loads((DADOS / "referencia_notebook.json").read_text(encoding="utf-8"))


# G1n do grupo Funcionários calculado pelo notebook original (usado nos testes de ponta a ponta)
G1N_FUNCIONARIOS = referencia_notebook()["tab_resultado"][0]["G1n"]


def planilha_de_contagens(tabela):
    """Cria respostas individuais a partir de contagens DT, D, I, C, CT por proposição.

    tabela = {fator: [[DT, D, I, C, CT], ...]}. Devolve (df, lista de fatores) com uma coluna
    por proposição. Cada coluna é preenchida independentemente; quem tem menos respostas
    fica com células vazias no fim.
    """
    cols, fatores, j = {}, [], 0
    for nome, linhas in tabela.items():
        idx = []
        for cont in linhas:
            valores = [k + 1 for k, q in enumerate(cont) for _ in range(q)]
            cols[f"Pergunta {j + 1} [{nome} {len(idx) + 1}]"] = valores
            idx.append(j)
            j += 1
        fatores.append(Fator(nome, idx))
    n = max(len(v) for v in cols.values())
    df = pd.DataFrame({k: v + [np.nan] * (n - len(v)) for k, v in cols.items()})
    return df, fatores
