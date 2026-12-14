"""Etapa 5 — Como combinar os fatores (rede OR/AND) e calcular."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QButtonGroup, QFrame, QLineEdit, QRadioButton, QToolButton, QVBoxLayout

from nucleo.configuracao import (MODO_ARTIGO, MODO_AVANCADO, MODO_BASTA_UM, MODO_TODOS, REDES_ARTIGO)
from nucleo.erros import ErroUsuario
from nucleo.rede_logica import analisar, letra_do_fator

from ..componentes import rotulo
from ..janela import Tela


class TelaCombinacao(Tela):
    titulo = "Como os fatores devem ser combinados?"
    nome_curto = "Combinação"
    texto_avancar = "Calcular resultados"

    def __init__(self, estado):
        super().__init__(estado)
        self.corpo.addWidget(rotulo("O resultado final de cada grupo junta todos os fatores. Escolha como "
                                    "eles devem ser juntados.", "explicacao"))
        self.opcoes = {}
        self.grupo_opcoes = QButtonGroup(self)  # as 4 opções se excluem, mesmo em painéis diferentes
        for modo, texto, explicacao in [
            (MODO_ARTIGO, "Usar a combinação padrão do artigo (recomendado)",
             "A mesma combinação usada por Sanches, Meireles e De Sordi (2011) para essa quantidade de "
             "fatores. Funciona com até 6 fatores."),
            (MODO_TODOS, "Todos os fatores precisam ser bem avaliados",
             "O resultado acompanha o fator com a pior avaliação."),
            (MODO_BASTA_UM, "Basta um fator ser bem avaliado",
             "O resultado acompanha o fator com a melhor avaliação."),
        ]:
            rb = QRadioButton(texto)
            self.opcoes[modo] = rb
            self.grupo_opcoes.addButton(rb)
            self.corpo.addWidget(rb)
            lbl = rotulo(explicacao, "explicacao")
            lbl.setContentsMargins(34, 0, 0, 6)
            self.corpo.addWidget(lbl)

        # Modo avançado, recolhido por padrão
        self.btn_avancado = QToolButton()
        self.btn_avancado.setText("▸  Modo avançado: montar a combinação com AND, OR e parênteses")
        self.btn_avancado.setCheckable(True)
        self.btn_avancado.setToolButtonStyle(Qt.ToolButtonTextOnly)
        self.btn_avancado.toggled.connect(self._mostrar_avancado)
        self.corpo.addWidget(self.btn_avancado, alignment=Qt.AlignLeft)
        self.painel = QFrame()
        self.painel.setObjectName("cartao")
        self.painel_layout = QVBoxLayout(self.painel)
        rb = QRadioButton("Usar a combinação que eu montar abaixo")
        self.opcoes[MODO_AVANCADO] = rb
        self.grupo_opcoes.addButton(rb)
        self.painel_layout.addWidget(rb)
        self.painel_layout.addWidget(rotulo(
            "AND( ) exige todos os fatores de dentro; OR( ) basta um. Separe os fatores com vírgulas. "
            "Exemplo: AND(OR(A,B),C) quer dizer \"(A ou B) e C\".", "explicacao"))
        self.editores = []  # (campo, rótulo de validação) por grupo
        self.painel.hide()
        self.corpo.addWidget(self.painel)
        self.corpo.addStretch()

    def _mostrar_avancado(self, aberto):
        self.painel.setVisible(aberto)
        self.btn_avancado.setText(("▾" if aberto else "▸") + self.btn_avancado.text()[1:])

    def ao_entrar(self, voltando=False):
        cfg = self.estado.config
        maior = max(len(g.fatores) for g in cfg.grupos)
        artigo = self.opcoes[MODO_ARTIGO]
        artigo.setEnabled(maior in REDES_ARTIGO)
        if maior not in REDES_ARTIGO and cfg.modo_rede == MODO_ARTIGO:
            cfg.modo_rede = MODO_TODOS
        self.opcoes[cfg.modo_rede].setChecked(True)
        if cfg.modo_rede == MODO_AVANCADO:
            self.btn_avancado.setChecked(True)

        # Um campo por grupo, com a legenda das letras
        while self.editores:
            for w in self.editores.pop():
                self.painel_layout.removeWidget(w)
                w.deleteLater()
        for g in cfg.grupos:
            n = len(g.fatores)
            legenda = rotulo(f"<b>{g.nome}</b>: " + ", ".join(f"{letra_do_fator(k)} = {f.nome}"
                                                                for k, f in enumerate(g.fatores)))
            campo = QLineEdit(g.rede_avancada or REDES_ARTIGO.get(n, "AND(" + ",".join(
                letra_do_fator(k) for k in range(n)) + ")"))
            status = rotulo("")
            campo.textChanged.connect(lambda _t, c=campo, s=status, n=n: self._validar(c, s, n))
            self._validar(campo, status, n)
            for w in (legenda, campo, status):
                self.painel_layout.addWidget(w)
            self.editores.append((legenda, campo, status))

    @staticmethod
    def _validar(campo, status, n):
        try:
            analisar(campo.text(), n)
            status.setObjectName("ok")
            status.setText("✓ Combinação válida.")
        except ErroUsuario as e:
            status.setObjectName("erro")
            status.setText(str(e))
        status.setStyleSheet("")  # reaplica o estilo depois de trocar o nome

    def avancar(self):
        cfg = self.estado.config
        modo = next((m for m, rb in self.opcoes.items() if rb.isChecked()), None)
        if modo is None:
            raise ErroUsuario("Escolha uma das formas de combinar os fatores.")
        cfg.modo_rede = modo
        for g, (_, campo, _) in zip(cfg.grupos, self.editores):
            g.rede_avancada = campo.text().strip().upper() if modo == MODO_AVANCADO else ""
        self.estado.calcular()
        return True
