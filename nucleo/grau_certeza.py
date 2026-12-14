"""Parte A — Grau de certeza pela lógica paraconsistente.

Método de Sanches, Meireles e De Sordi (EnEPQ 2011). Origem no notebook: célula 10.

| Etapa             | Cálculo                                                                 |
|-------------------|-------------------------------------------------------------------------|
| 2. Transdução     | μ1 = (C + CT + I/2) / n     μ2 = (DT + D + I/2) / n                     |
| 3. Rede OR/AND    | OR = maior valor, AND = menor valor (em μ1 e em μ2)                    |
|                   | G1 = μ1R − μ2R (certeza)    G2 = μ1R + μ2R − 1 (contradição)            |
| 5. Normalização   | G1n = (G1 + 1) / 2          G2n = (G2 + 1) / 2                          |

As funções contagens, mediana_categoria, disc_conc, grau_concordancia, graus e analisa_grupo
reproduzem as do notebook. Única diferença: grau_concordancia não soma o EPS quando há resposta
discordante, para que um GCp exatamente no limite (90, 80...) fique na faixa certa. Acréscimos aprovados para o programa (não mudam nenhum valor
existente): frequência percentual de cada categoria e μ1, μ2, G1, G2, G1n e G2n também por item,
com as mesmas fórmulas usadas para o fator.
"""

import math

import pandas as pd

from .interpretacao import (frase_g1n, frase_g2n, interpreta_g1n, interpreta_g2n,
                            interpreta_gc)
from .leitura import letra_coluna
from .rede_logica import avalia_rede, letra_do_fator

ROTULOS = {1: "DT", 2: "D", 3: "I", 4: "C", 5: "CT"}
EPS = 1e-6  # evita divisão por zero no grau de concordância quando d = 0 (artigo: 0,000001)


def contagens(serie):
    """Quantas respostas em cada ponto da escala (1 a 5)."""
    s = pd.to_numeric(serie, errors="coerce").dropna().round().astype(int)
    return {k: int((s == k).sum()) for k in range(1, 6)}


def mediana_categoria(cont):
    """Categoria onde está o respondente n/2 (critério do artigo)."""
    n = sum(cont.values())
    if n == 0:
        return "-"
    alvo, acum = max(1, math.ceil(n / 2)), 0
    for k in range(1, 6):
        acum += cont[k]
        if acum >= alvo:
            return ROTULOS[k]


def disc_conc(cont):
    """Discordantes e concordantes (Macnaughton, 1996): metade dos neutros para cada lado."""
    return cont[1] + cont[2] + cont[3] / 2, cont[4] + cont[5] + cont[3] / 2


def grau_concordancia(c, d):
    """Índice de força relativa (Wilder, 1981), em [0, 100].

    O EPS só entra quando não há resposta discordante (d = 0), que é o caso em que ele evita a
    divisão por zero. O notebook somava o EPS sempre, e isso deixava um GCp de exatamente 90
    (por exemplo, Cp = 9 e Dp = 1) em 89,99999, que caía em "concordância substancial" em vez de
    "concordância muito forte". O mesmo acontecia nos outros limites de faixa (80, 70...).

    A conta é 100·c/(c + d), que é a mesma coisa que 100 − 100/(1 + c/d), mas não sofre erro de
    arredondamento: com c = 4 e d = 6 dá 40 exato, e não 39,999999...
    """
    if d == 0:
        c, d = c + EPS, d + EPS
    return 100 * c / (c + d)


def graus(mu1, mu2):
    """G1 (certeza), G2 (contradição) e suas versões normalizadas G1n e G2n."""
    g1, g2 = mu1 - mu2, mu1 + mu2 - 1
    return g1, g2, (g1 + 1) / 2, (g2 + 1) / 2


def _frequencias(cont):
    """Percentual de cada categoria sobre as respostas válidas do item (soma 100%)."""
    n = sum(cont.values())
    return {f"{ROTULOS[k]} (%)": (100 * cont[k] / n if n else math.nan) for k in range(1, 6)}


