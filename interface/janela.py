"""Janela principal: tela "Minhas análises" e assistente com uma tela por etapa.

Os botões Voltar/Avançar ficam sempre visíveis nas etapas. No topo ficam as etapas (as já feitas
são clicáveis), o botão "Minhas análises", que volta à lista a qualquer momento, e a troca de
tema. A análise é salva sozinha a cada Avançar e ao fechar o programa.
"""

from pathlib import Path

from PySide6.QtCore import QPoint, QStandardPaths, Qt, QTimer
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import (QAbstractButton, QApplication, QFrame, QHBoxLayout, QLabel, QMainWindow,
                               QProgressDialog, QPushButton, QScrollArea, QStackedWidget, QVBoxLayout,
                               QWidget)

import pandas as pd

from nucleo import NOME_PROGRAMA, biblioteca
from nucleo.analise import executar, subconjunto
from nucleo.configuracao import Configuracao
from nucleo.erros import ErroUsuario
from nucleo.grafico import criar_qupc
from nucleo.leitura import abrir_planilha, analisar_planilha, converter_coluna

from .componentes import com_icone, pintar_icones, rotulo
from .erros import avisar
from .estilo import aplicar_tema, configuracoes, marcar_cta, repolir, tema_inicial


def pasta_de_trabalho_padrao():
    """Documentos\\Certeza & Alfa (segue a pasta Documentos do Windows, mesmo no OneDrive)."""
    documentos = QStandardPaths.writableLocation(QStandardPaths.DocumentsLocation) or str(Path.home())
    return Path(documentos) / NOME_PROGRAMA


class Estado:
    """Tudo o que as telas compartilham: análise aberta, planilha, configuração e resultados."""

    def __init__(self, raiz):
        self.raiz = Path(raiz)   # pasta de trabalho com as análises salvas
        self.limpar()

    def limpar(self):
        self.analise = None      # nucleo.biblioteca.Analise aberta
        self.caminho = None      # arquivo da planilha
        self.df = None           # planilha como foi lida
        self.info = None         # perguntas encontradas (nucleo.leitura.InfoPlanilha)
        self.respostas = None    # respostas já convertidas para 1..5, uma coluna por pergunta
        self.config = Configuracao()
        self.resultado = None    # nucleo.analise.ResultadoAnalise
        self.figura = None       # gráfico QUPC

    def _preparar(self, df, caminho):
        info = analisar_planilha(df)
        self.caminho, self.df, self.info = Path(caminho), df, info
        self.respostas = pd.DataFrame({p.indice: converter_coluna(df.iloc[:, p.indice]).valores
                                       for p in info.perguntas})
        self.config, self.resultado, self.figura = Configuracao(), None, None

    def carregar_planilha(self, caminho):
        """Abre uma planilha nova: cria a análise na biblioteca ou troca a planilha da atual."""
        df = abrir_planilha(caminho)
        self._preparar(df, caminho)  # só grava na biblioteca se a planilha for válida
        if self.analise is None:
            self.analise = biblioteca.criar(self.raiz, caminho)
        else:
            biblioteca.trocar_planilha(self.analise, caminho)

    def carregar_analise(self, analise):
        """Reabre uma análise salva. Devolve os avisos de ajuste da configuração."""
        df, config, avisos = biblioteca.abrir(analise)
        self.limpar()
        self._preparar(df, analise.arquivo_original)  # para sugerir salvar ao lado da original
        self.analise = analise
        if config is not None:
            self.config = config
        return avisos

    def configuracao_completa(self):
        return bool(self.config.grupos) and all(g.fatores and all(f.colunas for f in g.fatores)
                                                for g in self.config.grupos)

    def calcular(self):
        QApplication.setOverrideCursor(Qt.WaitCursor)
        try:
            self.resultado = executar(self.df, self.config)
            self.figura = criar_qupc(self.resultado.resultados_grupos, self.resultado.fatores)
        finally:
            QApplication.restoreOverrideCursor()

    def salvar(self):
        if self.analise is not None and self.df is not None:
            biblioteca.salvar(self.analise, self.config, self.df)

    def perguntas_do_grupo(self, grupo):
        """Perguntas que tiveram ao menos uma resposta das pessoas deste grupo."""
        linhas = subconjunto(self.df, self.config, grupo).index
        return [p for p in self.info.perguntas if self.respostas.loc[linhas, p.indice].notna().any()]

    def rotulo_pergunta(self, indice):
        return next(p.rotulo for p in self.info.perguntas if p.indice == indice)


