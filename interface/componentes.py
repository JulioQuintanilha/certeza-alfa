"""Peças reaproveitadas pelas telas: títulos, ajuda "?", caixa de avisos e tabela."""

import math
import numbers

from PySide6.QtCore import QAbstractTableModel, QEvent, QObject, QPointF, QRectF, QSize, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPainterPath, QPen, QPixmap
from PySide6.QtWidgets import (QAbstractButton, QApplication, QCheckBox, QFrame, QHBoxLayout, QHeaderView, QInputDialog, QLabel,
                               QLineEdit, QMessageBox, QStyle, QStyledItemDelegate, QStyleOptionViewItem,
                               QTableView, QToolButton, QVBoxLayout, QWidget)

from .ajuda import AJUDA
from .estilo import TEMAS


def rotulo(texto, nome=None, quebra=True):
    """QLabel com estilo (nome = titulo, explicacao, frase, erro, ok)."""
    lbl = QLabel(texto)
    if nome:
        lbl.setObjectName(nome)
    lbl.setWordWrap(quebra)
    return lbl


def mostrar_ajuda(pai, titulo, texto):
    QMessageBox.information(pai, titulo, texto)


class BotaoAjuda(QToolButton):
    """Botão "?" que explica um número em uma frase."""

    def __init__(self, titulo, texto):
        super().__init__()
        self.setObjectName("ajuda")
        self.setText("?")
        self.setToolTip(texto)
        self.setAccessibleName(f"Ajuda: {titulo}")  # o leitor de tela não lê só "ponto de interrogação"
        self.setAccessibleDescription(texto)
        self.setCursor(Qt.PointingHandCursor)
        self.clicked.connect(lambda: mostrar_ajuda(self, titulo, texto))


class CaixaAvisos(QFrame):
    """Lista de avisos em fundo amarelo; some quando não há avisos."""

    def __init__(self):
        super().__init__()
        self.setObjectName("avisos")
        self._layout = QVBoxLayout(self)
        self.hide()

    def mostrar(self, avisos, titulo="Avisos"):
        while self._layout.count():
            self._layout.takeAt(0).widget().deleteLater()
        if not avisos:
            self.hide()
            return
        self._layout.addWidget(rotulo(f"<b>{titulo} ({len(avisos)})</b>"))
        for a in avisos:
            self._layout.addWidget(rotulo("• " + a))
        self.show()


def formatar(valor, casas=4):
    """Número com vírgula decimal; vazio vira traço."""
    if isinstance(valor, float):
        return "—" if math.isnan(valor) else f"{valor:.{casas}f}".replace(".", ",")
    return str(valor)


class ModeloTabela(QAbstractTableModel):
    """Mostra um DataFrame do pandas numa tabela, só para leitura."""

    def __init__(self, df):
        super().__init__()
        self.df = df

    def rowCount(self, _=None):
        return len(self.df)

    def columnCount(self, _=None):
        return self.df.shape[1]

    def data(self, indice, papel=Qt.DisplayRole):
        valor = self.df.iat[indice.row(), indice.column()]
        if papel == Qt.DisplayRole:
            return formatar(valor, 1 if "(%)" in str(self.df.columns[indice.column()]) else 4)
        if papel == Qt.TextAlignmentRole and isinstance(valor, numbers.Number):
            return int(Qt.AlignRight | Qt.AlignVCenter)
        return None

    def headerData(self, secao, orientacao, papel=Qt.DisplayRole):
        if orientacao != Qt.Horizontal:
            return str(secao + 1) if papel == Qt.DisplayRole else None
        nome = str(self.df.columns[secao])
        if papel == Qt.DisplayRole:
            return f"{nome}  (?)" if nome in AJUDA else nome
        if papel == Qt.ToolTipRole:
            return AJUDA.get(nome)
        return None


