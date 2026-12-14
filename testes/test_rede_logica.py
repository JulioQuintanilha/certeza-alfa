"""Rede OR/AND: mesma regra do notebook e leitura segura da expressão."""

import math
import unittest

import apoio  # noqa: F401

from nucleo.configuracao import REDES_ARTIGO
from nucleo.erros import ErroUsuario
from nucleo.rede_logica import analisar, avalia_rede, fatores_usados


def avalia_rede_notebook(expr, fatores):
    """Cópia literal da função do notebook (célula 10), usada só como referência no teste."""
    OR = lambda *xs: (max(x[0] for x in xs), max(x[1] for x in xs))  # noqa: E731
    AND = lambda *xs: (min(x[0] for x in xs), min(x[1] for x in xs))  # noqa: E731
    ns = {"OR": OR, "AND": AND, "__builtins__": {}}
    ns.update({chr(65 + i): par for i, par in enumerate(fatores)})
    return eval(expr, ns)


PARES = [(0.61, 0.30), (0.42, 0.55), (0.90, 0.05), (0.33, 0.33), (0.70, 0.20), (0.15, 0.80)]


class TestRede(unittest.TestCase):

    def test_redes_do_artigo_iguais_ao_notebook(self):
        for n, expr in REDES_ARTIGO.items():
            self.assertEqual(avalia_rede(expr, PARES[:n]), avalia_rede_notebook(expr, PARES[:n]), expr)

    def test_outras_redes_iguais_ao_notebook(self):
        for expr in ["OR(A,B,C,D)", "AND(A,B,C)", "OR(AND(A,B),AND(C,D),E)", "AND(A)", "B"]:
            self.assertEqual(avalia_rede(expr, PARES), avalia_rede_notebook(expr, PARES), expr)

    def test_minusculas_e_espacos(self):
        self.assertEqual(avalia_rede(" and( or(a, b) , c ) ", PARES[:3]),
                         avalia_rede("AND(OR(A,B),C)", PARES[:3]))

    def test_erros_viram_mensagem(self):
        casos = ["", "AND(A,B", "AND(A,,B)", "AND()", "AND A,B", "A,B", "AND(A,E)", "AND(A;B)",
                 "XOR(A,B)", "AND(A,B))", "__import__('os')", "AB"]
        for expr in casos:
            with self.assertRaises(ErroUsuario, msg=expr) as ctx:
                analisar(expr, 4)
            self.assertTrue(str(ctx.exception).endswith("."), expr)

    def test_letra_fora_do_intervalo(self):
        with self.assertRaises(ErroUsuario) as ctx:
            analisar("AND(A,E)", 4)
        self.assertIn("de A até D", str(ctx.exception))

    def test_fatores_usados(self):
        self.assertEqual(fatores_usados(analisar("AND(OR(A,B),D)", 4)), {0, 1, 3})

    def test_fator_sem_valor(self):
        r = avalia_rede("AND(A,B)", [(0.5, 0.2), (math.nan, math.nan)])
        self.assertTrue(math.isnan(r[0]) and math.isnan(r[1]))


if __name__ == "__main__":
    unittest.main()