def analisa_grupo(dados, rotulos, nome, fatores, invertidas, expressao, n_respondentes):
    """Grau de certeza de um grupo de respondentes.

    dados          – DataFrame só com as respostas do grupo; colunas = posições originais
                     (0 = coluna A), valores 1..5 ou NaN;
    rotulos        – {posição: texto da pergunta};
    nome           – nome do grupo;
    fatores        – lista de Fator, na ordem que define as letras A, B, C... da rede;
    invertidas     – conjunto de posições de perguntas com sentido invertido (y = 6 − x);
    expressao      – rede OR/AND, ex. "AND(OR(A,B),C)";
    n_respondentes – quantas pessoas há no grupo.

    Devolve (linhas por item, linhas por fator, resultado do grupo, avisos).
    """
    linhas_itens, linhas_fatores, pares, avisos = [], [], [], []
    for fator in fatores:
        tot = {k: 0 for k in range(1, 6)}
        for j in fator.colunas:
            serie = pd.to_numeric(dados[j], errors="coerce")
            if j in invertidas:
                serie = 6 - serie
            cont = contagens(serie)
            for k in tot:
                tot[k] += cont[k]
            d, c = disc_conc(cont)
            gc = grau_concordancia(c, d)
            qt = sum(cont.values())
            mu1_i, mu2_i = (c / qt, d / qt) if qt else (math.nan, math.nan)
            g1_i, g2_i, g1n_i, g2n_i = graus(mu1_i, mu2_i)
            linhas_itens.append({
                "Grupo": nome, "Fator": fator.nome, "Coluna": letra_coluna(j),
                "Proposição": rotulos[j] + (" (invertida)" if j in invertidas else ""),
                **{ROTULOS[k]: cont[k] for k in range(1, 6)},
                "QT": qt, **_frequencias(cont), "Mediana": mediana_categoria(cont),
                "Dp": d, "Cp": c, "GCp": round(gc, 1), "Interpretação GCp": interpreta_gc(gc),
                "μ1 (crença)": mu1_i, "μ2 (descrença)": mu2_i,
                "G1 (certeza)": g1_i, "G2 (contradição)": g2_i, "G1n": g1n_i, "G2n": g2n_i,
            })
        nf = sum(tot.values())
        df_, cf = disc_conc(tot)
        if nf:
            mu1, mu2 = cf / nf, df_ / nf
        else:
            mu1 = mu2 = math.nan
            avisos.append(f"O fator '{fator.nome}' do grupo '{nome}' não tem nenhuma resposta válida, "
                          "por isso o resultado do grupo não pôde ser calculado.")
        g1, g2, g1n, g2n = graus(mu1, mu2)
        gcf = grau_concordancia(cf, df_)
        pares.append((mu1, mu2))
        linhas_fatores.append({
            "Grupo": nome, "Fator": fator.nome, "Letra na rede": letra_do_fator(len(pares) - 1),
            "Proposições": len(fator.colunas), "Respondentes": n_respondentes,
            "Df": df_, "Cf": cf, "nf": nf, "μ1 (crença)": mu1, "μ2 (descrença)": mu2,
            "G1 (certeza)": g1, "G2 (contradição)": g2, "G1n": g1n, "G2n": g2n,
            "GCf": round(gcf, 1), "Interpretação GCf": interpreta_gc(gcf),
            "Interpretação G1n": interpreta_g1n(g1n) if nf else "",
        })
    mu1r, mu2r = avalia_rede(expressao, pares)
    g1, g2, g1n, g2n = graus(mu1r, mu2r)
    nomes = ", ".join(f.nome.lower() for f in fatores)
    calculado = not math.isnan(g1n)
    resultado = {
        "Grupo": nome, "Respondentes": n_respondentes, "Fatores": nomes, "Rede": expressao,
        "μ1R": mu1r, "μ2R": mu2r, "G1 (certeza)": g1, "G2 (contradição)": g2, "G1n": g1n, "G2n": g2n,
        "Aderência": interpreta_g1n(g1n) if calculado else "",
        "Qualidade dos dados": interpreta_g2n(g2n) if calculado else "",
        "Síntese": (f"Pode-se afirmar que os respondentes ({nome.lower()}), no que concerne aos "
                    f"fatores {nomes}, com {interpreta_g2n(g2n)} (G2n={g2n:.4f}), possuem "
                    f"{interpreta_g1n(g1n)} (G1n={g1n:.4f})." if calculado else ""),
        "Frase simples (concordância)": frase_g1n(g1n),
        "Frase simples (qualidade dos dados)": frase_g2n(g2n),
    }
    return linhas_itens, linhas_fatores, resultado, avisos