class Tabela(QWidget):
    """Tabela com dica: clicar no título de uma coluna com (?) explica o que ela significa.

    essenciais – colunas mostradas de início; as outras aparecem ao marcar "Mostrar todas as
    colunas". None = mostra todas, sem a opção.
    """

    def __init__(self, df, dica=True, essenciais=None):
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        if dica:
            layout.addWidget(rotulo("Clique no título de uma coluna marcada com (?) para ver o que ela "
                                    "significa.", "explicacao"))
        self.todas = None
        if essenciais is not None:
            self.todas = QCheckBox(f"Mostrar todas as colunas ({df.shape[1]}). "
                                   "O relatório em Excel sempre traz todas.")
            self.todas.toggled.connect(self._mostrar_colunas)
            layout.addWidget(self.todas)
        self.view = QTableView()
        self.view.setModel(ModeloTabela(df))
        self.view.setAlternatingRowColors(True)
        self.view.setWordWrap(False)
        cab = self.view.horizontalHeader()
        cab.setSectionResizeMode(QHeaderView.Interactive)
        self.view.resizeColumnsToContents()
        for c in range(df.shape[1]):
            self.view.setColumnWidth(c, min(self.view.columnWidth(c), 420))
        cab.sectionClicked.connect(lambda s: self._ajuda(df.columns[s]))
        layout.addWidget(self.view)
        self._essenciais = set(essenciais or df.columns)
        self._colunas = list(df.columns)
        self._mostrar_colunas(False)

    def _mostrar_colunas(self, todas):
        for c, nome in enumerate(self._colunas):
            self.view.setColumnHidden(c, not todas and nome not in self._essenciais)

    def _ajuda(self, coluna):
        if coluna in AJUDA:
            mostrar_ajuda(self, coluna, AJUDA[coluna])


class SemContornoDeFoco(QStyledItemDelegate):
    """Não desenha o contorno translúcido em volta do item clicado: a linha selecionada, em cor
    sólida, já mostra onde se está (inclusive para quem usa o teclado)."""

    def paint(self, pintor, opcao, indice):
        opcao = QStyleOptionViewItem(opcao)
        opcao.state &= ~QStyle.StateFlag.State_HasFocus
        super().paint(pintor, opcao, indice)


class _CliqueNaLinha(QObject):
    """Filtro de eventos de alternar_ao_clicar (precisa existir enquanto a lista existir)."""

    LARGURA_CAIXA = 36  # área da caixinha + margem, a partir da esquerda da linha

    def __init__(self, lista):
        super().__init__(lista)
        self.lista = lista
        self.ignorar_soltar = False

    def _indice_no_texto(self, pos):
        indice = self.lista.indexAt(pos)
        if not indice.isValid() or indice.column() != 0:
            return None
        if not (indice.flags() & Qt.ItemIsUserCheckable and indice.flags() & Qt.ItemIsEnabled):
            return None
        if pos.x() - self.lista.visualRect(indice).left() < self.LARGURA_CAIXA:
            return None  # clique na caixinha: o próprio Qt marca/desmarca
        return indice

    def eventFilter(self, _obj, evento):
        tipo = evento.type()
        if tipo not in (QEvent.MouseButtonRelease, QEvent.MouseButtonDblClick) \
                or evento.button() != Qt.LeftButton:
            return False
        indice = self._indice_no_texto(evento.position().toPoint())
        if indice is None:
            return False
        if tipo == QEvent.MouseButtonDblClick:  # clique duplo vale como um clique só
            self.ignorar_soltar = True
            return True
        if self.ignorar_soltar:
            self.ignorar_soltar = False
            return False
        marcado = indice.data(Qt.CheckStateRole) in (Qt.Checked, Qt.Checked.value)
        self.lista.model().setData(indice, Qt.Unchecked if marcado else Qt.Checked, Qt.CheckStateRole)
        return False


def alternar_ao_clicar(lista):
    """Clicar em qualquer ponto do texto da linha marca/desmarca, não só na caixinha.

    Serve para QListWidget e para a 1ª coluna de QTableWidget (nas outras colunas da tabela o
    clique continua servindo para editar).
    """
    lista.viewport().installEventFilter(_CliqueNaLinha(lista))
    lista.setItemDelegate(SemContornoDeFoco(lista))


# ---------------------------------------------------------------------------------------------
# Janelinhas de confirmação, com os botões escritos em português
# ---------------------------------------------------------------------------------------------

