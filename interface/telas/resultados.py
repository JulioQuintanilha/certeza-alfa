"""Etapa final — Resultados: frases simples, gráfico QUPC e tabelas.

O botão "Baixar resultados" fica no topo da janela, ao lado de "Minhas análises" (como o menu
Arquivo do Google Docs), e abre um menu logo abaixo dele.
"""

import io
from pathlib import Path

from PySide6.QtCore import QPoint, Qt, QTimer
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (QApplication, QFileDialog, QFrame, QHBoxLayout, QLabel, QMenu, QMessageBox, QScrollArea,
                               QTabWidget, QVBoxLayout, QWidget)

from nucleo import analise as A
from nucleo.configuracao import salvar_configuracao
from nucleo.grafico import salvar_imagem
from nucleo.relatorio import salvar_excel

from ..ajuda import AJUDA
from ..componentes import BotaoAjuda, CaixaAvisos, Tabela, formatar, rotulo
from ..janela import Tela

# aba do núcleo → título da aba na tela
ABAS = [
    (A.ABA_RESULTADO, "Por grupo"),
    (A.ABA_FATORES, "Por fator"),
    (A.ABA_ITENS, "Por pergunta"),
    (A.ABA_ALFA, "Alfa por fator"),
    (A.ABA_ALFA_ITENS, "Alfa por pergunta"),
    (A.ABA_PROPOSICOES, "Proposições"),
]

# Colunas mostradas de início em cada tabela; as demais aparecem em "Mostrar todas as colunas".
_PERGUNTA = ["Grupo", "Fator", "Coluna", "Proposição"]
ESSENCIAIS = {
    A.ABA_RESULTADO: ["Grupo", "Respondentes", "Fatores", "Rede", "G1 (certeza)", "G2 (contradição)",
                      "G1n", "G2n", "Aderência", "Qualidade dos dados"],
    A.ABA_FATORES: ["Grupo", "Fator", "Letra na rede", "Proposições", "G1 (certeza)", "G2 (contradição)",
                    "G1n", "G2n", "GCf", "Interpretação G1n"],
    A.ABA_ITENS: _PERGUNTA + ["DT", "D", "I", "C", "CT", "QT", "Mediana", "GCp", "Interpretação GCp"],
    A.ABA_ALFA: ["Grupo", "Fator", "n (completos)", "Itens", "α de Cronbach", "IC95% inf", "IC95% sup",
                 "Interpretação", "Avisos"],
    A.ABA_ALFA_ITENS: _PERGUNTA + ["Correlação item-total corrigida", "α se item excluído", "Sinal"],
    A.ABA_PROPOSICOES: _PERGUNTA + ["GCp", "Correlação item-total corrigida", "α do fator",
                                    "Excluir aumenta α?", "Leitura"],
}


