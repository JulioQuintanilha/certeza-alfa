"""Faixas de interpretação e frases simples.

Origem no notebook: célula 10 (interpreta_gc, interpreta_g1n, interpreta_g2n) e célula 20
(interpreta_alfa). As faixas estão copiadas sem nenhuma alteração:
  - GC (grau de concordância): Davis (1976), Quadro 1 do artigo;
  - G1n e G2n: Davis (1976), Quadro 2 do artigo;
  - alfa de Cronbach: George e Mallery (2003).

As "frases simples" apenas reescrevem as mesmas faixas em linguagem do dia a dia, para a tela
de resultados. Elas usam a interpretação oficial como chave, então nunca mudam de faixa.
"""

import math

import numpy as np


def interpreta_gc(gc):
    """Grau de concordância (0 a 100) → frase do Quadro 1 (Davis, 1976, adaptado)."""
    faixas = [(90, "concordância muito forte"), (80, "concordância substancial"),
              (70, "concordância moderada"), (60, "concordância baixa"),
              (50, "concordância desprezível"), (40, "discordância desprezível"),
              (30, "discordância baixa"), (20, "discordância moderada"),
              (10, "discordância substancial")]
    return next((t for lim, t in faixas if gc >= lim), "discordância muito forte")


def interpreta_g1n(v):
    """Grau de certeza normalizado → aderência (Quadro 2)."""
    faixas = [(0.9, "aderência ampla"), (0.7, "aderência substancial"),
              (0.3, "aderência moderada"), (0.1, "aderência baixa")]
    return next((t for lim, t in faixas if v >= lim), "aderência desprezível")


def interpreta_g2n(v):
    """Grau de contradição normalizado → qualidade dos dados (Quadro 2)."""
    faixas = [(0.9, "dados muito contraditórios"), (0.7, "dados conflitantes"),
              (0.3, "dados consistentes"), (0.1, "dados incompletos")]
    return next((t for lim, t in faixas if v >= lim), "dados que são ignorados")


def interpreta_alfa(a):
    """Alfa de Cronbach → qualidade da consistência interna (George e Mallery, 2003)."""
    if a is None or np.isnan(a):
        return "indefinido"
    faixas = [(0.9, "excelente"), (0.8, "bom"), (0.7, "aceitável"), (0.6, "questionável"), (0.5, "pobre")]
    return next((t for lim, t in faixas if a >= lim), "inaceitável")


# ---------------------------------------------------------------------------------------------
# Frases simples para a tela de resultados (mesmas faixas, outra redação)
# ---------------------------------------------------------------------------------------------

FRASES_G1N = {
    "aderência ampla": "Os respondentes concordam amplamente com as afirmações.",
    "aderência substancial": "Os respondentes concordam em grande parte com as afirmações.",
    "aderência moderada": "As opiniões dos respondentes estão divididas.",
    "aderência baixa": "Os respondentes concordam pouco com as afirmações.",
    "aderência desprezível": "Os respondentes praticamente não concordam com as afirmações.",
}

FRASES_G2N = {
    "dados muito contraditórios": "As respostas são muito contraditórias.",
    "dados conflitantes": "As respostas são conflitantes.",
    "dados consistentes": "As respostas são consistentes.",
    "dados incompletos": "As respostas são incompletas.",
    "dados que são ignorados": "As respostas devem ser desconsideradas.",
}

SEM_RESULTADO = "Não foi possível calcular o resultado deste grupo."


def frase_g1n(v):
    """Frase simples sobre a concordância do grupo."""
    return SEM_RESULTADO if math.isnan(v) else FRASES_G1N[interpreta_g1n(v)]


def frase_g2n(v):
    """Frase simples sobre a qualidade dos dados do grupo."""
    return "" if math.isnan(v) else FRASES_G2N[interpreta_g2n(v)]
