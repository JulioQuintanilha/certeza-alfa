"""Etapa 2 — Separar (ou não) os respondentes em grupos."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QAbstractItemView, QComboBox, QHeaderView, QRadioButton, QTableWidget,
                               QTableWidgetItem)

from nucleo.configuracao import Grupo
from nucleo.erros import ErroUsuario
from nucleo.leitura import colunas_para_grupos

from ..componentes import SemContornoDeFoco, alternar_ao_clicar, rotulo
from ..janela import Tela

NOME_TODOS = "Todos os respondentes"


class TelaGrupos(Tela):
    titulo = "Os respondentes devem ser separados em grupos?"
    nome_curto = "Grupos"

    def __init__(self, estado):
        super().__init__(estado)
        self.corpo.addWidget(rotulo("Se o questionário foi respondido por públicos diferentes (por exemplo, "
                                    "servidores e gestores), cada grupo pode ser analisado separadamente.",
                                    "explicacao"))
        self.rb_todos = QRadioButton("Não, analisar todas as respostas juntas")
        self.rb_separar = QRadioButton("Sim, separar pela resposta da pergunta:")
        self.combo = QComboBox()
        self.combo.setMinimumWidth(500)
        # Com o desenhista padrão, a lista aberta ignora as cores do tema (a opção sob o mouse
        # ficava branca); este segue a folha de estilo e não desenha o contorno de foco.
        self.combo.setItemDelegate(SemContornoDeFoco(self.combo))
        self.lbl_sem_coluna = rotulo("Nenhuma pergunta desta planilha serve para separar grupos.", "explicacao")
        self.tabela = QTableWidget(0, 3)
        self.tabela.setHorizontalHeaderLabels(["Resposta (marque os grupos a analisar)", "Pessoas",
                                               "Nome do grupo nos resultados (pode mudar)"])
        self.tabela.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.tabela.verticalHeader().hide()
        self.tabela.setSelectionMode(QAbstractItemView.NoSelection)
        self.tabela.setMinimumHeight(220)
        alternar_ao_clicar(self.tabela)  # clicar no nome da resposta também marca
        for w in (self.rb_todos, self.rb_separar, self.combo, self.lbl_sem_coluna, self.tabela):
            self.corpo.addWidget(w)
        self.corpo.addStretch()

        self.rb_todos.toggled.connect(self._habilitar)
        self.combo.currentIndexChanged.connect(self._preencher_tabela)
        self._df_atual = None
        self.candidatas = []

    def ao_entrar(self, voltando=False):
        e = self.estado
        if self._df_atual is not e.df:  # planilha nova: recalcula as colunas possíveis
            self._df_atual = e.df
            self.candidatas = colunas_para_grupos(e.df)
            self.combo.blockSignals(True)
            self.combo.clear()
            for j, texto, valores in self.candidatas:
                self.combo.addItem(f"{texto[:70]}  ({len(valores)} respostas diferentes)", j)
            self.combo.blockSignals(False)
        self.rb_separar.setEnabled(bool(self.candidatas))
        self.lbl_sem_coluna.setVisible(not self.candidatas)

        indices = [c[0] for c in self.candidatas]
        if e.config.coluna_grupo in indices:  # restaura o que já estava configurado
            self.combo.setCurrentIndex(indices.index(e.config.coluna_grupo))
            self.rb_separar.setChecked(True)
        else:
            self.rb_todos.setChecked(True)
        self._preencher_tabela()
        self._habilitar()

    def _habilitar(self):
        separar = self.rb_separar.isChecked()
        self.combo.setEnabled(separar)
        self.tabela.setEnabled(separar)

    def _preencher_tabela(self):
        self.tabela.setRowCount(0)
        if not self.candidatas or self.combo.currentIndex() < 0:
            return
        j, _, valores = self.candidatas[self.combo.currentIndex()]
        cfg = self.estado.config
        ja = {str(g.valor): g.nome for g in cfg.grupos} if cfg.coluna_grupo == j else {}
        for valor, qtd in valores.items():
            r = self.tabela.rowCount()
            self.tabela.insertRow(r)
            item = QTableWidgetItem(valor)
            item.setFlags(Qt.ItemIsUserCheckable | Qt.ItemIsEnabled)
            item.setCheckState(Qt.Checked if (not ja or valor in ja) else Qt.Unchecked)
            self.tabela.setItem(r, 0, item)
            n = QTableWidgetItem(str(qtd))
            n.setFlags(Qt.ItemIsEnabled)
            self.tabela.setItem(r, 1, n)
            self.tabela.setItem(r, 2, QTableWidgetItem(ja.get(valor, valor)))

    def avancar(self):
        cfg = self.estado.config
        antigos = {(cfg.coluna_grupo, g.valor): g for g in cfg.grupos}  # mantém fatores já montados
        if self.rb_todos.isChecked():
            antigo = antigos.get((None, None))
            cfg.coluna_grupo = None
            cfg.grupos = [antigo or Grupo(NOME_TODOS, None)]
            return True

        j = self.combo.currentData()
        novos = []
        for r in range(self.tabela.rowCount()):
            if self.tabela.item(r, 0).checkState() != Qt.Checked:
                continue
            valor = self.tabela.item(r, 0).text()
            nome = self.tabela.item(r, 2).text().strip()
            if not nome:
                raise ErroUsuario(f"O grupo \"{valor}\" está sem nome. Escreva um nome na última coluna.")
            g = antigos.get((j, valor)) or Grupo(nome, valor)
            g.nome = nome
            novos.append(g)
        if not novos:
            raise ErroUsuario("Marque pelo menos um grupo para analisar.")
        nomes = [g.nome.lower() for g in novos]
        if len(set(nomes)) != len(nomes):
            raise ErroUsuario("Dois grupos estão com o mesmo nome. Dê um nome diferente a cada um.")
        cfg.coluna_grupo, cfg.grupos = j, novos
        return True
