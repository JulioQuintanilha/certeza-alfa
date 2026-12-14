"""Tela inicial — "Minhas análises": a biblioteca de análises salvas.

Inspirada em listas de projetos como a do brModelo: "Nova análise" e "Importar análise" no
topo; cada linha mostra, ao passar o mouse (ou quando está selecionada), os ícones Renomear,
Duplicar, Baixar e Apagar, e cada um pede confirmação. Clique duplo (ou Enter) abre a análise.
Atalhos como no Windows: F2 renomeia, Delete apaga; o botão direito abre o mesmo menu.
"""

from datetime import datetime
from pathlib import Path

from PySide6.QtCore import QEvent, QFile, QObject, QSize, QUrl, Qt
from PySide6.QtGui import QColor, QDesktopServices
from PySide6.QtWidgets import (QAbstractItemView, QFileDialog, QHBoxLayout, QHeaderView, QMenu,
                               QMessageBox, QPushButton, QStyle, QStyledItemDelegate,
                               QStyleOptionViewItem, QTableWidget, QTableWidgetItem, QToolButton,
                               QWidget)

from nucleo import NOME_PROGRAMA, biblioteca

from .. import componentes
from ..componentes import com_icone, icone, rotulo
from ..estilo import TEMAS
from ..janela import Tela

# (ícone, dica, método) das ações de cada linha, na ordem em que aparecem
ACOES = [("renomear", "Renomear", "renomear"), ("duplicar", "Duplicar (fazer uma cópia)", "duplicar"),
         ("baixar", "Baixar a análise num arquivo", "baixar"), ("apagar", "Apagar", "apagar")]
COLUNA_ACOES = 4


def _data(iso):
    try:
        return datetime.fromisoformat(iso).strftime("%d/%m/%Y %H:%M")
    except ValueError:
        return ""


class _RealceDaLinha(QStyledItemDelegate):
    """Pinta a linha inteira sob o mouse (a folha de estilo do Qt só realçaria a célula) e não
    desenha o quadradinho de foco em volta da célula clicada (a linha selecionada já mostra onde
    se está, e o quadradinho fazia a célula parecer um campo editável)."""

    def __init__(self, tela):
        super().__init__(tela)
        self.tela = tela

    def paint(self, pintor, opcao, indice):
        t = self.tela
        if indice.row() == t.linha_sob_mouse and indice.row() != t.tabela.currentRow():
            pintor.fillRect(opcao.rect, QColor(TEMAS[t.janela.tema]["base_alt"]))
        opcao = QStyleOptionViewItem(opcao)
        opcao.state &= ~QStyle.StateFlag.State_HasFocus
        super().paint(pintor, opcao, indice)


class _Atalhos(QObject):
    """Mostra os ícones da linha sob o mouse e trata Enter, F2 e Delete na lista."""

    def __init__(self, tela):
        super().__init__(tela)
        self.tela = tela

    def eventFilter(self, obj, evento):
        t = self.tela
        if evento.type() == QEvent.MouseMove:
            t.linha_sob_mouse = t.tabela.rowAt(evento.position().toPoint().y())
            t.mostrar_acoes()
        elif evento.type() == QEvent.Leave:
            t.linha_sob_mouse = -1
            t.mostrar_acoes()
        elif evento.type() == QEvent.KeyPress and obj is t.tabela:
            tecla = {Qt.Key_Return: t.abrir, Qt.Key_Enter: t.abrir, Qt.Key_F2: t.renomear,
                     Qt.Key_Delete: t.apagar}.get(evento.key())
            if tecla:
                tecla()
                return True
        return False