class Tela(QWidget):
    """Base das telas. Cada tela diz seu título e decide se pode avançar."""

    titulo = ""
    nome_curto = ""  # nome da etapa no indicador do topo
    texto_avancar = "Avançar"

    def __init__(self, estado):
        super().__init__()
        self.estado = estado
        self.janela = None  # preenchido pela Janela
        self.corpo = QVBoxLayout(self)
        self.corpo.setSpacing(14)

    def titulo_atual(self):
        return self.titulo

    def ao_entrar(self, voltando=False):
        """Chamado sempre que a tela aparece; atualiza o conteúdo a partir do estado.

        voltando=True quando o usuário chegou pelo botão Voltar.
        """

    def avancar(self):
        """True = ir para a próxima tela. Pode lançar ErroUsuario com o que falta fazer."""
        return True

    def voltar(self):
        """True = ir para a tela anterior (False = a tela tratou o Voltar internamente)."""
        return True

    def pronta(self):
        """True quando Avançar é a próxima ação esperada (o botão fica azul)."""
        return True


class Janela(QMainWindow):

    def __init__(self, raiz=None, ajustes=None):
        super().__init__()
        from .telas import TELAS, TelaInicio, TelaResultados  # aqui para evitar importação circular

        self.setWindowTitle(NOME_PROGRAMA)
        self.estado = Estado(raiz or pasta_de_trabalho_padrao())
        self.telas = [cls(self.estado) for cls in [TelaInicio] + TELAS]  # 0 = Minhas análises
        self.btn_tema = self.telas[0].btn_tema  # sol/lua, só em "Minhas análises"
        self.n_etapas = len(TELAS)
        self.i_grupos = 2
        self.i_resultados = [type(t) for t in self.telas].index(TelaResultados)

        # Tema: o escolhido antes, ou o do Windows na primeira vez
        self.ajustes = ajustes or configuracoes()
        self.tema = tema_inicial(self.ajustes)
        aplicar_tema(QApplication.instance(), self.tema)

        # Indicador de etapas: a atual em negrito; as anteriores são clicáveis
        self.etapas = QWidget()
        linha_etapas = QHBoxLayout(self.etapas)
        linha_etapas.setContentsMargins(0, 0, 0, 0)
        linha_etapas.setSpacing(0)
        self.btn_etapas = []
        for k, tela in enumerate(self.telas[1:], start=1):
            if k > 1:
                seta = QLabel("›")
                seta.setObjectName("legenda")
                linha_etapas.addWidget(seta)
            b = QPushButton(f"{k}. {tela.nome_curto}")
            b.setObjectName("passo")
            b.setCursor(Qt.PointingHandCursor)
            b.clicked.connect(lambda _=False, k=k: self._ir_etapa(k))
            linha_etapas.addWidget(b)
            self.btn_etapas.append(b)
        linha_etapas.addStretch()
        self.lbl_titulo = rotulo("", "titulo")
        self.btn_inicio = com_icone(QPushButton("Minhas análises"), "casa")
        self.btn_inicio.setToolTip("Volta para a lista de análises. Esta análise fica salva.")
        self.btn_inicio.clicked.connect(self.ir_inicio)
        self.btn_baixar = com_icone(QPushButton("Baixar resultados"), "baixar")  # só aparece na tela de resultados
        self.btn_baixar.setObjectName("destaque")
        self.btn_baixar.setProperty("cta", True)
        self.btn_baixar.clicked.connect(lambda: self.tela.abrir_menu(self.btn_baixar))
        self.pilha = QStackedWidget()
        for tela in self.telas:
            tela.janela = self
            rolagem = QScrollArea()
            rolagem.setWidgetResizable(True)
            rolagem.setFrameShape(QFrame.NoFrame)
            rolagem.setFocusPolicy(Qt.NoFocus)  # sem parada inútil no Tab
            rolagem.setWidget(tela)
            self.pilha.addWidget(rolagem)

        self.btn_voltar = com_icone(QPushButton("Voltar"), "voltar")
        self.btn_voltar.setObjectName("voltar")
        self.btn_avancar = com_icone(QPushButton(), "avancar", depois_do_texto=True)
        self.btn_avancar.setObjectName("avancar")
        self.btn_voltar.clicked.connect(self._voltar)
        self.btn_avancar.clicked.connect(self._avancar)
        self.rodape = QFrame()
        self.rodape.setObjectName("rodape")
        botoes = QHBoxLayout(self.rodape)
        botoes.addWidget(self.btn_voltar)
        botoes.addStretch()
        botoes.addWidget(self.btn_avancar)

        topo = QHBoxLayout()
        titulos = QVBoxLayout()
        titulos.addWidget(self.etapas)
        titulos.addWidget(self.lbl_titulo)
        topo.addLayout(titulos, 1)
        topo.addWidget(self.btn_baixar, alignment=Qt.AlignTop)
        topo.addWidget(self.btn_inicio, alignment=Qt.AlignTop)

        central = QWidget()
        layout = QVBoxLayout(central)
        layout.setContentsMargins(28, 18, 28, 14)
        layout.addLayout(topo)
        layout.addWidget(self.pilha, 1)
        layout.addWidget(self.rodape)
        self.setCentralWidget(central)

        tela = QGuiApplication.primaryScreen().availableGeometry()
        self.resize(min(1280, tela.width()), min(860, tela.height()))
        self._ir(0)

    @property
    def tela(self):
        return self.telas[self.pilha.currentIndex()]

    def _ir(self, i, voltando=False):
        self.pilha.setCurrentIndex(i)
        self.tela.ao_entrar(voltando=voltando)
        self.atualizar()
        # Tela nova começa sem botão contornado (como uma página nova): o 1º Tab vai ao topo
        self.centralWidget().setFocus(Qt.OtherFocusReason)

    def como_usar(self):
        from .manual import DialogoComoUsar  # só carrega o manual quando alguém pede
        DialogoComoUsar(self).exec()

    def atualizar(self):
        i = self.pilha.currentIndex()
        nas_etapas = i > 0
        for w in (self.etapas, self.rodape, self.btn_inicio):
            w.setVisible(nas_etapas)
        for k, b in enumerate(self.btn_etapas, start=1):
            b.setEnabled(k < i)
            b.setProperty("atual", k == i)
            b.setAccessibleName(f"Etapa {k} de {self.n_etapas}: {self.telas[k].nome_curto}"
                                + (" (etapa atual)" if k == i else ""))
            repolir(b)
        self.lbl_titulo.setText(self.tela.titulo_atual())
        self.btn_avancar.setText(self.tela.texto_avancar)
        self.btn_avancar.setVisible(i < self.n_etapas)  # a última etapa não tem Avançar
        marcar_cta(self.btn_avancar, self.tela.pronta())
        self.btn_baixar.setVisible(i == self.i_resultados)
        QTimer.singleShot(0, self.ordenar_tab)  # depois que o Qt mostrar os elementos novos da tela

    def ordenar_tab(self):
        """Tab segue a ordem da tela: de cima para baixo, da esquerda para a direita.

        Os botões só recebem foco pelo Tab, não pelo clique do mouse: assim o contorno de foco
        aparece só para quem usa o teclado (como o :focus-visible dos navegadores).
        """
        for b in self.centralWidget().findChildren(QAbstractButton):
            b.setFocusPolicy(Qt.TabFocus)
        def posicao(w):
            p = w.mapTo(self, QPoint(0, 0))
            return (p.y() // 24, p.x())
        focaveis = sorted((w for w in self.centralWidget().findChildren(QWidget)
                           if w.isVisible() and w.isEnabled() and w.focusPolicy() & Qt.TabFocus
                           and w.window() is self),  # fora a lista aberta da caixa de seleção
                          key=posicao)
        for a, b in zip(focaveis, focaveis[1:]):
            QWidget.setTabOrder(a, b)

    def trocar_tema(self):
        self.tema = "escuro" if self.tema == "claro" else "claro"
        self.ajustes.setValue("tema", self.tema)
        aplicar_tema(QApplication.instance(), self.tema)
        pintar_icones(self)
        if self.pilha.currentIndex() == 0:
            self.tela.redesenhar()  # ícones da lista na cor do novo tema
        self.atualizar()

    # --- navegação -----------------------------------------------------------------------------

    def _salvar(self):
        try:
            self.estado.salvar()
        except ErroUsuario as e:
            avisar(str(e))

    def _avancar(self):
        try:
            if not self.tela.avancar():
                self.atualizar()
                return
        except ErroUsuario as e:
            avisar(str(e))
            return
        self._salvar()
        self._ir(self.pilha.currentIndex() + 1)

    def _voltar(self):
        if not self.tela.voltar():
            self.atualizar()
            return
        if self.pilha.currentIndex() == 1:
            self.ir_inicio()
        else:
            self._ir(self.pilha.currentIndex() - 1, voltando=True)

    def _ir_etapa(self, k):
        """Clique numa etapa já feita, no indicador do topo."""
        self._salvar()
        self._ir(k)

    def ir_inicio(self):
        self._salvar()
        self.estado.limpar()
        self._ir(0)

    def nova_analise(self):
        self.estado.limpar()
        self._ir(1)

    def abrir_analise(self, analise):
        """Reabre uma análise: vai direto aos resultados se ela já estava completa."""
        progresso = QProgressDialog("Abrindo a análise…", None, 0, 0, self)  # leva mais de 1 s
        progresso.setWindowTitle(NOME_PROGRAMA)
        progresso.setWindowModality(Qt.WindowModal)
        progresso.setMinimumDuration(0)
        progresso.show()
        QApplication.processEvents()
        try:
            avisos = self.estado.carregar_analise(analise)
            destino = self.i_grupos
            if self.estado.configuracao_completa():
                try:
                    self.estado.calcular()
                    destino = self.i_resultados
                except ErroUsuario as e:
                    avisos.append(str(e))
            self._ir(destino)
        finally:
            progresso.close()
        if avisos:
            avisar("\n".join(avisos))

    def closeEvent(self, evento):
        self._salvar()
        super().closeEvent(evento)
