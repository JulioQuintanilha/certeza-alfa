"""Contraste das cores dos dois temas (WCAG 2.2)."""

import unittest

try:
    from interface.estilo import ESCALA, PARES_CONTRASTE, TEMAS, contraste, folha_de_estilo
except ImportError:  # pragma: no cover - PySide6 não instalado
    TEMAS = None


@unittest.skipIf(TEMAS is None, "PySide6 não instalado")
class TestEstilo(unittest.TestCase):

    def test_contraste_dos_dois_temas(self):
        for nome, cores in TEMAS.items():
            for frente, fundo, minimo in PARES_CONTRASTE:
                with self.subTest(tema=nome, par=f"{frente} / {fundo}"):
                    self.assertGreaterEqual(contraste(cores[frente], cores[fundo]), minimo)

    def test_temas_tem_as_mesmas_cores(self):
        self.assertEqual(set(TEMAS["claro"]), set(TEMAS["escuro"]))

    def test_corpo_do_texto_tem_16px(self):
        self.assertGreaterEqual(ESCALA["corpo"], 12)  # 12 pt = 16 px em tela de 96 dpi
        self.assertEqual(len(ESCALA), 4)  # no máximo 4 tamanhos de fonte
        self.assertIn("font-size: 12pt", folha_de_estilo("claro"))


if __name__ == "__main__":
    unittest.main()
