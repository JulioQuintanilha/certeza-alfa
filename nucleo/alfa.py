"""Parte B — Alfa de Cronbach por fator.

Origem no notebook: célula 20. Fórmulas copiadas sem alteração:

    α = k/(k−1) · (1 − Σ var(item) / var(soma dos itens))

Quem deixou algum item do fator em branco é excluído daquele fator (casos completos).
Também calcula o α padronizado, o intervalo de confiança de 95% de Feldt, a correlação
item-total corrigida e o α se o item for excluído.
"""

import numpy as np
import pandas as pd
from scipy.stats import f as dist_f

from .interpretacao import interpreta_alfa
from .leitura import letra_coluna

AMOSTRA_MINIMA = 30  # abaixo disso o alfa fica instável


def alfa_cronbach(x):
    k = x.shape[1]
    var_total = x.sum(axis=1).var(ddof=1)
    if k < 2 or var_total == 0:
        return np.nan
    return k / (k - 1) * (1 - x.var(ddof=1).sum() / var_total)


def alfa_padronizado(x):
    x = x.loc[:, x.var(ddof=1) > 0]
    k = x.shape[1]
    if k < 2:
        return np.nan
    r = x.corr().to_numpy()
    r_medio = r[np.triu_indices(k, 1)].mean()
    return k * r_medio / (1 + (k - 1) * r_medio)


def ic_feldt(a, n, k, conf=0.95):
    """Intervalo de confiança do alfa pelo método de Feldt (distribuição F)."""
    if np.isnan(a) or n < 2 or k < 2:
        return np.nan, np.nan
    df1, df2, g = n - 1, (n - 1) * (k - 1), 1 - conf
    return 1 - (1 - a) * dist_f.ppf(1 - g / 2, df1, df2), 1 - (1 - a) * dist_f.ppf(g / 2, df1, df2)


def analisa_alfa(x, grupo, fator):
    """Alfa de um fator.

    x – DataFrame com uma coluna por item; o nome de cada coluna é a tupla
        (letra da coluna, texto da pergunta), como no notebook.
    Devolve (linha de resumo do fator, linhas por item).
    """
    x = x.dropna()
    n, k = x.shape
    a = alfa_cronbach(x)
    lo, hi = ic_feldt(a, n, k)
    var0 = [c for c in x.columns if x[c].var(ddof=1) == 0]
    avisos = []
    if n < k:
        avisos.append(f"n ({n}) menor que nº de itens ({k})")
    if n < AMOSTRA_MINIMA:
        avisos.append("amostra pequena (n<30)")
    if var0:
        avisos.append(f"{len(var0)} item(ns) sem variância")
    resumo = {"Grupo": grupo, "Fator": fator, "n (completos)": n, "Itens": k, "α de Cronbach": a,
              "IC95% inf": lo, "IC95% sup": hi, "α padronizado": alfa_padronizado(x),
              "Interpretação": interpreta_alfa(a), "Avisos": "; ".join(avisos)}
    itens, soma = [], x.sum(axis=1)
    for c in x.columns:
        resto = soma - x[c]
        r_it = x[c].corr(resto) if x[c].var(ddof=1) > 0 and resto.var(ddof=1) > 0 else np.nan
        a_sem = alfa_cronbach(x.drop(columns=c)) if k > 2 else np.nan
        itens.append({
            "Grupo": grupo, "Fator": fator, "Coluna": c[0], "Proposição": c[1],
            "Média": x[c].mean(), "DP": x[c].std(ddof=1),
            "Correlação item-total corrigida": r_it, "α se item excluído": a_sem,
            "Sinal": ("sem variância" if c in var0 else
                      "excluir aumenta α" if not np.isnan(a_sem) and not np.isnan(a) and a_sem > a else
                      "r item-total < 0,30" if not np.isnan(r_it) and r_it < 0.3 else ""),
        })
    return resumo, itens


def matriz_fator(dados, colunas, rotulos, invertidas):
    """Monta o DataFrame de um fator no formato que analisa_alfa espera (igual ao notebook)."""
    return pd.DataFrame({
        (letra_coluna(j), rotulos[j]): (6 - pd.to_numeric(dados[j], errors="coerce")) if j in invertidas
        else pd.to_numeric(dados[j], errors="coerce")
        for j in colunas
    })
