"""Aparência do programa: temas claro e escuro, escala de fontes e foco visível.

As cores têm nomes por função (texto, primário, borda...), não por aparência. Cada tema
define os mesmos nomes, e a folha de estilo é gerada a partir deles. O teste
testes/test_estilo.py confere o contraste de cada par (WCAG 2.2: 4,5:1 para texto e 3:1 para
bordas de componentes).

As fontes usam pontos (pt) e acompanham a fonte do sistema: se o Windows estiver com o texto
maior, o programa também fica.
"""

import sys
from pathlib import Path
from string import Template

from PySide6.QtCore import QSettings
from PySide6.QtGui import QColor, QGuiApplication, QPalette

TEMAS = {
    "claro": {
        "fundo": "#efefef", "base": "#ffffff", "base_alt": "#f5f7fb",
        "texto": "#1d2b44", "texto_2": "#3d4a5c", "texto_3": "#56667f",
        "primario": "#2f6fd6", "primario_hover": "#255bb3", "sobre_primario": "#ffffff",
        "botao": "#e8eef8", "botao_hover": "#d9e4f5", "borda": "#6f82a6", "foco": "#1d2b44", "link": "#2457b8",
        "contorno": "#2457b8",
        "cartao": "#f4f7fc", "cartao_borda": "#c9d4e6",
        "aviso": "#fff8e1", "aviso_borda": "#d9b84a", "aviso_texto": "#3d3215",
        "erro": "#b3261e", "ok": "#1e7b34",
        "inativo": "#f1f1f1", "inativo_texto": "#8a8a8a",
        "selecao": "#2f6fd6", "sobre_selecao": "#ffffff",
    },
    "escuro": {
        "fundo": "#1b2029", "base": "#141820", "base_alt": "#1f2530",
        "texto": "#e7ecf4", "texto_2": "#c6cfdc", "texto_3": "#a3b0c4",
        "primario": "#2f66c4", "primario_hover": "#3a72d0", "sobre_primario": "#ffffff",
        "botao": "#2a3240", "botao_hover": "#344055", "borda": "#7f8ea8", "foco": "#9cc2ff", "link": "#8db6ff",
        "contorno": "#8db6ff",
        "cartao": "#232a36", "cartao_borda": "#3c4658",
        "aviso": "#3a321c", "aviso_borda": "#a08a3c", "aviso_texto": "#f3e6c0",
        "erro": "#ff8a80", "ok": "#7ddc8f",
        "inativo": "#252b35", "inativo_texto": "#7d8796",
        "selecao": "#2f66c4", "sobre_selecao": "#ffffff",
    },
}

# Escala de fontes (pt), terça maior (×1,25) a partir de 12 pt = 16 px em tela de 96 dpi.
ESCALA = {"legenda": 10.5, "corpo": 12, "destaque": 15, "titulo": 19}

