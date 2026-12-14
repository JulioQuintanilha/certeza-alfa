"""Etapa 1 — Abrir a planilha de respostas (e, se quiser, uma configuração salva)."""

from pathlib import Path

import pandas as pd
from PySide6.QtWidgets import QFileDialog, QFrame, QMessageBox, QPushButton, QVBoxLayout

from nucleo.configuracao import abrir_configuracao, ajustar_a_planilha
from nucleo.erros import ErroUsuario
from nucleo.leitura import letra_coluna, rotulo_item

from ..componentes import CaixaAvisos, Tabela, com_icone, linha, rotulo
from ..estilo import marcar_cta
from ..janela import Tela


class TelaAbrir(Tela):
    titulo = "Abra a planilha de respostas"
    nome_curto = "Planilha"

    def __init__(self, estado):
        super().__init__(estado)
        self.corpo.addWidget(rotulo("Escolha o arquivo com as respostas do questionário (.xlsx ou .csv), "
                                    "por exemplo o que o Google Forms exporta.", "explicacao"))
        self.btn_abrir = com_icone(QPushButton("Abrir planilha"), "planilha")
        self.btn_abrir.setObjectName("principal")
        self.btn_abrir.clicked.connect(self.escolher_planilha)
        self.corpo.addLayout(linha(self.btn_abrir))

        self.cartao = QFrame()
        self.cartao.setObjectName("cartao")
        cartao = QVBoxLayout(self.cartao)
        self.lbl_resumo = rotulo("")
        self.lbl_conversao = rotulo("", "explicacao")
        cartao.addWidget(self.lbl_resumo)
        cartao.addWidget(self.lbl_conversao)
        self.btn_config = com_icone(QPushButton("Usar uma configuração salva (opcional)"), "arquivo")
        self.btn_config.clicked.connect(self.escolher_configuracao)
        cartao.addLayout(linha(self.btn_config))
        self.cartao.hide()
        self.corpo.addWidget(self.cartao)

        self.avisos = CaixaAvisos()
        self.corpo.addWidget(self.avisos)
        self.lbl_previa = rotulo("<b>Primeiras linhas da planilha</b>")
        self.lbl_previa.hide()
        self.corpo.addWidget(self.lbl_previa)
        self.previa = None
        self.corpo.addStretch()

    # --- ações ---------------------------------------------------------------------------------

    def escolher_planilha(self):
        caminho, _ = QFileDialog.getOpenFileName(self, "Abrir planilha", str(Path.home()),
                                                 "Planilhas (*.xlsx *.csv)")
        if caminho:
            self.carregar(caminho)

    def carregar(self, caminho):
        self.estado.carregar_planilha(caminho)  # já cria a análise em "Minhas análises"
        self._mostrar(self.estado.info.avisos)
        if self.janela:
            self.janela.atualizar()  # o Avançar passa a ser o botão azul

    def pronta(self):
        return self.estado.df is not None

    def _botao_abrir(self):
        """Antes de abrir: botão azul. Depois: vira secundário, e o azul passa para o Avançar."""
        aberta = self.pronta()
        self.btn_abrir.setText("Abrir outra planilha" if aberta else "Abrir planilha")
        marcar_cta(self.btn_abrir, not aberta)

    def ao_entrar(self, voltando=False):
        self._botao_abrir()
        if self.estado.df is None:  # análise nova: tela limpa
            self.cartao.hide()
            self.avisos.mostrar([])
            self.lbl_previa.hide()
            if self.previa:
                self.previa.hide()
        else:
            self._mostrar(self.estado.info.avisos)

    def escolher_configuracao(self):
        caminho, _ = QFileDialog.getOpenFileName(self, "Abrir configuração salva", str(Path.home()),
                                                 "Configuração do Certeza & Alfa (*.json)")
        if caminho:
            self.usar_configuracao(caminho)

    def usar_configuracao(self, caminho):
        config, cabecalhos = abrir_configuracao(caminho)
        ajustada, avisos = ajustar_a_planilha(config, cabecalhos, self.estado.df)
        self.estado.config = ajustada
        self._mostrar(self.estado.info.avisos + avisos)
        n = sum(len(g.fatores) for g in ajustada.grupos)
        QMessageBox.information(self, "Configuração carregada",
                                f"A configuração foi aplicada: {len(ajustada.grupos)} grupo(s) e {n} fator(es). "
                                "Confira as próximas etapas antes de calcular.")

    # --- exibição ------------------------------------------------------------------------------

    def _mostrar(self, avisos):
        e = self.estado
        self.lbl_resumo.setText(
            f"<b>{e.caminho.name}</b> · análise \"{e.analise.nome}\"<br>{len(e.df)} respostas · {len(e.info.perguntas)} perguntas com "
            "escala de 1 a 5 pontos encontradas.")
        if e.info.textos_convertidos:
            pares = ", ".join(f"\"{t}\" → {n}" for t, n in sorted(e.info.textos_convertidos.items(),
                                                                  key=lambda x: x[1]))
            self.lbl_conversao.setText(f"Respostas escritas foram convertidas em números: {pares}.")
        else:
            self.lbl_conversao.setText("As respostas já estavam em números de 1 a 5; nada precisou ser "
                                       "convertido.")
        self.cartao.show()
        self.avisos.mostrar(avisos)

        if self.previa:
            self.corpo.removeWidget(self.previa)
            self.previa.deleteLater()
        self.previa = Tabela(_tabela_previa(e.df), dica=False)
        self.previa.setMinimumHeight(240)
        self.corpo.insertWidget(self.corpo.count() - 1, self.previa)
        self.lbl_previa.show()
        self._botao_abrir()

    def avancar(self):
        if self.estado.df is None:
            raise ErroUsuario("Abra a planilha primeiro, clicando no botão \"Abrir planilha\".")
        return True


def _tabela_previa(df):
    """Cinco primeiras linhas, com o texto das perguntas no lugar dos cabeçalhos longos."""
    previa = df.head(5).copy()
    previa.columns = [f"{letra_coluna(j)}: {rotulo_item(c).replace(chr(10), ' ')[:45]}"
                      for j, c in enumerate(df.columns)]

    def texto(v):
        if pd.isna(v):
            return ""
        if isinstance(v, float) and v.is_integer():
            return str(int(v))
        return str(v)[:60]

    return previa.map(texto) if hasattr(previa, "map") else previa.applymap(texto)