class TelaInicio(Tela):
    titulo = "Minhas análises"

    def __init__(self, estado):
        super().__init__(estado)
        self.analises = []
        self.linha_sob_mouse = -1

        # Topo: onde ficam as análises + Importar / Nova análise (como no brModelo)
        self.lbl_pasta = rotulo("", "explicacao")
        btn_importar = com_icone(QPushButton("Importar análise"), "importar")
        btn_importar.setToolTip(f"Traz para cá uma análise baixada por este programa ({biblioteca.EXTENSAO}).")
        btn_importar.clicked.connect(self.escolher_importar)
        btn_nova = com_icone(QPushButton("Nova análise"), "nova")
        btn_nova.setObjectName("destaque")
        btn_nova.setProperty("cta", True)
        btn_nova.clicked.connect(lambda: self.janela.nova_analise())
        self.btn_tema = QToolButton()  # só o ícone: lua no tema claro, sol no escuro
        self.btn_tema.setObjectName("tema")
        self.btn_tema.setIconSize(QSize(22, 22))
        self.btn_tema.setCursor(Qt.PointingHandCursor)
        self.btn_tema.clicked.connect(lambda: self.janela.trocar_tema())
        topo = QHBoxLayout()
        topo.addWidget(self.lbl_pasta, 1)
        topo.addWidget(self.btn_tema)
        topo.addWidget(btn_importar)
        topo.addWidget(btn_nova)
        self.corpo.addLayout(topo)

        self.lbl_vazio = rotulo("Você ainda não tem análises. Clique em <b>Nova análise</b> para começar, "
                                "ou em <b>Importar análise</b> para abrir uma que alguém enviou.", "frase")
        self.corpo.addWidget(self.lbl_vazio, 1, Qt.AlignTop)

        self.tabela = QTableWidget(0, 5)
        self.tabela.setObjectName("biblioteca")
        self.tabela.setHorizontalHeaderLabels(["Análise", "Planilha de origem", "Criada", "Última alteração", ""])
        cab = self.tabela.horizontalHeader()
        cab.setDefaultAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        cab.setSectionResizeMode(QHeaderView.ResizeToContents)
        cab.setSectionResizeMode(0, QHeaderView.Stretch)
        cab.setSectionResizeMode(1, QHeaderView.Stretch)
        cab.setHighlightSections(False)
        self.tabela.verticalHeader().hide()
        self.tabela.verticalHeader().setDefaultSectionSize(52)
        self.tabela.setShowGrid(False)
        self.tabela.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.tabela.setSelectionMode(QAbstractItemView.SingleSelection)
        self.tabela.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.tabela.setMouseTracking(True)
        self.tabela.setItemDelegate(_RealceDaLinha(self))
        self.tabela.setContextMenuPolicy(Qt.CustomContextMenu)
        self.tabela.customContextMenuRequested.connect(self._menu_da_linha)
        self.tabela.cellDoubleClicked.connect(lambda *_: self.abrir())
        self.tabela.itemSelectionChanged.connect(self.mostrar_acoes)
        atalhos = _Atalhos(self)
        self.tabela.viewport().installEventFilter(atalhos)
        self.tabela.installEventFilter(atalhos)
        self.corpo.addWidget(self.tabela, 1)

        dica = rotulo("Clique duas vezes numa análise para abri-la. Passe o mouse sobre ela para "
                      "renomear, duplicar, baixar ou apagar.", "legenda")
        btn_pasta = com_icone(QPushButton("Abrir a pasta das análises"), "pasta")
        btn_pasta.clicked.connect(self.abrir_pasta)
        # "Como usar" fica só aqui, na tela inicial, ao lado de "Abrir a pasta das análises"
        self.btn_como_usar = com_icone(QPushButton("Como usar"), "ajuda")
        self.btn_como_usar.setToolTip("Manual do programa, que também pode ser salvo em PDF.")
        self.btn_como_usar.clicked.connect(lambda: self.janela.como_usar())
        rodape = QHBoxLayout()
        rodape.addWidget(dica, 1)
        rodape.addWidget(self.btn_como_usar)
        rodape.addWidget(btn_pasta)
        self.corpo.addLayout(rodape)

    # --- lista ---------------------------------------------------------------------------------

    def ao_entrar(self, voltando=False):
        self._recarregar(selecionar=None)  # chegando de outra tela: a análise mais recente fica selecionada

    def redesenhar(self):
        """Refaz a lista mantendo a seleção (ex.: ao trocar o tema, para recolorir os ícones)."""
        atual = self._selecionada()
        self._recarregar(selecionar=atual.pasta if atual else None)

    def _recarregar(self, selecionar):
        """Relê a lista. selecionar = pasta da análise a deixar selecionada (None = a 1ª da lista)."""
        tema = self.janela.tema if self.janela else "claro"
        proximo = "escuro" if tema == "claro" else "claro"
        self.btn_tema.setIcon(icone("lua" if tema == "claro" else "sol", TEMAS[tema]["contorno"], 22))
        self.btn_tema.setToolTip(f"Mudar para o tema {proximo}")
        self.btn_tema.setAccessibleName(f"Mudar para o tema {proximo}")
        raiz = self.estado.raiz
        self.lbl_pasta.setText(f"Suas análises ficam guardadas neste computador, na pasta <b>{raiz}</b>.")
        self.analises = biblioteca.listar(raiz)
        cor = TEMAS[self.janela.tema if self.janela else "claro"]["texto_2"]
        self.tabela.setRowCount(len(self.analises))
        for r, a in enumerate(self.analises):
            for c, texto in enumerate([a.nome, Path(a.arquivo_original).name, _data(a.criada),
                                       _data(a.alterada)]):
                self.tabela.setItem(r, c, QTableWidgetItem(texto))
            self.tabela.setCellWidget(r, COLUNA_ACOES, self._acoes(a, cor))
        if self.analises:
            pastas = [a.pasta for a in self.analises]
            self.tabela.selectRow(pastas.index(selecionar) if selecionar in pastas else 0)
        tem = bool(self.analises)
        self.tabela.setVisible(tem)
        self.lbl_vazio.setVisible(not tem)
        self.mostrar_acoes()

    def _acoes(self, analise, cor):
        caixa = QWidget()
        botoes = QHBoxLayout(caixa)
        botoes.setContentsMargins(4, 0, 8, 0)
        botoes.setSpacing(2)
        for nome, dica, metodo in ACOES:
            b = QToolButton()
            b.setObjectName("acao")
            b.setIconSize(QSize(20, 20))
            b.setIcon(icone(nome, cor))
            b.setToolTip(dica)
            b.setAccessibleName(f"{dica.split(' (')[0]}: {analise.nome}")
            b.setCursor(Qt.PointingHandCursor)
            politica = b.sizePolicy()
            politica.setRetainSizeWhenHidden(True)  # escondido sem mudar a largura da coluna
            b.setSizePolicy(politica)
            b.clicked.connect(lambda _=False, a=analise, m=metodo: getattr(self, m)(a))
            botoes.addWidget(b)
        return caixa

    def mostrar_acoes(self):
        """Ícones visíveis só na linha sob o mouse e na selecionada (lista limpa, como no brModelo).

        A linha sob o mouse fica realçada inteira (o Qt realçaria só a célula do cursor).
        """
        atual = self.tabela.currentRow()
        realce = TEMAS[self.janela.tema if self.janela else "claro"]["base_alt"]
        self.tabela.viewport().update()  # redesenha o realce da linha (feito por _RealceDaLinha)
        for r in range(self.tabela.rowCount()):
            sob_mouse = r == self.linha_sob_mouse and r != atual
            caixa = self.tabela.cellWidget(r, COLUNA_ACOES)
            if caixa:
                caixa.setStyleSheet(f"background: {realce};" if sob_mouse else "")
                for b in caixa.findChildren(QToolButton):
                    b.setVisible(r in (atual, self.linha_sob_mouse))

    def _selecionada(self):
        r = self.tabela.currentRow()
        return self.analises[r] if 0 <= r < len(self.analises) else None

    def _menu_da_linha(self, posicao):
        r = self.tabela.rowAt(posicao.y())
        if r < 0:
            return
        self.tabela.selectRow(r)
        a = self.analises[r]
        menu = QMenu(self)
        menu.addAction("Abrir", lambda: self.abrir(a))
        menu.addSeparator()
        for nome, dica, metodo in ACOES:
            menu.addAction(icone(nome, TEMAS[self.janela.tema]["texto_2"]), dica,
                           lambda m=metodo: getattr(self, m)(a))
        menu.popup(self.tabela.viewport().mapToGlobal(posicao))

    # --- ações ---------------------------------------------------------------------------------

    def abrir(self, analise=None):
        a = analise or self._selecionada()
        if a:
            self.janela.abrir_analise(a)

    def renomear(self, analise=None):
        a = analise or self._selecionada()
        if not a:
            return
        nome = componentes.pedir_texto(self, "Renomear análise", "Novo nome:", a.nome, "Renomear")
        if nome is not None and nome != a.nome:
            biblioteca.renomear(a, nome)
            self._recarregar(selecionar=a.pasta)

    def duplicar(self, analise=None):
        a = analise or self._selecionada()
        if not a:
            return
        nome = componentes.pedir_texto(self, "Duplicar análise", "Nome da cópia:",
                                       biblioteca.nome_da_copia(a), "Duplicar")
        if nome is not None:
            copia = biblioteca.duplicar(a, nome)
            self._recarregar(selecionar=copia.pasta)

    def baixar(self, analise=None):
        a = analise or self._selecionada()
        if not a:
            return
        if not componentes.confirmar(
                self, "Baixar análise",
                f"A análise \"{a.nome}\" será salva num único arquivo {biblioteca.EXTENSAO}, que pode ser "
                "aberto em outro computador pelo botão Importar análise.\n\nAtenção: o arquivo leva a "
                "planilha com as respostas dos participantes. Envie só para quem pode ver esses dados.",
                "Baixar"):
            return
        sugestao = Path.home() / f"{a.nome}{biblioteca.EXTENSAO}"
        caminho, _ = QFileDialog.getSaveFileName(self, "Baixar análise", str(sugestao),
                                                 f"Análise do {NOME_PROGRAMA} (*{biblioteca.EXTENSAO})")
        if not caminho:
            return
        caminho = Path(caminho)
        if caminho.suffix.lower() != biblioteca.EXTENSAO:
            caminho = caminho.with_name(caminho.name + biblioteca.EXTENSAO)
        biblioteca.exportar(a, caminho)
        QMessageBox.information(self, "Análise baixada", f"Pronto! A análise foi salva em:\n{caminho}")

    def apagar(self, analise=None):
        a = analise or self._selecionada()
        if not a:
            return
        if not componentes.confirmar(
                self, "Apagar análise",
                f"Mandar a análise \"{a.nome}\" para a Lixeira? Se mudar de ideia, dá para recuperá-la de "
                "lá. A planilha original e os relatórios que você salvou em outras pastas não são afetados.",
                "Apagar"):
            return
        biblioteca.conferir_pasta(a)
        if not QFile.moveToTrash(str(a.pasta)):
            if not componentes.confirmar(self, "Apagar análise", "Não foi possível mandar para a Lixeira. "
                                         "Apagar a análise de vez? Isso não pode ser desfeito.", "Apagar de vez"):
                return
            biblioteca.apagar(a)
        self._recarregar(selecionar=None)

    def escolher_importar(self):
        caminho, _ = QFileDialog.getOpenFileName(self, "Importar análise", str(Path.home()),
                                                 f"Análise do {NOME_PROGRAMA} (*{biblioteca.EXTENSAO})")
        if caminho:
            self.importar(caminho)

    def importar(self, caminho):
        a = biblioteca.importar(self.estado.raiz, caminho)
        self._recarregar(selecionar=a.pasta)
        QMessageBox.information(self, "Análise importada", f"A análise \"{a.nome}\" foi importada. "
                                "Clique duas vezes nela para abrir.")

    def abrir_pasta(self):
        self.estado.raiz.mkdir(parents=True, exist_ok=True)
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.estado.raiz)))
