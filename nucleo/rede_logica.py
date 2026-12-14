"""Rede lógica OR/AND que combina os fatores (lógica paraconsistente anotada).

Origem no notebook: célula 10, função avalia_rede. A regra é a mesma:
  - OR  = maior valor, separadamente em μ1 (crença) e em μ2 (descrença);
  - AND = menor valor, separadamente em μ1 e em μ2.

Diferença de implementação (não de cálculo): o notebook usava eval() do Python para ler a
expressão. Aqui a expressão é só analisada (ast.parse, sem executar nada) e aceita SOMENTE
letras de fatores dentro de AND(...) e OR(...). Nenhum texto digitado vira código.

Formato aceito: A, AND(A,B), OR(A,B,C), AND(OR(A,B),C) ... (maiúsculas ou minúsculas).
"""

import ast
import math

from .erros import ErroUsuario

ERRO_ESCRITA = ("A combinação tem um erro de escrita. Use as letras dos fatores dentro de AND( ) ou "
                "OR( ), separadas por vírgulas, como em AND(OR(A,B),C).")


def letra_do_fator(i):
    """0 → A, 1 → B, ..."""
    return chr(65 + i)


def analisar(expressao, n_fatores):
    """Lê a expressão e devolve a árvore da rede. Lança ErroUsuario se houver erro.

    Árvore: ("FATOR", índice) ou ("AND"/"OR", [filhos]).
    """
    if n_fatores < 1:
        raise ErroUsuario("Crie pelo menos um fator antes de montar a combinação.")
    texto = str(expressao).strip().upper()
    if not texto:
        raise ErroUsuario("A combinação está vazia. Monte-a usando as letras dos fatores, AND e OR.")
    try:
        no = ast.parse(texto, mode="eval").body
    except SyntaxError:
        raise ErroUsuario(ERRO_ESCRITA)
    return _converte(no, n_fatores)


def _converte(no, n):
    if isinstance(no, ast.Name) and len(no.id) == 1:
        i = ord(no.id) - 65
        if not 0 <= i < n:
            raise ErroUsuario(f"A letra {no.id} não corresponde a nenhum fator. "
                              f"Os fatores vão de A até {letra_do_fator(n - 1)}.")
        return ("FATOR", i)
    if (isinstance(no, ast.Call) and isinstance(no.func, ast.Name) and no.func.id in ("AND", "OR")
            and no.args and not no.keywords):
        return (no.func.id, [_converte(a, n) for a in no.args])
    raise ErroUsuario(ERRO_ESCRITA)


def fatores_usados(arvore):
    """Conjunto dos índices de fatores que aparecem na rede."""
    if arvore[0] == "FATOR":
        return {arvore[1]}
    return set().union(*(fatores_usados(f) for f in arvore[1]))


def _avaliar(arvore, pares):
    if arvore[0] == "FATOR":
        return pares[arvore[1]]
    xs = [_avaliar(f, pares) for f in arvore[1]]
    if arvore[0] == "OR":
        return (max(x[0] for x in xs), max(x[1] for x in xs))
    return (min(x[0] for x in xs), min(x[1] for x in xs))


def avalia_rede(expressao, pares):
    """Aplica a rede OR/AND sobre os pares (μ1, μ2) de cada fator, na ordem A, B, C...

    Mesmo resultado da função avalia_rede do notebook. Se algum fator usado não tiver valor
    (NaN), o resultado também fica sem valor.
    """
    arvore = analisar(expressao, len(pares))
    usados = [pares[i] for i in fatores_usados(arvore)]
    if any(math.isnan(v) for par in usados for v in par):
        return (math.nan, math.nan)
    return _avaliar(arvore, pares)