class TelaResultados(Tela):
    titulo = "Resultados"
    nome_curto = "Resultados"

    def __init__(self, estado):
        super().__init__(estado)
        self.conteudo = None
        self.menu = QMenu(self)
        for texto, acao in [("Relatório em Excel (todas as tabelas)", self.escolher_excel),
                            ("Gráfico como imagem (.png)", self.escolher_imagem),
                            ("Configuração, para repetir a análise com outra planilha",
                             self.escolher_configuracao)]:
            self.menu.addAction(texto, acao)

    def ao_entrar(self, voltando=False):
        if self.conteudo:
            self.corpo.removeWidget(self.conteudo)
            self.conteudo.deleteLater()
        self.conteudo = QWidget()
        layout = QVBoxLayout(self.conteudo)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(14)
        r = self.estado.resultado
        layout.addWidget(rotulo("A análise já está guardada em <b>Minhas análises</b>. Para usar os "
                                "resultados fora do programa, clique em <b>Baixar resultados</b>, no alto da tela.",
                                "explicacao"))

        # Tudo em abas que ocupam a altura da janela: só o conteúdo da aba rola (sem rolagem dupla).
        # A 1ª aba é o resumo: o mais importante primeiro.
        abas = QTabWidget()
        abas.setMinimumHeight(420)
        abas.currentChanged.connect(lambda _: QTimer.singleShot(0, lambda: self._foco_apos_aba(abas)))
        abas.addTab(self._resumo(r), "Resumo")
        abas.addTab(self._imagem_grafico(r), "Gráfico QUPC")
        for chave, titulo in ABAS:
            abas.addTab(Tabela(r.tabelas[chave], essenciais=ESSENCIAIS[chave]), titulo)
        layout.addWidget(abas, 1)
        self.corpo.addWidget(self.conteudo, 1)

    def _foco_apos_aba(self, abas):
        """Ao trocar de aba, o Qt passa o foco para o 1º item da aba nova (a caixa "Mostrar todas
        as colunas"), que ficava contornada sem ninguém ter usado o teclado. Quem navega pelas abas
        com o teclado continua na barra de abas; só nesse outro caso o foco volta para a janela."""
        foco = QApplication.focusWidget()
        if foco is not None and abas.isAncestorOf(foco) and foco is not abas.tabBar():
            self.janela.centralWidget().setFocus()

    @staticmethod
    def _resumo(r):
        pagina = QWidget()
        caixa = QVBoxLayout(pagina)
        caixa.setSpacing(14)
        for g in r.resultados_grupos:
            caixa.addWidget(_cartao_grupo(g))
        avisos = CaixaAvisos()
        avisos.mostrar(r.avisos, "Pontos de atenção")
        caixa.addWidget(avisos)
        caixa.addStretch()
        rolagem = QScrollArea()
        rolagem.setWidget(pagina)
        rolagem.setWidgetResizable(True)
        rolagem.setFrameShape(QFrame.NoFrame)
        return rolagem

    # --- Baixar resultados ---------------------------------------------------------------------

    def abrir_menu(self, botao):
        """Abre o menu logo abaixo do botão, alinhado pela direita (como um menu suspenso)."""
        canto = botao.mapToGlobal(botao.rect().bottomRight())
        self.menu.popup(canto - QPoint(self.menu.sizeHint().width(), -4))

    def _destino(self, titulo, sufixo, extensao, filtro):
        sugestao = self.estado.caminho.with_name(f"{self.estado.caminho.stem} - {sufixo}{extensao}")
        caminho, _ = QFileDialog.getSaveFileName(self, titulo, str(sugestao), filtro)
        if not caminho:
            return None
        caminho = Path(caminho)
        return caminho if caminho.suffix.lower() == extensao else caminho.with_name(caminho.name + extensao)

    def _pronto(self, caminho):
        QMessageBox.information(self, "Arquivo salvo", f"Pronto! O arquivo foi salvo em:\n{caminho}")

    def escolher_excel(self):
        caminho = self._destino("Salvar relatório", "relatório", ".xlsx", "Planilha do Excel (*.xlsx)")
        if caminho:
            self.salvar_excel(caminho)

    def salvar_excel(self, caminho):
        salvar_excel(caminho, self.estado.resultado.tabelas)
        self._pronto(caminho)

    def escolher_imagem(self):
        caminho = self._destino("Salvar gráfico", "gráfico QUPC", ".png", "Imagem PNG (*.png)")
        if caminho:
            self.salvar_imagem(caminho)

    def salvar_imagem(self, caminho):
        salvar_imagem(self.estado.figura, caminho)
        self._pronto(caminho)

    def escolher_configuracao(self):
        caminho = self._destino("Salvar configuração", "configuração", ".json",
                                "Configuração do Certeza & Alfa (*.json)")
        if caminho:
            self.salvar_configuracao(caminho)

    def salvar_configuracao(self, caminho):
        salvar_configuracao(self.estado.config, self.estado.df, caminho)
        self._pronto(caminho)

    def _imagem_grafico(self, r):
        """O gráfico como imagem pronta, de tamanho fixo.

        Não usa o componente interativo do matplotlib para o Qt: no Windows com escala de tela,
        ele entrava num ciclo de redimensionamento que derrubava o programa.
        """
        escala = self.devicePixelRatioF()  # imagem nítida em telas com escala de 125%, 150%...
        dados = io.BytesIO()
        self.estado.figura.savefig(dados, format="png", dpi=100 * escala)
        imagem = QPixmap()
        imagem.loadFromData(dados.getvalue())
        imagem.setDevicePixelRatio(escala)
        rotulo_img = QLabel()
        rotulo_img.setPixmap(imagem)
        rotulo_img.setAlignment(Qt.AlignCenter)
        rotulo_img.setAccessibleName("Gráfico QUPC")  # texto alternativo para leitor de tela
        rotulo_img.setAccessibleDescription(" ".join(
            f"{g['Grupo']}: grau de certeza G1 {formatar(g['G1 (certeza)'], 3)}, grau de contradição "
            f"G2 {formatar(g['G2 (contradição)'], 3)}." for g in r.resultados_grupos))
        rolagem = QScrollArea()
        rolagem.setWidget(rotulo_img)
        rolagem.setWidgetResizable(True)
        return rolagem


def _cartao_grupo(g):
    cartao = QFrame()
    cartao.setObjectName("cartao")
    caixa = QVBoxLayout(cartao)
    caixa.addWidget(rotulo(f"<b>{g['Grupo']}</b> — {g['Respondentes']} respostas", "explicacao"))
    caixa.addWidget(rotulo(g["Frase simples (concordância)"], "frase"))
    if g["Frase simples (qualidade dos dados)"]:
        caixa.addWidget(rotulo(g["Frase simples (qualidade dos dados)"]))
    numeros = QHBoxLayout()
    for chave, nome in [("G1n", "Grau de certeza (G1n)"), ("G2n", "Grau de contradição (G2n)")]:
        numeros.addWidget(rotulo(f"{nome}: <b>{formatar(g[chave])}</b>", quebra=False))
        numeros.addWidget(BotaoAjuda(nome, AJUDA[chave]))
        numeros.addSpacing(24)
    numeros.addStretch()
    caixa.addLayout(numeros)
    return cartao
