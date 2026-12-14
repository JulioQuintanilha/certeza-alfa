"""Etapa 3 — Montar os fatores (uma tela para cada grupo)."""

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (QAbstractItemView, QGridLayout, QHBoxLayout, QListWidget, QListWidgetItem,
                               QPushButton, QVBoxLayout)

from nucleo.configuracao import Fator
from nucleo.erros import ErroUsuario
from nucleo.rede_logica import letra_do_fator

from .. import componentes
from ..componentes import alternar_ao_clicar, com_icone, rotulo
from ..estilo import marcar_cta
from ..janela import Tela


class TelaFatores(Tela):
    nome_curto = "Fatores"

    def __init__(self, estado):
        super().__init__(estado)
        self.i = 0  # grupo que está sendo montado
        self.corpo.addWidget(rotulo(
            "Um fator é um conjunto de perguntas sobre o mesmo assunto. Crie os fatores, dê um nome a "
            "cada um e marque as perguntas que pertencem a ele. A ordem dos fatores define as letras "
            "A, B, C… usadas na combinação; para mudar a ordem, arraste o fator na lista.", "explicacao"))
        self.btn_copiar = com_icone(QPushButton("Copiar os fatores do grupo anterior"), "duplicar")
        self.btn_copiar.clicked.connect(self.copiar_anterior)
        self.corpo.addWidget(self.btn_copiar, alignment=Qt.AlignLeft)

        colunas = QHBoxLayout()
        esq = QVBoxLayout()
        esq.addWidget(rotulo("<b>Fatores</b>"))
        self.lista_fatores = QListWidget()
        self.lista_fatores.setMinimumWidth(320)
        self.lista_fatores.setDragDropMode(QAbstractItemView.InternalMove)  # arrastar muda a ordem
        self.lista_fatores.model().rowsMoved.connect(lambda *_: QTimer.singleShot(0, self._reordenou))
        esq.addWidget(self.lista_fatores)
        botoes = QGridLayout()
        for texto, acao, lin, col, larg, nome_icone in [
                ("Novo fator", self.novo, 0, 0, 2, "mais"), ("Renomear", self.renomear, 1, 0, 1, "renomear"),
                ("Apagar", self.apagar, 1, 1, 1, "apagar")]:
            b = com_icone(QPushButton(texto), nome_icone)
            b.clicked.connect(acao)
            if texto == "Novo fator":
                b.setObjectName("destaque")  # azul enquanto o grupo não tem fatores
                self.btn_novo = b
            botoes.addWidget(b, lin, col, 1, larg)
        esq.addLayout(botoes)
        dir_ = QVBoxLayout()
        self.lbl_perguntas = rotulo("")
        dir_.addWidget(self.lbl_perguntas)
        self.lista_perguntas = QListWidget()
        self.lista_perguntas.setObjectName("perguntas")
        self.lista_perguntas.setWordWrap(True)
        self.lista_perguntas.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        alternar_ao_clicar(self.lista_perguntas)  # clicar no texto da pergunta também marca
        self.lbl_vazio = rotulo("← Comece clicando em <b>Novo fator</b> e dê um nome a ele "
                                "(por exemplo, Gestão).<br><br>Depois, as perguntas aparecem aqui para "
                                "você marcar quais fazem parte desse fator.", "frase")
        self.lbl_vazio.setAlignment(Qt.AlignCenter)
        dir_.addWidget(self.lbl_vazio, 1)
        dir_.addWidget(self.lista_perguntas)
        self.btn_intervalo = com_icone(QPushButton("Marcar intervalo"), "intervalo")
        self.btn_intervalo.setToolTip("Marca todas as perguntas entre a primeira e a última que você marcou. "
                                      "Fica disponível quando houver duas perguntas marcadas com outras "
                                      "entre elas.")
        self.btn_intervalo.clicked.connect(self.marcar_intervalo)
        self.btn_todas = com_icone(QPushButton("Marcar todas"), "marcar")
        self.btn_todas.setToolTip("Marca todas as perguntas que ainda não estão em outro fator.")
        self.btn_todas.clicked.connect(self.marcar_todas)
        self.btn_desmarcar = com_icone(QPushButton("Desmarcar todas"), "desmarcar")
        self.btn_desmarcar.clicked.connect(self.desmarcar_todas)
        self.lbl_dica = rotulo("Dica: marque a primeira e a última pergunta do fator e clique em "
                               "<b>Marcar intervalo</b>; ou use <b>Marcar todas</b> para pegar todas as "
                               "perguntas livres.", "explicacao")
        dir_.insertWidget(1, self.lbl_dica)  # logo abaixo do título da lista
        acoes = QHBoxLayout()
        for w in (self.btn_intervalo, self.btn_todas, self.btn_desmarcar):
            acoes.addWidget(w)
        acoes.addStretch()
        dir_.addLayout(acoes)
        colunas.addLayout(esq, 1)
        colunas.addLayout(dir_, 3)
        self.corpo.addLayout(colunas, 1)

        self.lista_fatores.currentRowChanged.connect(self._mostrar_perguntas)
        self.lista_perguntas.itemChanged.connect(self._marcou)
        self.perguntas = []

    # --- navegação entre grupos ----------------------------------------------------------------

    @property
    def grupo(self):
        return self.estado.config.grupos[self.i]

    def titulo_atual(self):
        n = len(self.estado.config.grupos)
        if n == 1 and self.grupo.valor is None:
            return "Monte os fatores"
        return f"Monte os fatores do grupo \"{self.grupo.nome}\"" + (f"  ({self.i + 1} de {n})" if n > 1 else "")

    def ao_entrar(self, voltando=False):
        self.i = len(self.estado.config.grupos) - 1 if voltando else 0
        self._montar()

    def avancar(self):
        if not self.grupo.fatores:
            raise ErroUsuario("Crie pelo menos um fator, clicando em \"Novo fator\".")
        vazios = [f.nome for f in self.grupo.fatores if not f.colunas]
        if vazios:
            raise ErroUsuario(f"O fator \"{vazios[0]}\" está sem perguntas. Marque as perguntas dele ou "
                              "apague o fator.")
        if self.i < len(self.estado.config.grupos) - 1:
            self.i += 1
            self._montar()
            return False
        return True

    def voltar(self):
        if self.i > 0:
            self.i -= 1
            self._montar()
            return False
        return True

    # --- montagem da tela ----------------------------------------------------------------------

    def _montar(self, linha=0):
        self.perguntas = self.estado.perguntas_do_grupo(self.grupo)
        self.btn_copiar.setVisible(self.i > 0)
        self.lista_fatores.blockSignals(True)
        self.lista_fatores.clear()
        for k, f in enumerate(self.grupo.fatores):
            item = QListWidgetItem(f"{letra_do_fator(k)} · {f.nome}  ({len(f.colunas)} pergunta(s))")
            item.setData(Qt.UserRole, k)  # posição original, para saber a nova ordem depois de arrastar
            self.lista_fatores.addItem(item)
        self.lista_fatores.blockSignals(False)
        if self.grupo.fatores:
            self.lista_fatores.setCurrentRow(min(linha, len(self.grupo.fatores) - 1))
        self._mostrar_perguntas()

    def _fator_atual(self):
        k = self.lista_fatores.currentRow()
        return self.grupo.fatores[k] if 0 <= k < len(self.grupo.fatores) else None

    def _mostrar_perguntas(self):
        fator = self._fator_atual()
        self.lista_perguntas.blockSignals(True)
        self.lista_perguntas.clear()
        if fator is None:
            self.lbl_perguntas.setText("")
        else:
            self.lbl_perguntas.setText(f"<b>Marque as perguntas do fator \"{fator.nome}\"</b>")
            dono = {c: f.nome for f in self.grupo.fatores if f is not fator for c in f.colunas}
            # primeiro as perguntas livres ou deste fator; no fim, as que já estão em outro fator
            for p in sorted(self.perguntas, key=lambda p: p.indice in dono):
                texto = f"{p.rotulo.replace(chr(10), ' ')}   [coluna {p.letra}]"
                item = QListWidgetItem()
                item.setData(Qt.UserRole, p.indice)
                if p.indice in dono:
                    item.setText(f"{texto}  — já está no fator \"{dono[p.indice]}\"")
                    item.setFlags(Qt.NoItemFlags)
                else:
                    item.setText(texto)
                    item.setFlags(Qt.ItemIsUserCheckable | Qt.ItemIsEnabled | Qt.ItemIsSelectable)
                    item.setCheckState(Qt.Checked if p.indice in fator.colunas else Qt.Unchecked)
                self.lista_perguntas.addItem(item)
        for w in (self.lista_perguntas, self.btn_intervalo, self.btn_todas, self.btn_desmarcar, self.lbl_dica):
            w.setVisible(fator is not None)
        self.lbl_vazio.setVisible(fator is None)
        self._atualizar_botoes()

    def pronta(self):
        fatores = self.grupo.fatores if self.estado.config.grupos else []
        return bool(fatores) and all(f.colunas for f in fatores)

    def _atualizar_botoes(self):
        """Um botão azul por vez: "Novo fator" até existir um fator; depois, o Avançar.

        Os botões de marcar só ficam ativos quando têm o que fazer.
        """
        marcar_cta(self.btn_novo, not self.grupo.fatores)
        itens = self._itens_perguntas()
        livres = [it for it in itens if it.flags() & Qt.ItemIsUserCheckable]
        marcadas = [k for k, it in enumerate(itens) if it.checkState() == Qt.Checked]
        self.btn_todas.setEnabled(any(it.checkState() != Qt.Checked for it in livres))
        self.btn_desmarcar.setEnabled(bool(marcadas))
        self.btn_intervalo.setEnabled(len(marcadas) >= 2 and any(
            it.flags() & Qt.ItemIsUserCheckable and it.checkState() != Qt.Checked
            for it in itens[marcadas[0]:marcadas[-1]]))
        if self.janela:
            self.janela.atualizar()
        self.lista_perguntas.blockSignals(False)

    def _marcou(self, item):
        fator = self._fator_atual()
        j = item.data(Qt.UserRole)
        if item.checkState() == Qt.Checked and j not in fator.colunas:
            fator.colunas = sorted(fator.colunas + [j])
        elif item.checkState() != Qt.Checked and j in fator.colunas:
            fator.colunas.remove(j)
        k = self.lista_fatores.currentRow()
        self.lista_fatores.item(k).setText(f"{letra_do_fator(k)} · {fator.nome}  ({len(fator.colunas)} pergunta(s))")
        self._atualizar_botoes()

    # --- ações dos botões ----------------------------------------------------------------------

    def _pedir_nome(self, titulo, atual="", botao="Criar"):
        nome = componentes.pedir_texto(self, titulo, "Nome do fator (ex.: Gestão, Comunicação):", atual, botao)
        if not nome:
            return None
        outros = [f.nome.lower() for f in self.grupo.fatores if f.nome != atual]
        if nome.lower() in outros:
            raise ErroUsuario(f"Já existe um fator chamado \"{nome}\" neste grupo. Escolha outro nome.")
        return nome

    def novo(self):
        nome = self._pedir_nome("Novo fator")
        if nome:
            self.grupo.fatores.append(Fator(nome, []))
            self._montar(len(self.grupo.fatores) - 1)

    def renomear(self):
        fator = self._fator_atual()
        if fator is None:
            return
        nome = self._pedir_nome("Renomear fator", fator.nome, "Renomear")
        if nome:
            fator.nome = nome
            self._montar(self.lista_fatores.currentRow())

    def apagar(self):
        fator = self._fator_atual()
        if fator is None:
            return
        if componentes.confirmar(self, "Apagar fator", f"Apagar o fator \"{fator.nome}\"? "
                                 "As perguntas dele voltam a ficar livres.", "Apagar"):
            k = self.lista_fatores.currentRow()
            self.grupo.fatores.remove(fator)
            self._montar(max(0, k - 1))

    def _reordenou(self):
        """O usuário arrastou um fator: aplica a nova ordem (e, com ela, as novas letras)."""
        antigos = self.grupo.fatores
        ordem = [self.lista_fatores.item(r).data(Qt.UserRole) for r in range(self.lista_fatores.count())]
        if sorted(ordem) != list(range(len(antigos))):
            return
        self.grupo.fatores = [antigos[k] for k in ordem]
        self._montar(self.lista_fatores.currentRow())

    def _itens_perguntas(self):
        return [self.lista_perguntas.item(k) for k in range(self.lista_perguntas.count())]

    def marcar_intervalo(self):
        """Marca todas as perguntas livres entre a primeira e a última já marcadas."""
        itens = self._itens_perguntas()
        marcadas = [k for k, it in enumerate(itens) if it.checkState() == Qt.Checked]
        if len(marcadas) < 2:
            return  # o botão fica desativado nesse caso
        for it in itens[marcadas[0]:marcadas[-1]]:
            if it.flags() & Qt.ItemIsUserCheckable:  # pula as que já estão em outro fator
                it.setCheckState(Qt.Checked)

    def marcar_todas(self):
        """Marca todas as perguntas que ainda não estão em outro fator."""
        for it in self._itens_perguntas():
            if it.flags() & Qt.ItemIsUserCheckable and it.checkState() != Qt.Checked:
                it.setCheckState(Qt.Checked)

    def desmarcar_todas(self):
        for it in self._itens_perguntas():
            if it.checkState() == Qt.Checked:
                it.setCheckState(Qt.Unchecked)

    def copiar_anterior(self):
        """Copia nomes e perguntas do grupo anterior (só as perguntas que este grupo respondeu)."""
        anterior = self.estado.config.grupos[self.i - 1]
        if self.grupo.fatores:
            if not componentes.confirmar(self, "Copiar fatores", "Os fatores deste grupo serão "
                                         "substituídos pelos do grupo anterior.", "Substituir"):
                return
        respondidas = {p.indice for p in self.perguntas}
        self.grupo.fatores = [Fator(f.nome, [c for c in f.colunas if c in respondidas])
                              for f in anterior.fatores]
        self._montar()
