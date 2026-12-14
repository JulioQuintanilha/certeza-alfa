"""Cálculos de grau de certeza, alfa e acréscimos aprovados (frequências, G1/G2 por item)."""

import math
import unittest

import numpy as np
import pandas as pd

import apoio  # noqa: F401

from nucleo.alfa import alfa_cronbach, analisa_alfa
from nucleo.analise import executar
from nucleo.configuracao import Configuracao, Fator, Grupo
from nucleo.grau_certeza import grau_concordancia
from nucleo.interpretacao import (frase_g1n, frase_g2n, interpreta_alfa, interpreta_g1n,
                                  interpreta_g2n, interpreta_gc)


class TestAlfa(unittest.TestCase):

    def test_alfa_formula(self):
        """Exemplo pequeno conferido à mão: k=3 → α = 3/2 · (1 − Σvar / var(soma))."""
        x = pd.DataFrame({"a": [1, 2, 3, 4, 5], "b": [2, 2, 3, 4, 4], "c": [1, 3, 3, 5, 5]})
        var_itens = 2.5 + 1.0 + 2.8
        var_soma = pd.Series([4, 7, 9, 13, 14]).var(ddof=1)
        esperado = 1.5 * (1 - var_itens / var_soma)
        self.assertAlmostEqual(alfa_cronbach(x), esperado)

    def test_alfa_indefinido(self):
        self.assertTrue(math.isnan(alfa_cronbach(pd.DataFrame({"a": [1, 2, 3]}))))
        self.assertTrue(math.isnan(alfa_cronbach(pd.DataFrame({"a": [3, 3], "b": [3, 3]}))))

    def test_casos_completos_e_avisos(self):
        x = pd.DataFrame({("A", "p1"): [1, 2, 3, np.nan], ("B", "p2"): [2, 2, 4, 5], ("C", "p3"): [3, 3, 3, 3]})
        resumo, itens = analisa_alfa(x, "G", "F")
        self.assertEqual(resumo["n (completos)"], 3)
        self.assertIn("amostra pequena (n<30)", resumo["Avisos"])
        self.assertIn("1 item(ns) sem variância", resumo["Avisos"])
        self.assertEqual(itens[2]["Sinal"], "sem variância")

    def test_faixas_george_mallery(self):
        casos = {0.95: "excelente", 0.9: "excelente", 0.85: "bom", 0.75: "aceitável",
                 0.65: "questionável", 0.55: "pobre", 0.3: "inaceitável", math.nan: "indefinido"}
        for a, t in casos.items():
            self.assertEqual(interpreta_alfa(a), t)


class TestFrases(unittest.TestCase):

    def test_frases_seguem_as_faixas_oficiais(self):
        for v in np.linspace(0, 1, 201):
            self.assertTrue(frase_g1n(v))
            self.assertTrue(frase_g2n(v))
        self.assertEqual(frase_g1n(0.95), "Os respondentes concordam amplamente com as afirmações.")
        self.assertEqual(frase_g1n(0.6059), "As opiniões dos respondentes estão divididas.")
        self.assertEqual(frase_g2n(0.4692), "As respostas são consistentes.")
        self.assertEqual(interpreta_g1n(0.7), "aderência substancial")   # limite inclusivo
        self.assertEqual(interpreta_g2n(0.0999), "dados que são ignorados")

    def test_sem_valor(self):
        self.assertEqual(frase_g1n(math.nan), "Não foi possível calcular o resultado deste grupo.")


class TestAcrescimos(unittest.TestCase):

    def setUp(self):
        self.df = pd.DataFrame({
            "Vínculo": ["S", "S", "S", "S", "G"],
            "P1 [um]": [5, 4, 3, 1, 5],
            "P2 [dois]": [4, 4, np.nan, 2, 5],
            "P3 [três]": [1, 2, 2, 5, 1],
        })

    def _executa(self, **kw):
        config = Configuracao(coluna_grupo=0, grupos=[Grupo("Funcionários", "S", [
            Fator("F1", [1, 2]), Fator("F2", [3])])], **kw)
        return executar(self.df, config)

    def test_frequencias_e_graus_por_item(self):
        itens = self._executa().tabelas["Itens"]
        p1 = itens.iloc[0]
        self.assertEqual((p1["DT"], p1["D"], p1["I"], p1["C"], p1["CT"], p1["QT"]), (1, 0, 1, 1, 1, 4))
        self.assertAlmostEqual(sum(p1[f"{r} (%)"] for r in ["DT", "D", "I", "C", "CT"]), 100)
        self.assertAlmostEqual(p1["DT (%)"], 25)
        self.assertAlmostEqual(p1["μ1 (crença)"], 2.5 / 4)   # C + CT + I/2
        self.assertAlmostEqual(p1["μ2 (descrença)"], 1.5 / 4)
        self.assertAlmostEqual(p1["G1 (certeza)"], 0.25)
        self.assertAlmostEqual(p1["G2 (contradição)"], 0.0)
        self.assertEqual(itens.iloc[1]["QT"], 3)  # uma resposta em branco

    def test_invertida(self):
        itens = self._executa(invertidas=[3]).tabelas["Itens"]
        p3 = itens.iloc[2]
        self.assertTrue(p3["Proposição"].endswith("(invertida)"))
        self.assertEqual((p3["DT"], p3["CT"]), (1, 1))  # 6 − x: [5, 4, 4, 1]

    def test_avisos_de_branco_e_amostra(self):
        avisos = " ".join(self._executa().avisos)
        self.assertIn("1 resposta(s) em branco", avisos)
        self.assertIn("menos de 30", avisos)

    def test_modos_de_combinar(self):
        for modo, rede in [("todos", "AND(A,B)"), ("basta_um", "OR(A,B)"), ("artigo", "AND(A,B)")]:
            r = self._executa(modo_rede=modo).tabelas["Resultado"].iloc[0]
            self.assertEqual(r["Rede"], rede)



class TestGrauConcordancia(unittest.TestCase):

    def test_limite_de_faixa(self):
        """GCp exatamente no limite fica na faixa de cima (Quadro 1: ≥ 90 é muito forte)."""
        self.assertEqual(grau_concordancia(9, 1), 90)
        self.assertEqual(interpreta_gc(grau_concordancia(9, 1)), "concordância muito forte")
        self.assertEqual(interpreta_gc(grau_concordancia(18, 2)), "concordância muito forte")
        self.assertEqual(interpreta_gc(grau_concordancia(8, 2)), "concordância substancial")

    def test_sem_discordantes_ou_sem_respostas(self):
        self.assertAlmostEqual(grau_concordancia(10, 0), 100, places=4)
        self.assertEqual(grau_concordancia(0, 5), 0)
        self.assertAlmostEqual(grau_concordancia(0, 0), 50)


if __name__ == "__main__":
    unittest.main()