def pedir_texto(pai, titulo, rotulo_campo, texto="", botao="OK"):
    """Pede um texto (ex.: nome). Devolve o texto, ou None se a pessoa cancelar."""
    dialogo = QInputDialog(pai)
    dialogo.setWindowTitle(titulo)
    dialogo.setLabelText(rotulo_campo)
    dialogo.setTextValue(texto)
    dialogo.setOkButtonText(botao)
    dialogo.setCancelButtonText("Cancelar")
    dialogo.setTextEchoMode(QLineEdit.Normal)
    dialogo.resize(520, dialogo.sizeHint().height())
    return dialogo.textValue().strip() if dialogo.exec() else None


def confirmar(pai, titulo, texto, botao):
    """Pergunta antes de agir. O botão padrão é "Cancelar", para um Enter sem querer não agir."""
    caixa = QMessageBox(pai)
    caixa.setWindowTitle(titulo)
    caixa.setText(texto)
    caixa.setIcon(QMessageBox.Question)
    sim = caixa.addButton(botao, QMessageBox.AcceptRole)
    nao = caixa.addButton("Cancelar", QMessageBox.RejectRole)
    caixa.setDefaultButton(nao)
    caixa.exec()
    return caixa.clickedButton() is sim


# ---------------------------------------------------------------------------------------------
# Ícones desenhados na cor do tema (sem arquivos de imagem)
# ---------------------------------------------------------------------------------------------

def icone(nome, cor, tamanho=20):
    """Ícone simples de linha, desenhado aqui (sem arquivos de imagem).

    Nomes: renomear (lápis), duplicar, baixar, apagar (lixeira), sol, lua, nova (círculo com +),
    mais, importar, pasta, casa, voltar, avancar, planilha, arquivo, marcar, desmarcar, intervalo,
    ajuda (círculo com ?).
    """
    return QIcon(_desenho(nome, cor, tamanho))


