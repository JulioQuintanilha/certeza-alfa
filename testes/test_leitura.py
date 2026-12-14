"""Leitura de planilhas e conversão das respostas."""

import math
import tempfile
import unittest
from pathlib import Path

import pandas as pd

from apoio import PLANILHA_EXEMPLO

from nucleo.erros import ErroUsuario
from nucleo.leitura import (abrir_planilha, analisar_planilha, colunas_para_grupos, converter_coluna,
                            converter_valor, rotulo_item)


class TestConversao(unittest.TestCase):

    def test_numeros(self):
        self.assertEqual(converter_valor(4), (4.0, "numero"))
        self.assertEqual(converter_valor(5.0), (5.0, "numero"))
        self.assertEqual(converter_valor("3"), (3.0, "numero"))
        self.assertEqual(converter_valor("2,0"), (2.0, "numero"))

    def test_textos(self):
        casos = {"Concordo totalmente": 5, "  concordo   TOTALMENTE ": 5, "Discordo": 2,
                 "Nem concordo nem discordo": 3, "Péssimo": 1, "pessimo": 1, "Muito positivo": 5,
                 "Neutro": 3, "4 - Concordo parcialmente": 4, "1 - Muito negativo": 1, "Bom": 4}
        for texto, esperado in casos.items():
            self.assertEqual(converter_valor(texto), (float(esperado), "texto"), texto)

    def test_vazios(self):
        for v in [None, math.nan, "", "   "]:
            n, tipo = converter_valor(v)
            self.assertTrue(math.isnan(n))
            self.assertEqual(tipo, "vazio")

    def test_fora_da_escala_vira_vazio(self):
        for v in [0, 6, 3.5, "7", -1]:
            n, tipo = converter_valor(v)
            self.assertTrue(math.isnan(n), v)
            self.assertEqual(tipo, "fora", v)

    def test_texto_desconhecido(self):
        n, tipo = converter_valor("Talvez")
        self.assertTrue(math.isnan(n))
        self.assertEqual(tipo, "desconhecido")

    def test_converter_coluna_registra_o_que_fez(self):
        conv = converter_coluna(pd.Series(["Concordo", 5, None, "Talvez", 9, "Talvez"]))
        self.assertEqual(conv.textos_convertidos, {"Concordo": 4})
        self.assertEqual(conv.desconhecidos, {"Talvez": 2})
        self.assertEqual(conv.fora_da_escala, {"9": 1})
        self.assertEqual(conv.vazios, 1)
        self.assertEqual(conv.validos, 2)


class TestPlanilha(unittest.TestCase):

    def test_rotulo_item(self):
        self.assertEqual(rotulo_item("Para cada frase...\n5 - Concordo totalmente [Texto da pergunta]"),
                         "Texto da pergunta")
        self.assertEqual(rotulo_item("Gênero"), "Gênero")

    def test_planilha_exemplo(self):
        df = abrir_planilha(PLANILHA_EXEMPLO)
        info = analisar_planilha(df)
        self.assertEqual(len(df), 60)
        self.assertEqual(len(info.perguntas), 63)  # colunas I a BS
        self.assertEqual(info.perguntas[0].letra, "I")
        self.assertEqual(info.perguntas[-1].letra, "BS")
        grupos = colunas_para_grupos(df)
        self.assertEqual(grupos[0][0], 5)  # coluna F, "Qual seu vínculo?"
        self.assertEqual(grupos[0][2], {"Funcionário(a)": 50,
                                        "Supervisor(a)": 10})

    def test_csv_ponto_e_virgula_latin1(self):
        with tempfile.TemporaryDirectory() as tmp:
            caminho = Path(tmp) / "respostas.csv"
            caminho.write_bytes("Vínculo;Pergunta [Gestão]\nServidor;Concordo\nGestor;Discordo\n"
                                .encode("cp1252"))
            df = abrir_planilha(caminho)
            self.assertEqual(list(df.columns), ["Vínculo", "Pergunta [Gestão]"])
            info = analisar_planilha(df)
            self.assertEqual(info.textos_convertidos, {"Concordo": 4, "Discordo": 2})

    def test_csv_google_forms(self):
        with tempfile.TemporaryDirectory() as tmp:
            caminho = Path(tmp) / "respostas.csv"
            caminho.write_text('"Carimbo","Q [A]","Q [B]"\n"2026/09/23 14:45:35","Concordo totalmente","Neutro"\n',
                               encoding="utf-8")
            df = abrir_planilha(caminho)
            self.assertEqual(len(analisar_planilha(df).perguntas), 2)

    def test_arquivos_com_problema(self):
        with tempfile.TemporaryDirectory() as tmp:
            pasta = Path(tmp)
            (pasta / "vazio.csv").write_text("", encoding="utf-8")
            (pasta / "falso.xlsx").write_text("isto não é excel", encoding="utf-8")
            (pasta / "texto.txt").write_text("oi", encoding="utf-8")
            (pasta / "antigo.xls").write_text("oi", encoding="utf-8")
            for nome in ["vazio.csv", "falso.xlsx", "texto.txt", "antigo.xls", "nao_existe.xlsx"]:
                with self.assertRaises(ErroUsuario, msg=nome):
                    abrir_planilha(pasta / nome)

    def test_planilha_sem_perguntas(self):
        with self.assertRaises(ErroUsuario):
            analisar_planilha(pd.DataFrame({"Nome": ["Ana", "Rui"], "Idade": [30, 40]}))


if __name__ == "__main__":
    unittest.main()
