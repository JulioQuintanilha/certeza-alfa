"""Biblioteca de análises: criar, salvar, reabrir, renomear e apagar."""

import tempfile
import unittest
from pathlib import Path

from apoio import G1N_FUNCIONARIOS, PLANILHA_EXEMPLO, configuracao_do_notebook

from nucleo import biblioteca
from nucleo.analise import executar
from nucleo.erros import ErroUsuario


class TestBiblioteca(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.raiz = Path(self.tmp.name) / "Certeza & Alfa"

    def tearDown(self):
        self.tmp.cleanup()

    def test_criar_salvar_e_reabrir(self):
        a = biblioteca.criar(self.raiz, PLANILHA_EXEMPLO)
        self.assertEqual(a.nome, "planilha_exemplo")
        self.assertEqual(a.planilha.name, "planilha.xlsx")
        df, config, avisos = biblioteca.abrir(a)
        self.assertIsNone(config)  # ainda sem configuração

        biblioteca.salvar(a, configuracao_do_notebook(), df)
        [reaberta] = biblioteca.listar(self.raiz)
        df2, config2, avisos = biblioteca.abrir(reaberta)
        self.assertEqual(config2, configuracao_do_notebook())
        self.assertEqual(avisos, [])
        g1n = executar(df2, config2).tabelas["Resultado"].loc[0, "G1n"]
        self.assertAlmostEqual(g1n, G1N_FUNCIONARIOS, delta=1e-4)

    def test_nomes_repetidos_e_renomear(self):
        a = biblioteca.criar(self.raiz, PLANILHA_EXEMPLO)
        b = biblioteca.criar(self.raiz, PLANILHA_EXEMPLO)
        self.assertEqual(b.nome, "planilha_exemplo (2)")
        with self.assertRaises(ErroUsuario):
            biblioteca.renomear(b, "PLANILHA_EXEMPLO")
        biblioteca.renomear(b, "Pesquisa 2026")
        self.assertEqual({x.nome for x in biblioteca.listar(self.raiz)},
                         {a.nome, "Pesquisa 2026"})

    def test_apagar(self):
        a = biblioteca.criar(self.raiz, PLANILHA_EXEMPLO)
        biblioteca.apagar(a)
        self.assertEqual(biblioteca.listar(self.raiz), [])

    def test_duplicar(self):
        a = biblioteca.criar(self.raiz, PLANILHA_EXEMPLO)
        df, _, _ = biblioteca.abrir(a)
        biblioteca.salvar(a, configuracao_do_notebook(), df)
        self.assertEqual(biblioteca.nome_da_copia(a), "planilha_exemplo (cópia)")
        copia = biblioteca.duplicar(a, biblioteca.nome_da_copia(a))
        self.assertEqual(biblioteca.nome_da_copia(a), "planilha_exemplo (cópia) (2)")
        _, config, _ = biblioteca.abrir(copia)
        self.assertEqual(config, configuracao_do_notebook())  # leva as escolhas junto
        with self.assertRaises(ErroUsuario):
            biblioteca.duplicar(a, "PLANILHA_EXEMPLO")  # nome repetido

    def test_baixar_e_importar(self):
        a = biblioteca.criar(self.raiz, PLANILHA_EXEMPLO)
        df, _, _ = biblioteca.abrir(a)
        biblioteca.salvar(a, configuracao_do_notebook(), df)
        arquivo = Path(self.tmp.name) / "pesquisa.certeza"
        biblioteca.exportar(a, arquivo)
        outra_raiz = Path(self.tmp.name) / "outro computador"
        importada = biblioteca.importar(outra_raiz, arquivo)
        self.assertEqual(importada.nome, "planilha_exemplo")
        df2, config, _ = biblioteca.abrir(importada)
        self.assertEqual(config, configuracao_do_notebook())
        g1n = executar(df2, config).tabelas["Resultado"].loc[0, "G1n"]
        self.assertAlmostEqual(g1n, G1N_FUNCIONARIOS, delta=1e-4)
        # importar de novo na mesma biblioteca não sobrescreve: ganha outro nome
        self.assertEqual(biblioteca.importar(outra_raiz, arquivo).nome, "planilha_exemplo (2)")

    def test_importar_arquivo_invalido(self):
        import zipfile
        pasta = Path(self.tmp.name)
        (pasta / "texto.certeza").write_text("não sou zip", encoding="utf-8")
        with zipfile.ZipFile(pasta / "malicioso.certeza", "w") as z:  # tenta gravar fora da pasta
            z.writestr("sobre.json", '{"nome": "x"}')
            z.writestr("planilha.xlsx", "x")
            z.writestr("../../fora.txt", "x")
        with zipfile.ZipFile(pasta / "danificado.certeza", "w") as z:  # planilha que não abre
            z.writestr("sobre.json", '{"nome": "x"}')
            z.writestr("planilha.xlsx", "isto não é excel")
        for nome in ("texto.certeza", "malicioso.certeza", "danificado.certeza", "nao_existe.certeza"):
            with self.assertRaises(ErroUsuario, msg=nome):
                biblioteca.importar(self.raiz, pasta / nome)
        self.assertFalse((pasta / "fora.txt").exists())
        self.assertEqual(biblioteca.listar(self.raiz), [])  # nada pela metade ficou na biblioteca

    def test_pastas_estranhas_sao_ignoradas(self):
        biblioteca.criar(self.raiz, PLANILHA_EXEMPLO)
        (self.raiz / "outra coisa").mkdir()
        (self.raiz / "quebrada").mkdir()
        (self.raiz / "quebrada" / "sobre.json").write_text("{", encoding="utf-8")
        self.assertEqual(len(biblioteca.listar(self.raiz)), 1)
        self.assertEqual(biblioteca.listar(self.raiz / "nao_existe"), [])

    def test_nome_de_pasta_valido_no_windows(self):
        # Testa a função direto: no Windows nenhum arquivo pode ter esses símbolos no nome
        # (um arquivo "pesquisa: fase 1.xlsx" nem pode ser criado lá).
        self.assertEqual(biblioteca._nome_de_pasta('pesquisa: fase 1 / "final"?'), "pesquisa fase 1 final")
        self.assertEqual(biblioteca._nome_de_pasta("..."), "Análise")
        self.assertLessEqual(len(biblioteca._nome_de_pasta("x" * 300)), 80)


if __name__ == "__main__":
    unittest.main()
