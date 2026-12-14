"""Parte C — Concordância × consistência por proposição (tabela "Proposições").

Origem no notebook: célula 24. Cruza o grau de concordância (GCp) de cada proposição com as
métricas do alfa por item: a correlação item-total corrigida e o α do fator se o item for
excluído.

A decisão é a mesma do notebook (corte em GCp = 70 e em r = 0,30):

|                       | Item coerente (r ≥ 0,30)        | Item destoa (r < 0,30)                  |
|-----------------------|---------------------------------|-----------------------------------------|
| GCp ≥ 70              | item coerente com o fator       | o item destoa do fator: revisar item ou fator |
| GCp < 70              | ponto de melhoria               | item desalinhado do fator: revisar redação    |

O texto começa sempre pelo grau de concordância em palavras, com a nomenclatura do Quadro 1 do
artigo (Sanches, Meireles e De Sordi, 2011; Davis, 1976, adaptado): "concordância muito forte"
… "discordância muito forte". O notebook usava "discordância real" para todo GCp < 70, o que
contradizia o Quadro 1 entre 60 e 69,99 ("concordância baixa").
"""

import numpy as np
import pandas as pd


def leitura(r):
    """Conclusão prática da proposição: grau de concordância (Quadro 1) + coerência no fator."""
    if pd.isna(r["Correlação item-total corrigida"]):
        return "sem variância (todos responderam igual)"
    alta, coerente = r["GCp"] >= 70, r["Correlação item-total corrigida"] >= 0.30
    # Mesmo termo da coluna "Interpretação GCp" (calculado antes do arredondamento do GCp)
    termo = r["Interpretação GCp"]  # ex.: "concordância baixa", "discordância moderada"
    if alta and coerente:
        return f"{termo}; item coerente com o fator"
    if alta:
        return f"{termo}; o item destoa do fator: revisar item ou fator"
    if coerente:
        return f"{termo}: ponto de melhoria"
    return f"{termo}; item desalinhado do fator: revisar redação"


def tabela_proposicoes(tab_itens, tab_alfa_itens, tab_alfa):
    """Junta a tabela de itens do grau de certeza com as métricas do alfa."""
    alfa_fator = tab_alfa[["Grupo", "Fator", "α de Cronbach"]].rename(columns={"α de Cronbach": "α do fator"})
    tab = (tab_itens
           .merge(tab_alfa_itens[["Grupo", "Fator", "Coluna", "Correlação item-total corrigida",
                                  "α se item excluído"]],
                  on=["Grupo", "Fator", "Coluna"], how="left")
           .merge(alfa_fator, on=["Grupo", "Fator"], how="left"))
    tab["Excluir aumenta α?"] = np.where(tab["α se item excluído"] > tab["α do fator"], "sim", "")
    tab["Leitura"] = tab.apply(leitura, axis=1) if len(tab) else pd.Series(dtype=str)
    return tab
