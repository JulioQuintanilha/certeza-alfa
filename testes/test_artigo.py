"""Reproduz os exemplos resolvidos do artigo (Sanches, Meireles e De Sordi, 2011)."""

import unittest

from apoio import TOLERANCIA, planilha_de_contagens

from nucleo.analise import executar
from nucleo.configuracao import REDES_ARTIGO, Configuracao, Grupo
from nucleo.grau_certeza import contagens, disc_conc, grau_concordancia, graus, mediana_categoria
from nucleo.interpretacao import interpreta_g1n, interpreta_g2n, interpreta_gc
from nucleo.rede_logica import avalia_rede

# Tabela 2 / Figura 4 do artigo: contagens DT, D, I, C, CT por proposição (3 fatores)
TABELA_2 = {
    "Foco": [[0, 2, 18, 30, 10], [3, 21, 23, 10, 3], [27, 11, 11, 6, 5], [25, 3, 10, 10, 12]],
    "Flexibilidade": [[5, 18, 15, 10, 12], [21, 10, 7, 11, 11], [3, 6, 20, 18, 13], [11, 3, 8, 13, 25]],
    "Positividade": [[7, 8, 6, 11, 28], [4, 7, 3, 19, 27], [5, 7, 8, 23, 17], [21, 4, 13, 12, 10],
                     [15, 13, 6, 14, 12]],
}

# Tabela 1 do artigo: (DT, D, I, C, CT), mediana, Dp, Cp, GCp
TABELA_1 = [
    ((0, 2, 21, 65, 10), "C", 12.5, 85.5, 87.2),
    ((7, 45, 33, 10, 3), "D", 68.5, 29.5, 30.1),
    ((58, 11, 20, 6, 3), "DT", 79.0, 19.0, 19.4),
    ((0, 3, 60, 20, 15), "I", 33.0, 65.0, 66.3),
    ((0, 1, 43, 45, 9), "C", 22.5, 75.5, 77.0),
    ((11, 18, 35, 29, 5), "I", 46.5, 51.5, 52.6),
    ((1, 6, 33, 32, 26), "C", 23.5, 74.5, 76.0),
    ((32, 23, 11, 19, 13), "D", 60.5, 37.5, 38.3),
]


class TestExemploArtigo(unittest.TestCase):

    def _pares_tabela2(self):
        pares = []
        for linhas in TABELA_2.values():
            tot = {k: sum(l[k - 1] for l in linhas) for k in range(1, 6)}
            d, c = disc_conc(tot)
            n = sum(tot.values())
            pares.append((c / n, d / n))
        return pares

    def test_tabela2_rede_e_graus(self):
        """G1 = 0,2117; G2 = −0,0617; G1n = 0,6059; G2n = 0,4692 (Figura 5 e equações 8 e 9)."""
        mu1r, mu2r = avalia_rede(REDES_ARTIGO[3], self._pares_tabela2())
        g1, g2, g1n, g2n = graus(mu1r, mu2r)
        self.assertAlmostEqual(mu1r, 0.5750, delta=TOLERANCIA)
        self.assertAlmostEqual(mu2r, 0.3633, delta=TOLERANCIA)
        self.assertAlmostEqual(g1, 0.2117, delta=TOLERANCIA)
        self.assertAlmostEqual(g2, -0.0617, delta=TOLERANCIA)
        self.assertAlmostEqual(g1n, 0.6059, delta=TOLERANCIA)
        self.assertAlmostEqual(g2n, 0.4692, delta=TOLERANCIA)
        self.assertEqual(interpreta_g1n(g1n), "aderência moderada")
        self.assertEqual(interpreta_g2n(g2n), "dados consistentes")

    def test_tabela2_pelo_caminho_completo(self):
        """O mesmo exemplo, partindo de respostas individuais e passando pela análise inteira."""
        df, fatores = planilha_de_contagens(TABELA_2)
        config = Configuracao(grupos=[Grupo("Supervisores", None, fatores)], modo_rede="artigo")
        r = executar(df, config).tabelas["Resultado"].iloc[0]
        self.assertEqual(r["Rede"], "AND(OR(A,B),C)")
        self.assertAlmostEqual(r["G1 (certeza)"], 0.2117, delta=TOLERANCIA)
        self.assertAlmostEqual(r["G2 (contradição)"], -0.0617, delta=TOLERANCIA)
        self.assertAlmostEqual(r["G1n"], 0.6059, delta=TOLERANCIA)
        self.assertAlmostEqual(r["G2n"], 0.4692, delta=TOLERANCIA)
        self.assertEqual(r["Aderência"], "aderência moderada")
        self.assertEqual(r["Qualidade dos dados"], "dados consistentes")

    def test_tabela1_proposicoes(self):
        """Mediana, Dp, Cp e GCp de cada proposição da Tabela 1."""
        for cont, mediana, dp, cp, gcp in TABELA_1:
            c = dict(zip(range(1, 6), cont))
            d_calc, c_calc = disc_conc(c)
            self.assertEqual(mediana_categoria(c), mediana)
            self.assertAlmostEqual(d_calc, dp)
            self.assertAlmostEqual(c_calc, cp)
            self.assertAlmostEqual(round(grau_concordancia(c_calc, d_calc), 1), gcp)

    def test_tabela1_fator(self):
        """Df = 346, Cf = 438, μ1 = 0,5587, μ2 = 0,4413."""
        tot = {k: sum(linha[0][k - 1] for linha in TABELA_1) for k in range(1, 6)}
        d, c = disc_conc(tot)
        n = sum(tot.values())
        self.assertAlmostEqual(d, 346)
        self.assertAlmostEqual(c, 438)
        self.assertAlmostEqual(c / n, 0.5587, delta=TOLERANCIA)
        self.assertAlmostEqual(d / n, 0.4413, delta=TOLERANCIA)

    def test_interpretacao_quadro1(self):
        """Exemplos citados no texto: 87,2 → substancial; 19,4 → discordância substancial."""
        self.assertEqual(interpreta_gc(87.2), "concordância substancial")
        self.assertEqual(interpreta_gc(19.4), "discordância substancial")

    def test_contagens(self):
        import pandas as pd
        self.assertEqual(contagens(pd.Series([1, 1, 3, 5, None])), {1: 2, 2: 0, 3: 1, 4: 0, 5: 1})


if __name__ == "__main__":
    unittest.main()