_ESTILO = Template("""
* { font-size: ${corpo}pt; }  /* a cor do texto vem da paleta (assim itens desativados ficam cinza) */
QLabel#titulo { font-size: ${titulo}pt; font-weight: 600; }
QLabel#explicacao { color: ${texto_2}; }
QLabel#frase { font-size: ${destaque}pt; font-weight: 600; }
QLabel#erro { color: ${erro}; }
QLabel#ok { color: ${ok}; }
QLabel#legenda { font-size: ${legenda}pt; color: ${texto_3}; }

/* Botões com contorno: fundo claro, borda e texto azuis e um ícone à esquerda */
QPushButton, QToolButton {
    min-height: 40px; padding: 4px 16px; border-radius: 4px;  /* borda 1px + 4px = 5px */
    background: ${base}; border: 1px solid ${contorno}; color: ${contorno};
}
QPushButton:hover, QToolButton:hover { background: ${botao}; }
QPushButton:pressed, QToolButton:pressed, QToolButton:checked { background: ${botao_hover}; }
QPushButton:disabled, QToolButton:disabled { background: transparent; color: ${inativo_texto};
    border-color: ${cartao_borda}; }
QPushButton#principal { font-size: ${destaque}pt; min-height: 64px; min-width: 300px; }
/* O próximo passo da tela: mesmo estilo, com fundo azul claro e borda mais grossa */
QPushButton#principal[cta="true"], QPushButton#destaque[cta="true"], QPushButton#avancar[cta="true"] {
    background: ${botao}; border: 2px solid ${contorno}; font-weight: 600;
    padding: 3px 15px;  /* borda 2px + 3px = 5px: o botão não muda de tamanho ao ficar em destaque */
}
QPushButton#principal[cta="true"]:hover, QPushButton#destaque[cta="true"]:hover,
QPushButton#avancar[cta="true"]:hover { background: ${botao_hover}; }
QPushButton#avancar, QPushButton#voltar { min-width: 140px; }
QToolButton#ajuda { min-height: 24px; min-width: 24px; max-width: 24px; max-height: 24px;
    padding: 0; border-radius: 12px; font-weight: 700; }

/* Etapas no topo: a atual em destaque; as já feitas são clicáveis */
QPushButton#passo { min-height: 30px; padding: 2px 10px; border: none; background: transparent;
    font-size: ${legenda}pt; color: ${texto_3}; }
QPushButton#passo:enabled { color: ${link}; text-decoration: underline; }
QPushButton#passo:enabled:hover { background: ${botao_hover}; }
QPushButton#passo[atual="true"] { color: ${texto}; font-weight: 700; text-decoration: none; }

/* Foco do teclado sempre visível (WCAG 2.4.7). As regras com # repetem o foco porque são mais
   específicas que :focus e o apagariam (botões azuis e links das etapas). */
QPushButton:focus, QToolButton:focus, QPushButton#principal:focus, QPushButton#destaque:focus,
QPushButton#avancar:focus, QPushButton#principal[cta="true"]:focus, QPushButton#destaque[cta="true"]:focus,
QPushButton#avancar[cta="true"]:focus { border: 3px solid ${foco}; }
QPushButton#passo:focus { border: 2px solid ${foco}; }
QListWidget:focus, QTableView:focus, QTableWidget:focus, QLineEdit:focus, QComboBox:focus,
QTabBar:focus { border: 2px solid ${foco}; }
QRadioButton:focus, QCheckBox:focus { border: 2px solid ${foco}; border-radius: 4px; }

QRadioButton, QCheckBox { spacing: 10px; padding: 4px 4px; }

/* Caixinhas e opções desenhadas aqui (o desenho padrão some no tema escuro) */
QCheckBox::indicator, QListView::indicator, QTableView::indicator {
    width: 18px; height: 18px; border: 2px solid ${borda}; border-radius: 4px; background: ${base}; }
QCheckBox::indicator:checked, QListView::indicator:checked, QTableView::indicator:checked {
    background: ${primario}; border-color: ${primario}; image: url("${marcado}"); }
QCheckBox::indicator:disabled, QListView::indicator:disabled { border-color: ${inativo_texto}; }
QRadioButton::indicator { width: 18px; height: 18px; border: 2px solid ${borda}; border-radius: 11px;
    background: ${base}; }
QRadioButton::indicator:checked { background: qradialgradient(cx:0.5, cy:0.5, radius:0.5, fx:0.5, fy:0.5,
    stop:0 ${primario}, stop:0.55 ${primario}, stop:0.65 ${base}, stop:1 ${base}); border-color: ${primario}; }
QListWidget, QTableView, QTableWidget, QLineEdit, QComboBox {
    background: ${base}; border: 1px solid ${borda}; border-radius: 4px; }
QLineEdit, QComboBox { min-height: 36px; padding: 2px 8px; }
/* Lista que abre na caixa de seleção (sem isto, a opção sob o mouse ficava branca sobre branco) */
QComboBox QAbstractItemView { background: ${base}; color: ${texto}; border: 1px solid ${borda};
    selection-background-color: ${botao_hover}; selection-color: ${texto}; outline: 0; }
QComboBox QAbstractItemView::item { min-height: 34px; padding: 2px 8px; }
QComboBox QAbstractItemView::item:hover, QComboBox QAbstractItemView::item:selected {
    background: ${botao_hover}; color: ${texto}; }
/* Listas de perguntas: a linha clicada fica inteira em azul claro (a caixinha azul continua visível) */
QListWidget#perguntas::item:hover { background: ${base_alt}; }
QListWidget#perguntas::item:selected { background: ${botao_hover}; color: ${texto}; }
QTableView, QTableWidget { alternate-background-color: ${base_alt}; gridline-color: ${cartao_borda}; }
QListWidget::item { padding: 6px 4px; }
QListWidget::item:selected, QTableView::item:selected { background: ${selecao}; color: ${sobre_selecao}; }
QHeaderView::section { background: ${cartao}; color: ${texto}; border: 1px solid ${cartao_borda}; padding: 4px; }
QTabBar::tab { background: ${botao}; border: 1px solid ${borda}; padding: 8px 14px; margin-right: 2px; }
QTabBar::tab:selected { background: ${base}; font-weight: 600; }
QTabWidget::pane { border: 1px solid ${borda}; }
QMenu { font-size: ${corpo}pt; background: ${base}; border: 1px solid ${borda}; padding: 4px; }
QMenu::item { padding: 12px 28px; border-radius: 4px; }
QMenu::item:selected { background: ${botao_hover}; color: ${texto}; }
QToolTip { background: ${base}; color: ${texto}; border: 1px solid ${borda}; }
/* "Minhas análises": lista limpa, só com linhas horizontais (como o brModelo) */
QTableWidget#biblioteca, QTableWidget#biblioteca:focus { border: none; background: transparent; }
QTableWidget#biblioteca::item { padding: 6px 8px; border-bottom: 1px solid ${cartao_borda}; }
QTableWidget#biblioteca::item:selected { background: ${botao_hover}; color: ${texto}; }
QTableWidget#biblioteca QHeaderView { background: transparent; }
QTableWidget#biblioteca QHeaderView::section { background: transparent; border: none;
    border-bottom: 2px solid ${borda}; font-weight: 700; padding: 8px; }
QToolButton#acao { min-height: 36px; min-width: 36px; max-width: 36px; padding: 0;
    border: none; background: transparent; border-radius: 6px; }
QToolButton#acao:hover { background: ${botao}; }
QToolButton#acao:focus { border: 2px solid ${foco}; }
QToolButton#tema { min-width: 42px; max-width: 42px; padding: 0; }
QToolButton#tema:focus { border: 3px solid ${foco}; }
QFrame#cartao { background: ${cartao}; border: 1px solid ${cartao_borda}; border-radius: 8px; }
QFrame#avisos { background: ${aviso}; border: 1px solid ${aviso_borda}; border-radius: 8px; }
QFrame#avisos QLabel { color: ${aviso_texto}; }
QFrame#rodape { border-top: 1px solid ${cartao_borda}; }
""")


