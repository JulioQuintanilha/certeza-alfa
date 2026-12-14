"""Gráfico do quadrado unitário do plano cartesiano (QUPC).

Origem no notebook: célula 18. Horizontal: G1, grau de certeza (falso ← → verdadeiro).
Vertical: G2, grau de contradição (indeterminação embaixo, inconsistência em cima).
Pontos azuis = fatores; estrela vermelha = resultado da rede.

Acréscimo aprovado: os nomes das quatro regiões nas bordas, como na Figura 1 do artigo.
Usa matplotlib.figure.Figure (sem pyplot), para funcionar tanto na janela quanto ao salvar.
"""

import math

from matplotlib.figure import Figure
from matplotlib.ticker import FuncFormatter

from .erros import ErroUsuario

def _br(valor, casas=3):
    """Número com vírgula decimal, como no resto do programa (0,887)."""
    return f"{valor:.{casas}f}".replace(".", ",").replace("-", "−")


_EIXO_BR = FuncFormatter(lambda v, _pos: _br(v, 2))


def criar_qupc(resultados_grupos, fatores):
    """Uma figura com um QUPC por grupo.

    resultados_grupos – linhas da tabela "Resultado" (uma por grupo);
    fatores           – linhas da tabela "Fatores".
    """
    n = max(1, len(resultados_grupos))
    fig = Figure(figsize=(5.6 * n, 6.0), dpi=100, layout="constrained")  # dpi fixo: igual em todo PC
    eixos = fig.subplots(1, n, squeeze=False)[0]
    for ax, res in zip(eixos, resultados_grupos):
        _desenha_grupo(ax, res, [f for f in fatores if f["Grupo"] == res["Grupo"]])
    return fig


def _desenha_grupo(ax, res, fatores):
    ax.axhline(0, color="#999", lw=0.8)
    ax.axvline(0, color="#999", lw=0.8)
    ax.plot([-1, 0, 1, 0, -1], [0, 1, 0, -1, 0], color="#bbb", lw=0.8, ls="--")

    # Nomes das regiões (Figura 1 do artigo)
    estilo = dict(color="#777777", fontsize=8, ha="center", va="center")
    ax.text(0, 0.94, "INCONSISTÊNCIA", **estilo)
    ax.text(0, -0.94, "INDETERMINAÇÃO", **estilo)
    # VERDADE fica fora da borda direita: muitos resultados caem perto de G1 = 1
    ax.text(1.03, 0.5, "VERDADE", rotation=-90, transform=ax.transAxes, **estilo)
    ax.text(-0.94, 0, "FALSIDADE", rotation=90, **estilo)

    i = 0
    for f in fatores:
        x, y = f["G1 (certeza)"], f["G2 (contradição)"]
        if math.isnan(x) or math.isnan(y):
            continue
        ax.scatter(x, y, s=40, color="#5b8def")
        ax.annotate(f"{f['Fator']} ({_br(x)})", (x, y), textcoords="offset points",
                    xytext=(-10, 22 + 14 * i), ha="right", fontsize=8,
                    arrowprops=dict(arrowstyle="-", color="#999", lw=0.6))
        i += 1
    g1, g2 = res["G1 (certeza)"], res["G2 (contradição)"]
    if math.isnan(g1) or math.isnan(g2):
        ax.text(0, 0.5, "Resultado não calculado", ha="center", color="#d9534f")
    else:
        ax.scatter(g1, g2, s=90, marker="*", color="#d9534f", zorder=5,
                   label=f"Resultado ({_br(g1)}; {_br(g2)})")
        ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.13), fontsize=8, frameon=False)
    ax.xaxis.set_major_formatter(_EIXO_BR)
    ax.yaxis.set_major_formatter(_EIXO_BR)
    ax.set_xlim(-1, 1)
    ax.set_ylim(-1, 1)
    ax.set_aspect("equal")
    ax.set_xlabel("G1 — grau de certeza (falso ← → verdadeiro)")
    ax.set_ylabel("G2 — grau de contradição (indeterminação ← → inconsistência)")
    ax.set_title(f"QUPC — {res['Grupo']} (n={res['Respondentes']})")


def salvar_imagem(fig, caminho, dpi=150):
    """Salva o gráfico como imagem (.png)."""
    try:
        fig.savefig(caminho, dpi=dpi)
    except PermissionError:
        raise ErroUsuario("Não consegui salvar a imagem: o arquivo está aberto em outro programa "
                          "ou a pasta não permite gravação. Escolha outro nome ou outra pasta.")