def _desenho(nome, cor, tamanho):
    escala = 3  # desenha com folga para ficar nítido em telas com escala
    imagem = QPixmap(tamanho * escala, tamanho * escala)
    imagem.fill(Qt.transparent)
    p = QPainter(imagem)
    p.setRenderHint(QPainter.Antialiasing)
    p.scale(tamanho * escala / 24, tamanho * escala / 24)  # desenho numa grade de 24 × 24
    p.setPen(QPen(QColor(cor), 2, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    caminho = QPainterPath()
    caminho.setFillRule(Qt.OddEvenFill)

    def linha_(*pontos):
        caminho.moveTo(QPointF(*pontos[0]))
        for ponto in pontos[1:]:
            caminho.lineTo(QPointF(*ponto))

    if nome == "renomear":
        linha_((4, 20), (4, 16), (15.5, 4.5), (19.5, 8.5), (8, 20), (4, 20))
        linha_((13, 7), (17, 11))
    elif nome == "duplicar":
        caminho.addRoundedRect(QRectF(9, 9, 11, 11), 2, 2)
        linha_((15, 9), (15, 6), (13, 4), (6, 4), (4, 6), (4, 13), (6, 15), (9, 15))
    elif nome == "baixar":
        linha_((12, 4), (12, 15))
        linha_((7, 10), (12, 15), (17, 10))
        linha_((5, 20), (19, 20))
    elif nome == "apagar":
        linha_((4, 7), (20, 7))
        linha_((9, 7), (9, 4), (15, 4), (15, 7))
        linha_((6, 7), (7, 20), (17, 20), (18, 7))
        linha_((10, 11), (10, 16))
        linha_((14, 11), (14, 16))
    elif nome == "sol":
        caminho.addEllipse(QPointF(12, 12), 4, 4)
        for k in range(8):  # 8 raios
            angulo = math.radians(45 * k)
            c, s = math.cos(angulo), math.sin(angulo)
            linha_((12 + 7 * c, 12 + 7 * s), (12 + 9.5 * c, 12 + 9.5 * s))
    elif nome == "lua":
        disco, sombra = QPainterPath(), QPainterPath()
        disco.addEllipse(QPointF(12, 12), 8, 8)
        sombra.addEllipse(QPointF(16.5, 8), 7, 7)
        caminho = disco.subtracted(sombra)  # lua crescente
    elif nome == "nova":  # círculo cheio com um + vazado
        caminho.addEllipse(QPointF(12, 12), 9.5, 9.5)
        mais = QPainterPath()
        mais.addRect(QRectF(11, 6.5, 2, 11))
        mais.addRect(QRectF(6.5, 11, 11, 2))
        caminho = caminho.subtracted(mais.simplified())
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(cor))
    elif nome == "mais":
        linha_((12, 5), (12, 19))
        linha_((5, 12), (19, 12))
    elif nome == "importar":
        linha_((12, 15), (12, 4))
        linha_((7, 9), (12, 4), (17, 9))
        linha_((4, 14), (4, 20), (20, 20), (20, 14))
    elif nome == "pasta":
        linha_((3, 18), (3, 6), (9, 6), (11, 8.5), (21, 8.5), (21, 18), (3, 18))
    elif nome == "casa":
        linha_((3.5, 11.5), (12, 4), (20.5, 11.5))
        linha_((6, 9.5), (6, 20), (18, 20), (18, 9.5))
        linha_((10, 20), (10, 14), (14, 14), (14, 20))
    elif nome == "voltar":
        linha_((19, 12), (5, 12))
        linha_((11, 6), (5, 12), (11, 18))
    elif nome == "avancar":
        linha_((5, 12), (19, 12))
        linha_((13, 6), (19, 12), (13, 18))
    elif nome == "planilha":
        caminho.addRoundedRect(QRectF(4, 4, 16, 16), 2, 2)
        linha_((4, 9.5), (20, 9.5))
        linha_((4, 14.5), (20, 14.5))
        linha_((10, 4), (10, 20))
    elif nome == "arquivo":
        linha_((14, 3), (6, 3), (6, 21), (18, 21), (18, 7), (14, 3))
        linha_((14, 3), (14, 7), (18, 7))
        linha_((9, 12), (15, 12))
        linha_((9, 16), (15, 16))
    elif nome in ("marcar", "desmarcar"):
        caminho.addRoundedRect(QRectF(4, 4, 16, 16), 3, 3)
        if nome == "marcar":
            linha_((8, 12), (11, 15), (16, 9))
    elif nome == "ajuda":  # círculo com um ponto de interrogação
        caminho.addEllipse(QPointF(12, 12), 9, 9)
        caminho.moveTo(9.3, 9.6)
        caminho.cubicTo(9.3, 6.2, 14.7, 6.2, 14.7, 9.6)
        caminho.cubicTo(14.7, 11.8, 12, 11.8, 12, 14.2)
        caminho.addEllipse(QPointF(12, 17.3), 0.4, 0.4)
    elif nome == "intervalo":  # colchete abraçando várias linhas
        linha_((8, 4), (4.5, 4), (4.5, 20), (8, 20))
        for y in (8, 12, 16):
            linha_((10, y), (19.5, y))
    p.drawPath(caminho)
    p.end()
    imagem.setDevicePixelRatio(escala)
    return imagem


def com_icone(botao, nome, depois_do_texto=False):
    """Põe um ícone no botão, na cor do tema (e cinza quando o botão está desativado)."""
    botao.setProperty("icone", nome)
    if depois_do_texto:  # ex.: "Avançar →"
        botao.setLayoutDirection(Qt.RightToLeft)
    pintar_icones(botao)
    return botao


def pintar_icones(raiz):
    """Redesenha os ícones dos botões de raiz (e dos botões dentro dela) nas cores do tema atual."""
    tema = TEMAS.get(QApplication.instance().property("tema"), TEMAS["claro"])
    botoes = [raiz] if isinstance(raiz, QAbstractButton) else []
    for b in botoes + raiz.findChildren(QAbstractButton):
        nome = b.property("icone")
        if not nome:
            continue
        ic = QIcon()
        ic.addPixmap(_desenho(nome, tema["contorno"], 20), QIcon.Normal)
        ic.addPixmap(_desenho(nome, tema["inativo_texto"], 20), QIcon.Disabled)
        b.setIcon(ic)
        b.setIconSize(QSize(20, 20))


def linha(*widgets, esticar=True):
    """Coloca widgets lado a lado."""
    caixa = QHBoxLayout()
    for w in widgets:
        caixa.addWidget(w)
    if esticar:
        caixa.addStretch()
    return caixa