def fator_de_fonte():
    """Quanto a fonte do sistema está maior que o padrão do Windows (9 pt)."""
    pt = QGuiApplication.font().pointSizeF()
    return max(1.0, pt / 9.0) if pt > 0 else 1.0


# Imagem do "✓" das caixinhas (PNG: não depende do suporte a SVG no programa empacotado)
PASTA_PROGRAMA = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))  # no .exe: _MEIPASS
MARCADO = (PASTA_PROGRAMA / "recursos" / "marcado.png").as_posix()


def folha_de_estilo(nome, fator=1.0, marcado=MARCADO):
    valores = dict(TEMAS[nome], marcado=marcado)
    valores.update({k: f"{round(v * fator, 1):g}" for k, v in ESCALA.items()})
    return _ESTILO.substitute(valores)


def paleta(nome):
    """Paleta do Qt para o tema (cores que a folha de estilo não cobre, como as caixas de marcar)."""
    t = {k: QColor(v) for k, v in TEMAS[nome].items()}
    p = QPalette()
    for papel, cor in [(QPalette.Window, "fundo"), (QPalette.WindowText, "texto"), (QPalette.Base, "base"),
                       (QPalette.AlternateBase, "base_alt"), (QPalette.Text, "texto"),
                       (QPalette.Button, "botao"), (QPalette.ButtonText, "texto"),
                       (QPalette.Highlight, "selecao"), (QPalette.HighlightedText, "sobre_selecao"),
                       (QPalette.ToolTipBase, "base"), (QPalette.ToolTipText, "texto"),
                       (QPalette.PlaceholderText, "texto_3"), (QPalette.Link, "link")]:
        p.setColor(papel, t[cor])
    for papel in (QPalette.WindowText, QPalette.Text, QPalette.ButtonText):
        p.setColor(QPalette.Disabled, papel, t["inativo_texto"])
    return p


