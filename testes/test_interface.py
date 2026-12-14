"""Teste de fumaça da interface: percorre o assistente inteiro como um usuário faria.

Usa a planilha de exemplo e a mesma configuração do notebook, e confere se o resultado na tela
é o do notebook. As caixas de diálogo são simuladas. Fica de fora se o PySide6 não estiver
instalado. Para guardar um print de cada tela, defina a variável PRINTS com uma pasta.
"""

import os
import tempfile
import unittest
from pathlib import Path

import logging  # noqa: E402

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

# Saída limpa no build.bat: os erros simulados de propósito não são impressos
logging.getLogger().addHandler(logging.NullHandler())

from apoio import G1N_FUNCIONARIOS, PLANILHA_EXEMPLO, colunas  # noqa: E402
from nucleo.interpretacao import frase_g1n  # noqa: E402


try:
    from PySide6.QtCore import Qt, qInstallMessageHandler
    from PySide6.QtWidgets import QApplication, QFileDialog, QInputDialog, QMessageBox

    # Sem tela de verdade, o Qt avisa coisas como "propagateSizeHints" e "fonts": não são erros
    qInstallMessageHandler(lambda *_: None)
except ImportError:  # pragma: no cover
    QApplication = None


@unittest.skipIf(QApplication is None, "PySide6 não instalado")
class TestAssistente(unittest.TestCase):

    def setUp(self):
        import sys

        from PySide6.QtCore import QFile, QSettings

        from interface.erros import tratar_excecao
        from interface.janela import Janela

        self.app = QApplication.instance() or QApplication([])
        self.app.setStyle("Fusion")
        self.mensagens = []
        self._originais = (QMessageBox.warning, QMessageBox.information, QMessageBox.question,
                           QMessageBox.critical, QInputDialog.getText, QFileDialog.getSaveFileName,
                           sys.excepthook)
        QMessageBox.warning = lambda _p, _t, texto, *a: self.mensagens.append(("aviso", texto))
        QMessageBox.critical = lambda _p, _t, texto, *a: self.mensagens.append(("erro", texto))
        QMessageBox.information = lambda _p, _t, texto, *a: self.mensagens.append(("info", texto))
        QMessageBox.question = lambda *a: QMessageBox.Yes
        self.nomes = []
        QInputDialog.getText = lambda *a, **k: (self.nomes.pop(0), True)
        from interface import componentes
        self._componentes = (componentes.pedir_texto, componentes.confirmar)
        componentes.pedir_texto = lambda *a, **k: self.nomes.pop(0)  # nome "digitado"
        componentes.confirmar = lambda *a, **k: True                # "Sim" nas confirmações
        self.destino_salvar = ""
        QFileDialog.getSaveFileName = lambda *a, **k: (self.destino_salvar, "")
        sys.excepthook = tratar_excecao
        self.tmp = tempfile.TemporaryDirectory()
        # Lixeira simulada: o teste não pode encher a Lixeira de verdade de quem roda o build.bat
        self.lixeira = []
        self._lixeira_original = QFile.moveToTrash

        def para_lixeira(caminho, *a):
            self.lixeira.append(caminho)
            import shutil
            shutil.rmtree(caminho)
            return True
        QFile.moveToTrash = staticmethod(para_lixeira)
        self.ajustes = QSettings(str(Path(self.tmp.name) / "ajustes.ini"), QSettings.IniFormat)
        self.ajustes.setValue("tema", "claro")
        self.janela = Janela(raiz=Path(self.tmp.name) / "biblioteca", ajustes=self.ajustes)
        self.janela.resize(1280, 860)
        self.janela.show()
        self.pasta_prints = os.environ.get("PRINTS")

    def tearDown(self):
        import sys
        (QMessageBox.warning, QMessageBox.information, QMessageBox.question, QMessageBox.critical,
         QInputDialog.getText, QFileDialog.getSaveFileName, sys.excepthook) = self._originais
        from PySide6.QtCore import QFile

        from interface import componentes
        QFile.moveToTrash = self._lixeira_original
        componentes.pedir_texto, componentes.confirmar = self._componentes
        self.janela.close()
        self.tmp.cleanup()

    def _print(self, nome):
        self.app.processEvents()
        if self.pasta_prints:
            self.janela.grab().save(str(Path(self.pasta_prints) / f"{nome}.png"))

    def _etapa(self):
        return self.janela.pilha.currentIndex()

    def _marcar(self, tela, indices):
        """Como o usuário faria: marca a primeira e a última e clica em "Marcar intervalo"."""
        for k in range(tela.lista_perguntas.count()):
            item = tela.lista_perguntas.item(k)
            if item.data(Qt.UserRole) in (indices[0], indices[-1]):
                item.setCheckState(Qt.Checked)
        self.assertTrue(tela.btn_intervalo.isEnabled())
        tela.btn_intervalo.click()
        self.assertEqual(tela._fator_atual().colunas, indices)

    def test_caminho_completo(self):
        j = self.janela
        # 0. Minhas análises, ainda vazia
        self.assertEqual(self._etapa(), 0)
        self.assertTrue(j.tela.lbl_vazio.isVisibleTo(j.tela))
        self._print("0_minhas_analises_vazia")
        j.nova_analise()

        # 1. Avançar sem planilha: mensagem clara, continua na etapa 1
        self.assertEqual(self._etapa(), 1)
        j.btn_avancar.click()
        self.assertEqual(self._etapa(), 1)
        self.assertIn("Abra a planilha primeiro", self.mensagens[-1][1])
        self._print("1a_inicio")

        j.tela.carregar(PLANILHA_EXEMPLO)
        self._print("1b_planilha_aberta")
        j.btn_avancar.click()

        # 2. Grupos pela coluna F, renomeando os grupos como no notebook
        self.assertEqual(self._etapa(), 2)
        t = j.tela
        t.rb_separar.setChecked(True)
        nomes = {"Funcionário(a)": "Funcionários", "Supervisor(a)": "Supervisores"}
        for r in range(t.tabela.rowCount()):
            t.tabela.item(r, 2).setText(nomes[t.tabela.item(r, 0).text()])
        self._print("2_grupos")
        j.btn_avancar.click()

        # 3. Fatores, um grupo por vez
        t = j.tela
        self.assertEqual(self._etapa(), 3)
        self._print("3_fatores_vazio")
        j.btn_avancar.click()  # sem fatores: tem que barrar
        self.assertIn("Crie pelo menos um fator", self.mensagens[-1][1])
        ordem = list(t.estado.config.grupos)
        fatores_nb = {"Funcionários": [("Organização", "I:S"), ("Colaboração", "T:Y"), ("Resultados", "Z:AG")],
                      "Supervisores": [("Organização", "AH:AU"), ("Colaboração", "AV:BA"), ("Resultados", "BB:BI"),
                                   ("Habilidades", "BJ:BS")]}
        for k, grupo in enumerate(ordem):
            self.assertEqual(t.i, k)
            for nome, intervalo in fatores_nb[grupo.nome]:
                self.nomes.append(nome)
                t.novo()
                self._marcar(t, colunas(intervalo))
            self._print(f"3_fatores_{grupo.nome}")
            j.btn_avancar.click()

        # 4. Invertidas: nenhuma
        self.assertEqual(self._etapa(), 4)
        self._print("4_invertidas")
        j.btn_avancar.click()

        # 5. Combinação: padrão do artigo; o modo avançado mostra os campos
        self.assertEqual(self._etapa(), 5)
        t = j.tela
        self.assertTrue(t.opcoes["artigo"].isChecked())
        t.btn_avancado.setChecked(True)
        self._print("5_combinacao")
        j.btn_avancar.click()

        # 6. Resultados iguais aos do notebook
        self.assertEqual(self._etapa(), 6)
        res = j.estado.resultado.tabelas["Resultado"]
        self.assertAlmostEqual(res.loc[0, "G1n"], G1N_FUNCIONARIOS, delta=1e-4)
        self.assertEqual(res.loc[0, "Frase simples (concordância)"], frase_g1n(G1N_FUNCIONARIOS))
        self.assertTrue(any("menos de 30" in a for a in j.estado.resultado.avisos))
        self._print("6_resultados")
        from PySide6.QtWidgets import QTabWidget
        j.tela.findChild(QTabWidget).setCurrentIndex(3)
        j.pilha.currentWidget().verticalScrollBar().setValue(10_000)
        self._print("6b_tabela")

        # Etapa final: sem Avançar; "Baixar resultados", no topo, abre o menu com os três arquivos
        self.assertFalse(j.btn_avancar.isVisible())
        self.assertTrue(j.btn_baixar.isVisible())
        j.btn_baixar.click()
        self.assertEqual(self._etapa(), 6)  # continua nos resultados
        self.assertTrue(j.tela.menu.isVisible())
        self._print("6c_menu_baixar")
        if self.pasta_prints:  # a tela inteira, para ver o menu aberto no lugar certo
            self.app.primaryScreen().grabWindow(0).save(str(Path(self.pasta_prints) / "6d_menu.png"))
        j.tela.menu.hide()
        pasta = Path(self.tmp.name)
        for acao, nome in zip(j.tela.menu.actions(), ("r", "g", "c")):
            self.destino_salvar = str(pasta / nome)  # sem extensão: o programa completa
            acao.trigger()
        for nome in ("r.xlsx", "g.png", "c.json"):
            self.assertTrue((pasta / nome).stat().st_size > 0, nome)
        self.assertIn("c.json", self.mensagens[-1][1])  # confirmação "Arquivo salvo"

        # Voltar até os fatores do 2º grupo
        for _ in range(3):
            j.btn_voltar.click()
        self.assertFalse(j.btn_baixar.isVisible())
        self.assertTrue(j.btn_avancar.isVisible())
        self.assertEqual(self._etapa(), 3)
        self.assertEqual(j.tela.i, 1)

        # Minhas análises: a análise ficou salva e reabre direto nos resultados
        j.btn_inicio.click()
        self.assertEqual(self._etapa(), 0)
        self.assertEqual(len(j.tela.analises), 1)
        self._print("0_minhas_analises")
        j.tela.abrir()
        self.assertEqual(self._etapa(), 6)
        self.assertAlmostEqual(j.estado.resultado.tabelas["Resultado"].loc[0, "G1n"], G1N_FUNCIONARIOS,
                               delta=1e-4)

        # Nova análise com a configuração salva em arquivo dá o mesmo resultado
        j.btn_inicio.click()
        j.nova_analise()
        j.tela.carregar(PLANILHA_EXEMPLO)
        j.tela.usar_configuracao(pasta / "c.json")
        for _ in range(6):  # a etapa dos fatores tem uma tela por grupo (2 grupos)
            j.btn_avancar.click()
        self.assertEqual(self._etapa(), 6, self.mensagens[-3:])
        self.assertAlmostEqual(j.estado.resultado.tabelas["Resultado"].loc[0, "G1n"], G1N_FUNCIONARIOS,
                               delta=1e-4)

        # A segunda análise ganhou outro nome; renomear e apagar funcionam
        j.btn_inicio.click()
        inicio = j.tela
        self.assertEqual(sorted(a.nome for a in inicio.analises),
                         ["planilha_exemplo", "planilha_exemplo (2)"])
        self.nomes.append("Pesquisa 2026")
        inicio.renomear()
        self.assertEqual(inicio.analises[0].nome, "Pesquisa 2026")
        inicio.apagar()
        self.assertEqual(len(inicio.analises), 1)
        self.assertEqual(len(self.lixeira), 1)  # foi para a Lixeira, não apagada de vez
        self.assertFalse([m for m in self.mensagens if m[0] == "erro"], self.mensagens)

    def test_arrastar_muda_a_ordem_dos_fatores(self):
        j = self.janela
        j.nova_analise()
        j.tela.carregar(PLANILHA_EXEMPLO)
        j.btn_avancar.click()  # grupos: todos juntos
        j.btn_avancar.click()
        t = j.tela
        for nome in ("Gestão", "Comunicação", "Resultados"):
            self.nomes.append(nome)
            t.novo()
        self.assertFalse(t.btn_intervalo.isEnabled())  # nada marcado: não há o que fazer
        t.lista_fatores.model().moveRow(t.lista_fatores.rootIndex(), 2, t.lista_fatores.rootIndex(), 0)
        self.app.processEvents()
        self.assertEqual([f.nome for f in t.grupo.fatores], ["Resultados", "Gestão", "Comunicação"])
        self.assertTrue(t.lista_fatores.item(0).text().startswith("A · Resultados"))


    def test_botoes_de_marcar(self):
        """Cada botão de marcar só fica ativo quando tem o que fazer; "Marcar todas" pega só as livres."""
        j = self.janela
        j.nova_analise()
        j.tela.carregar(PLANILHA_EXEMPLO)
        j.btn_avancar.click()
        j.btn_avancar.click()
        t = j.tela
        self.nomes.append("Primeiro")
        t.novo()
        itens = t._itens_perguntas()
        total = len(itens)
        self.assertFalse(t.btn_intervalo.isEnabled())
        self.assertFalse(t.btn_desmarcar.isEnabled())
        self.assertTrue(t.btn_todas.isEnabled())
        itens[0].setCheckState(Qt.Checked)
        itens[1].setCheckState(Qt.Checked)  # vizinhas: nada entre elas
        self.assertFalse(t.btn_intervalo.isEnabled())
        self.assertTrue(t.btn_desmarcar.isEnabled())
        t.btn_desmarcar.click()
        # Primeiro fator com as 3 primeiras; o segundo pega "todas" = só as que sobraram
        for it in t._itens_perguntas()[:3]:
            it.setCheckState(Qt.Checked)
        primeiras = list(t._fator_atual().colunas)
        self.nomes.append("Resto")
        t.novo()
        t.btn_todas.click()
        self.assertFalse(t.btn_todas.isEnabled())
        resto = t._fator_atual().colunas
        self.assertEqual(len(resto), total - 3)
        self.assertFalse(set(resto) & set(primeiras))

    # --- Melhorias da auditoria de design -----------------------------------------------------

    def _ate_fatores(self):
        j = self.janela
        j.nova_analise()
        j.tela.carregar(PLANILHA_EXEMPLO)
        j.btn_avancar.click()  # grupos: todos juntos
        j.btn_avancar.click()
        return j.tela

    def test_trocar_de_aba_nao_contorna_a_caixa(self):
        """Trocar de aba com o mouse não deixa o foco (e o contorno) em "Mostrar todas as colunas"."""
        from PySide6.QtWidgets import QCheckBox, QTabWidget

        from interface.telas import resultados
        t = self._ate_fatores()
        self.nomes.append("Tudo")
        t.novo()
        t.btn_todas.click()
        for _ in range(3):
            self.janela.btn_avancar.click()
        abas = self.janela.tela.findChild(QTabWidget)
        caixa = abas.widget(3).findChild(QCheckBox)
        central = self.janela.centralWidget()
        focos = []
        original = resultados.QApplication.focusWidget
        resultados.QApplication.focusWidget = staticmethod(lambda: caixa)  # onde o Qt pôs o foco
        central.setFocus = lambda *a: focos.append("janela")
        try:
            self.janela.tela._foco_apos_aba(abas)
            self.assertEqual(focos, ["janela"])
            resultados.QApplication.focusWidget = staticmethod(lambda: abas.tabBar())  # teclado nas abas
            self.janela.tela._foco_apos_aba(abas)
            self.assertEqual(focos, ["janela"])  # quem usa o teclado continua na barra de abas
        finally:
            resultados.QApplication.focusWidget = original
            del central.setFocus

    def test_como_usar(self):
        """O botão "Como usar" existe em todas as telas e o manual vira um PDF com as imagens."""
        from interface import manual
        abertos = []
        original = manual.DialogoComoUsar.exec
        manual.DialogoComoUsar.exec = lambda dlg: abertos.append(dlg.texto.toPlainText())
        try:
            inicio = self.janela.telas[0]
            self.assertTrue(inicio.btn_como_usar.isVisible())
            inicio.btn_como_usar.click()  # só existe na tela inicial
            self.janela.nova_analise()
            self.assertFalse(inicio.btn_como_usar.isVisible())  # não aparece nas etapas
        finally:
            manual.DialogoComoUsar.exec = original
        self.assertEqual(len(abertos), 1)
        self.assertIn("Passo a passo", abertos[0])
        self.assertIn("concordância muito forte", abertos[0])  # Quadro 1 do artigo
        self.assertIn("aderência ampla", abertos[0])           # Quadro 2 do artigo
        self.assertIn("Licença Pública Geral GNU, versão 3", abertos[0])         # licença na seção Sobre
        html = manual.html_do_manual()
        for nome in ("planilha", "inicio", "abrir", "grupos", "fatores", "invertidas", "combinacao", "resultados",
                     "grafico"):
            self.assertIn(f"{nome}.png", html, f"falta a imagem {nome}.png no manual")
        # O botão entrega o PDF diagramado (feito do docx) que vem com o programa...
        pdf = Path(self.tmp.name) / "manual.pdf"
        manual.salvar_pdf(pdf)
        self.assertEqual(pdf.read_bytes(), manual.MANUAL_PDF.read_bytes())
        # ...e, se ele faltar, gera um na hora a partir do texto da janela
        reserva = Path(self.tmp.name) / "manual_gerado.pdf"
        manual._gerar_pdf(reserva)
        self.assertTrue(reserva.read_bytes().startswith(b"%PDF"))
        self.assertGreater(reserva.stat().st_size, 100_000)  # tem as imagens das telas

    def test_foco_do_teclado_aparece(self):
        """Todo tipo de botão muda de aparência ao receber o foco do Tab (comum, azul, etapa)."""
        j = self.janela
        self._ate_fatores()
        botoes = {"comum": j.btn_voltar, "azul (Novo fator)": j.tela.btn_novo, "etapa": j.btn_etapas[0],
                  "Minhas análises": j.btn_inicio}
        for nome, b in botoes.items():
            j.centralWidget().setFocus()
            self.app.processEvents()
            sem_foco = b.grab().toImage()
            b.setFocus(Qt.TabFocusReason)
            self.app.processEvents()
            self.assertNotEqual(sem_foco, b.grab().toImage(), f"foco invisível no botão {nome}")

    def test_clicar_no_texto_da_pergunta_marca(self):
        from PySide6.QtCore import QPoint
        from PySide6.QtTest import QTest
        t = self._ate_fatores()
        self.nomes.append("Gestão")
        t.novo()
        lst = t.lista_perguntas
        item = lst.item(0)
        r = lst.visualItemRect(item)
        QTest.mouseClick(lst.viewport(), Qt.LeftButton, Qt.NoModifier, QPoint(r.left() + 300, r.center().y()))
        self.assertEqual(item.checkState(), Qt.Checked)
        self.assertEqual(len(t._fator_atual().colunas), 1)
        QTest.qWait(QApplication.doubleClickInterval() + 100)  # pausa de gente, não clique duplo
        QTest.mouseClick(lst.viewport(), Qt.LeftButton, Qt.NoModifier, QPoint(r.left() + 12, r.center().y()))
        self.assertEqual(item.checkState(), Qt.Unchecked)  # na caixinha continua funcionando (sem dobrar)

    def test_tab_segue_a_ordem_da_tela(self):
        from PySide6.QtCore import QPoint
        j = self.janela
        j.nova_analise()
        j.tela.carregar(PLANILHA_EXEMPLO)
        self.app.processEvents()
        w, alturas = j.btn_inicio, []  # o último do topo; o Tab deve descer até o rodapé e voltar ao topo
        for _ in range(12):
            w = w.nextInFocusChain()
            while not (w.isVisible() and w.isEnabled() and w.focusPolicy() & Qt.TabFocus):
                w = w.nextInFocusChain()
            if w is j.btn_inicio:
                break
            alturas.append(w.mapTo(j, QPoint(0, 0)).y())
        self.assertEqual(alturas, sorted(alturas), "o Tab volta para cima no meio do caminho")
        self.assertIs(w, j.btn_inicio, "depois do rodapé o Tab volta para o topo")

    def test_um_botao_azul_por_tela(self):
        j = self.janela
        j.nova_analise()
        self.assertTrue(j.tela.btn_abrir.property("cta"))
        self.assertFalse(j.btn_avancar.property("cta"))
        j.tela.carregar(PLANILHA_EXEMPLO)
        self.assertFalse(j.tela.btn_abrir.property("cta"))
        self.assertTrue(j.btn_avancar.property("cta"))
        self.assertEqual(j.tela.btn_abrir.text(), "Abrir outra planilha")

    def test_indicador_de_etapas(self):
        j = self.janela
        self._ate_fatores()
        self.assertEqual([b.isEnabled() for b in j.btn_etapas], [True, True, False, False, False, False])
        self.assertTrue(j.btn_etapas[2].property("atual"))
        j.btn_etapas[0].click()  # volta direto para a etapa 1
        self.assertEqual(self._etapa(), 1)
        self.assertIsNotNone(j.estado.df)  # nada se perdeu

    def test_colunas_essenciais_e_todas(self):
        from interface.componentes import Tabela
        from nucleo.analise import executar
        from nucleo.leitura import abrir_planilha
        from apoio import configuracao_do_notebook
        from interface.telas.resultados import ESSENCIAIS
        tab = executar(abrir_planilha(PLANILHA_EXEMPLO), configuracao_do_notebook()).tabelas["Itens"]
        t = Tabela(tab, essenciais=ESSENCIAIS["Itens"])
        visiveis = lambda: sum(not t.view.isColumnHidden(c) for c in range(tab.shape[1]))  # noqa: E731
        self.assertEqual(visiveis(), len(ESSENCIAIS["Itens"]))
        t.todas.setChecked(True)
        self.assertEqual(visiveis(), tab.shape[1])
        tabelas = executar(abrir_planilha(PLANILHA_EXEMPLO), configuracao_do_notebook()).tabelas
        for chave, nomes in ESSENCIAIS.items():  # as colunas essenciais existem de verdade
            self.assertTrue(set(nomes) <= set(tabelas[chave].columns), chave)

    def test_clique_do_mouse_nao_deixa_contorno_de_foco(self):
        from PySide6.QtTest import QTest
        j = self.janela
        self._ate_fatores()
        self.app.processEvents()
        etapa = j.btn_etapas[1]  # "2. Grupos"
        QTest.mouseClick(etapa, Qt.LeftButton)
        self.app.processEvents()
        self.assertEqual(self._etapa(), 2)
        j.btn_avancar.click()
        self.app.processEvents()
        self.assertFalse(etapa.hasFocus())  # nada fica contornado depois de clicar com o mouse

    def test_botao_de_tema_so_em_minhas_analises(self):
        j = self.janela
        self.assertTrue(j.btn_tema.isVisible())
        j.nova_analise()
        self.assertFalse(j.btn_tema.isVisible())
        j.btn_inicio.click()
        self.assertTrue(j.btn_tema.isVisible())

    def test_trocar_tema_e_lembrar(self):
        from PySide6.QtGui import QPalette
        j = self.janela
        claro = self.app.palette().color(QPalette.Window).name()
        self.assertEqual(j.btn_tema.toolTip(), "Mudar para o tema escuro")
        j.btn_tema.click()
        self.assertEqual(self.ajustes.value("tema"), "escuro")
        self.assertNotEqual(self.app.palette().color(QPalette.Window).name(), claro)
        self.assertEqual(j.btn_tema.toolTip(), "Mudar para o tema claro")
        self._print("tema_escuro_inicio")

    def test_lixeira_indisponivel_pergunta_antes_de_apagar(self):
        from PySide6.QtCore import QFile
        j = self.janela
        j.nova_analise()
        j.tela.carregar(PLANILHA_EXEMPLO)
        j.btn_inicio.click()
        QFile.moveToTrash = staticmethod(lambda *a: False)  # Lixeira não disponível
        j.tela.apagar()
        self.assertEqual(len(j.tela.analises), 0)  # confirmou (simulado) e apagou de vez

    def test_minhas_analises_acoes_da_linha(self):
        from PySide6.QtCore import QEvent, QPointF
        from PySide6.QtGui import QMouseEvent
        from PySide6.QtTest import QTest
        from PySide6.QtWidgets import QToolButton
        j = self.janela
        for _ in range(2):  # duas análises
            j.nova_analise()
            j.tela.carregar(PLANILHA_EXEMPLO)
            j.btn_inicio.click()
        t = j.tela
        tab = t.tabela
        QTest.qWait(50)  # o Qt mostra os ícones de cada célula logo depois de criá-los
        self.assertEqual(tab.rowCount(), 2)
        acoes = lambda r: tab.cellWidget(r, 4).findChildren(QToolButton)  # noqa: E731
        self.assertEqual([b.accessibleName().split(":")[0] for b in acoes(0)],
                         ["Renomear", "Duplicar", "Baixar a análise num arquivo", "Apagar"])
        # ícones só na selecionada (linha 0) e na linha sob o mouse
        self.assertTrue(all(b.isVisibleTo(tab) for b in acoes(0)))
        self.assertFalse(any(b.isVisibleTo(tab) for b in acoes(1)))
        y = tab.visualItemRect(tab.item(1, 0)).center().y()
        QApplication.sendEvent(tab.viewport(), QMouseEvent(QEvent.MouseMove, QPointF(50, y), QPointF(50, y),
                                                           Qt.NoButton, Qt.NoButton, Qt.NoModifier))
        self.assertTrue(all(b.isVisibleTo(tab) for b in acoes(1)))
        self._print("0_minhas_analises_brmodelo")

        # Duplicar (ícone) → cópia com o nome sugerido/digitado
        self.nomes.append("Pesquisa - cópia")
        acoes(0)[1].click()
        self.assertIn("Pesquisa - cópia", [a.nome for a in t.analises])
        # Renomear (F2)
        tab.setFocus()
        tab.selectRow(0)
        self.nomes.append("Renomeada com F2")
        QTest.keyClick(tab, Qt.Key_F2)
        self.assertIn("Renomeada com F2", [a.nome for a in t.analises])
        # Baixar (ícone) e Importar
        arquivo = Path(self.tmp.name) / "enviada"
        self.destino_salvar = str(arquivo)  # sem extensão: o programa completa com .certeza
        acoes(0)[2].click()
        self.assertTrue(arquivo.with_suffix(".certeza").exists())
        antes = len(t.analises)
        t.importar(arquivo.with_suffix(".certeza"))
        self.assertEqual(len(t.analises), antes + 1)
        self.assertIn("importada", self.mensagens[-1][1])
        # Abrir com Enter e com clique duplo
        tab.selectRow(0)
        QTest.keyClick(tab, Qt.Key_Return)
        self.assertEqual(self._etapa(), 2)  # análise sem fatores ainda: abre na etapa de grupos
        j.btn_inicio.click()
        QTest.qWait(50)  # espera a lista ser desenhada de novo
        vp = j.tela.tabela.viewport()
        ponto = QPointF(j.tela.tabela.visualItemRect(j.tela.tabela.item(0, 0)).center())
        for tipo in (QEvent.MouseButtonPress, QEvent.MouseButtonRelease, QEvent.MouseButtonDblClick,
                     QEvent.MouseButtonRelease):  # clique duplo na sequência que o Windows envia
            QApplication.sendEvent(vp, QMouseEvent(tipo, ponto, vp.mapToGlobal(ponto), Qt.LeftButton,
                                                   Qt.NoButton if tipo == QEvent.MouseButtonRelease
                                                   else Qt.LeftButton, Qt.NoModifier))
        self.assertEqual(self._etapa(), 2)

    def test_erro_inesperado_vira_mensagem(self):
        import sys
        try:
            raise RuntimeError("falha interna simulada")
        except RuntimeError:
            sys.excepthook(*sys.exc_info())
        self.app.processEvents()  # a mensagem aparece logo depois do erro
        self.assertEqual(self.mensagens[-1][0], "erro")
        self.assertIn("continua aberto", self.mensagens[-1][1])
        self.assertNotIn("RuntimeError", self.mensagens[-1][1])

    def test_erro_com_pilha_esgotada_nao_derruba(self):
        """Caso do Windows: erro de recursão em que nem montar o relatório do erro funciona."""
        import sys
        import traceback
        original = traceback.format_exception

        def falha(*a, **k):
            raise RecursionError("pilha esgotada")
        traceback.format_exception = falha
        try:
            try:
                raise RecursionError("Stack overflow")
            except RecursionError:
                sys.excepthook(*sys.exc_info())  # não pode lançar nada
        finally:
            traceback.format_exception = original
        self.app.processEvents()
        self.assertEqual(self.mensagens[-1][0], "erro")


if __name__ == "__main__":
    unittest.main()
