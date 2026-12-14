"""Etapa 4 — Marcar perguntas com escala invertida (opcional)."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QListWidget, QListWidgetItem

from nucleo.leitura import letra_coluna

from ..componentes import alternar_ao_clicar, rotulo
from ..janela import Tela


class TelaInvertidas(Tela):
    titulo = "Alguma pergunta foi escrita ao contrário?"
    nome_curto = "Invertidas"

    def __init__(self, estado):
        super().__init__(estado)
        self.corpo.addWidget(rotulo(
            "Marque só as frases em que concordar é algo ruim (por exemplo, \"O teletrabalho atrapalha a "
            "comunicação da equipe\"). Nessas perguntas a resposta é invertida antes do cálculo: 1 vira 5, "
            "2 vira 4, e assim por diante. <b>Na dúvida, não marque nada e clique em Avançar.</b>",
            "explicacao"))
        self.lista = QListWidget()
        self.lista.setObjectName("perguntas")
        self.lista.setWordWrap(True)
        self.lista.itemChanged.connect(self._marcou)
        alternar_ao_clicar(self.lista)  # clicar no texto da pergunta também marca
        self.corpo.addWidget(self.lista, 1)

    def ao_entrar(self, voltando=False):
        cfg = self.estado.config
        usadas = cfg.colunas_usadas()
        cfg.invertidas = [j for j in cfg.invertidas if j in usadas]  # tira perguntas que saíram dos fatores
        self.lista.blockSignals(True)
        self.lista.clear()
        for j in usadas:
            item = QListWidgetItem(f"{self.estado.rotulo_pergunta(j).replace(chr(10), ' ')}   "
                                   f"[coluna {letra_coluna(j)}]")
            item.setData(Qt.UserRole, j)
            item.setFlags(Qt.ItemIsUserCheckable | Qt.ItemIsEnabled | Qt.ItemIsSelectable)
            item.setCheckState(Qt.Checked if j in cfg.invertidas else Qt.Unchecked)
            self.lista.addItem(item)
        self.lista.blockSignals(False)

    def _marcou(self, item):
        j, cfg = item.data(Qt.UserRole), self.estado.config
        if item.checkState() == Qt.Checked:
            cfg.invertidas = sorted(set(cfg.invertidas) | {j})
        else:
            cfg.invertidas = [c for c in cfg.invertidas if c != j]