def aplicar_tema(app, nome):
    app.setProperty("tema", nome)  # os ícones dos botões leem daqui a cor do tema
    app.setPalette(paleta(nome))
    app.setStyleSheet(folha_de_estilo(nome, fator_de_fonte()))


def configuracoes():
    return QSettings("CertezaAlfa", "CertezaAlfa")


def tema_inicial(ajustes):
    """Tema escolhido antes pelo usuário; na primeira vez, o mesmo do Windows."""
    salvo = ajustes.value("tema")
    if salvo in TEMAS:
        return salvo
    try:
        from PySide6.QtCore import Qt
        escuro = QGuiApplication.styleHints().colorScheme() == Qt.ColorScheme.Dark
    except AttributeError:  # Qt anterior à 6.5
        escuro = False
    return "escuro" if escuro else "claro"


def repolir(widget):
    """Reaplica o estilo depois de mudar uma propriedade usada na folha de estilo."""
    widget.style().unpolish(widget)
    widget.style().polish(widget)
    widget.update()


def marcar_cta(botao, ativo):
    """Liga/desliga o destaque azul (só um botão azul por tela)."""
    if botao.property("cta") != ativo:
        botao.setProperty("cta", ativo)
        repolir(botao)


# ---------------------------------------------------------------------------------------------
# Contraste (WCAG 2.2), usado nos testes
# ---------------------------------------------------------------------------------------------

def _luminancia(hexa):
    r, g, b = (int(hexa.lstrip("#")[i:i + 2], 16) / 255 for i in (0, 2, 4))
    f = lambda c: c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4  # noqa: E731
    return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b)


def contraste(a, b):
    la, lb = sorted((_luminancia(a), _luminancia(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


# (frente, fundo, mínimo) que cada tema precisa cumprir
PARES_CONTRASTE = [
    ("texto", "fundo", 4.5), ("texto_2", "fundo", 4.5), ("texto_3", "fundo", 4.5),
    ("texto", "base", 4.5), ("texto", "base_alt", 4.5), ("texto", "cartao", 4.5), ("texto_2", "cartao", 4.5),
    ("texto", "botao", 4.5), ("texto", "botao_hover", 4.5), ("sobre_primario", "primario", 4.5),
    ("sobre_primario", "primario_hover", 4.5), ("link", "fundo", 4.5), ("erro", "fundo", 4.5),
    ("ok", "fundo", 4.5), ("ok", "cartao", 4.5), ("erro", "cartao", 4.5), ("aviso_texto", "aviso", 4.5),
    ("sobre_selecao", "selecao", 4.5), ("borda", "fundo", 3.0), ("borda", "base", 3.0),
    ("foco", "fundo", 3.0), ("foco", "botao", 3.0), ("foco", "base", 3.0),
    ("contorno", "base", 4.5), ("contorno", "botao", 4.5), ("contorno", "botao_hover", 4.5),
    ("contorno", "fundo", 4.5),
]
