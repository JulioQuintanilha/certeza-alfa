"""Compara o programa com o notebook original na planilha de exemplo.

A referência (testes/dados/referencia_notebook.json) foi gerada rodando o próprio notebook
com testes/gerar_referencia.py. Todo número precisa bater com diferença máxima de 0,0001 e
todo texto precisa ser idêntico.
"""

import math
import unittest

from apoio import PLANILHA_EXEMPLO, TOLERANCIA, configuracao_do_notebook, referencia_notebook

from nucleo.analise import (ABA_ALFA, ABA_ALFA_ITENS, ABA_FATORES, ABA_ITENS, ABA_PROPOSICOES,
                            ABA_RESULTADO, executar)
from nucleo.grau_certeza import grau_concordancia
from nucleo.interpretacao import interpreta_gc
from nucleo.leitura import abrir_planilha

# tabela do notebook → aba do programa
CORRESPONDENCIA = {
    "tab_resultado": ABA_RESULTADO,
    "tab_fatores": ABA_FATORES,
    "tab_itens": ABA_ITENS,
    "tab_alfa": ABA_ALFA,
    "tab_alfa_itens": ABA_ALFA_ITENS,
    "tab_cruzada": ABA_PROPOSICOES,
}


# A coluna "Leitura" usa agora a nomenclatura do Quadro 1 do artigo; a decisão (os 4 casos)
# continua a do notebook. Aqui cada texto vira o caso que ele representa.
CASO_LEITURA_NOTEBOOK = {
    "ok": "coerente",
    "concordam, mas o item destoa do fator: revisar item/fator": "destoa",
    "discordância real: ponto de melhoria na gestão": "melhoria",
    "discordância e item desalinhado: revisar redação": "redacao",
    "sem variância (todos responderam igual)": "sem variancia",
}


def _caso_leitura(texto):
    for fim, caso in (("item coerente com o fator", "coerente"), ("revisar item ou fator", "destoa"),
                      (": ponto de melhoria", "melhoria"), ("revisar redação", "redacao"),
                      ("sem variância (todos responderam igual)", "sem variancia")):
        if texto.endswith(fim):
            return caso
    return texto


# Colunas do grau de concordância e as contagens (concordantes, discordantes) de onde saem.
COLUNAS_GC = {"GCp": ("Cp", "Dp"), "Interpretação GCp": ("Cp", "Dp"),
              "GCf": ("Cf", "Df"), "Interpretação GCf": ("Cf", "Df")}


def _gc_exato(linha_ref, coluna):
    c, d = COLUNAS_GC[coluna]
    if c not in linha_ref or d not in linha_ref:
        return None
    return grau_concordancia(linha_ref[c], linha_ref[d])


def _vazio(v):
    return v is None or (isinstance(v, float) and math.isnan(v))


class TestComparacaoNotebook(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        df = abrir_planilha(PLANILHA_EXEMPLO)
        cls.resultado = executar(df, configuracao_do_notebook())
        cls.referencia = referencia_notebook()
        cls.maior_diferenca = 0.0
        cls.valores_comparados = 0
        cls.gc_corrigidos = 0

    def _compara(self, nome_nb):
        ref = self.referencia[nome_nb]
        tab = self.resultado.tabelas[CORRESPONDENCIA[nome_nb]].to_dict("records")
        self.assertEqual(len(tab), len(ref), f"{nome_nb}: número de linhas diferente")
        for i, (linha_ref, linha) in enumerate(zip(ref, tab)):
            for coluna, esperado in linha_ref.items():
                self.assertIn(coluna, linha, f"{nome_nb}: falta a coluna '{coluna}'")
                obtido = linha[coluna]
                onde = f"{nome_nb}, linha {i + 1}, coluna '{coluna}'"
                if coluna in COLUNAS_GC and _gc_exato(linha_ref, coluna) is not None:
                    # O notebook somava o EPS sempre, o que puxava para baixo um GC exatamente no
                    # limite de faixa (90, 80...) ou no meio do arredondamento (72,75 → 72,7).
                    # O programa corrige isso; aqui o esperado é refeito com as contagens da
                    # referência, e a diferença para o notebook só pode aparecer nesses limites.
                    gc = _gc_exato(linha_ref, coluna)
                    if coluna.startswith("Interpretação"):
                        self.assertEqual(obtido, interpreta_gc(gc), onde)
                    else:
                        self.assertLessEqual(abs(float(obtido) - round(gc, 1)), TOLERANCIA, onde)
                        self.assertLessEqual(abs(float(obtido) - float(esperado)), 0.1 + TOLERANCIA, onde)
                    if obtido != esperado:
                        type(self).gc_corrigidos += 1
                elif _vazio(esperado):
                    self.assertTrue(_vazio(obtido), f"{onde}: esperado vazio, veio {obtido!r}")
                elif isinstance(esperado, (int, float)) and not isinstance(esperado, bool):
                    dif = abs(float(obtido) - float(esperado))
                    type(self).maior_diferenca = max(self.maior_diferenca, dif)
                    self.assertLessEqual(dif, TOLERANCIA, f"{onde}: {obtido} ≠ {esperado}")
                elif coluna == "Leitura":
                    self.assertEqual(_caso_leitura(obtido), CASO_LEITURA_NOTEBOOK[esperado], onde)
                    self.assertTrue(obtido.startswith(linha["Interpretação GCp"]) or
                                    obtido.startswith("sem variância"), onde)
                else:
                    self.assertEqual(obtido, esperado, onde)
                type(self).valores_comparados += 1

    def test_resultado_por_grupo(self):
        self._compara("tab_resultado")

    def test_fatores(self):
        self._compara("tab_fatores")

    def test_itens(self):
        self._compara("tab_itens")

    def test_alfa_por_fator(self):
        self._compara("tab_alfa")

    def test_alfa_por_item(self):
        self._compara("tab_alfa_itens")

    def test_proposicoes(self):
        self._compara("tab_cruzada")

    @classmethod
    def tearDownClass(cls):
        print(f"\n  [comparação com o notebook] {cls.valores_comparados} valores comparados; "
              f"maior diferença numérica = {cls.maior_diferenca:.2e}; "
              f"{cls.gc_corrigidos} valor(es) de GC corrigido(s) no limite de faixa ou de arredondamento")


if __name__ == "__main__":
    unittest.main()
