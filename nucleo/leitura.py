"""Leitura da planilha de respostas e conversão das respostas para números de 1 a 5.

Origem no notebook: células 4 (leitura do .xlsx) e 8 (rotulo_item).
Acréscimos pedidos para o programa: leitura de .csv, conversão de respostas escritas em texto
("Concordo totalmente" → 5) e tratamento de valores fora da escala como resposta em branco.
"""

import re
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd
from openpyxl.utils import get_column_letter

from .erros import ErroUsuario

# A análise trabalha apenas com a escala de 5 pontos (1 a 5), como no notebook e no artigo.
ESCALA = (1, 2, 3, 4, 5)

# Respostas escritas que são convertidas automaticamente em número.
# A comparação ignora maiúsculas, acentos e espaços extras.
TEXTOS_DA_ESCALA = {
    1: ["Discordo totalmente", "Muito negativo", "Péssimo"],
    2: ["Discordo", "Discordo parcialmente", "Negativo", "Ruim"],
    3: ["Nem concordo nem discordo", "Neutro", "Indiferente"],
    4: ["Concordo", "Concordo parcialmente", "Positivo", "Bom"],
    5: ["Concordo totalmente", "Muito positivo", "Excelente"],
}

# Respostas no formato "4 - Concordo parcialmente": vale o número do início.
_NUMERO_NO_INICIO = re.compile(r"^\s*([1-5])\s*[-–—.:)]\s*\S")

# Proporção mínima de respostas válidas (1 a 5) para uma coluna ser tratada como pergunta.
_MINIMO_VALIDAS_PERGUNTA = 0.8


def normalizar_texto(texto):
    """Deixa o texto em minúsculas, sem acentos e com espaços simples, para comparar."""
    sem_acento = unicodedata.normalize("NFKD", str(texto))
    sem_acento = "".join(c for c in sem_acento if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", sem_acento).strip().lower()


_MAPA_TEXTO = {normalizar_texto(t): n for n, textos in TEXTOS_DA_ESCALA.items() for t in textos}


def rotulo_item(cabecalho):
    """Texto legível da pergunta: o trecho entre colchetes do cabeçalho do Google Forms.

    Igual à função de mesmo nome do notebook (célula 8).
    """
    txt = str(cabecalho).replace("_x000a_", "\n")
    m = re.findall(r"\[(.*?)\]", txt, re.S)
    return (m[-1] if m else txt).strip()


def letra_coluna(indice):
    """Letra da coluna como no Excel (0 → A, 26 → AA)."""
    return get_column_letter(indice + 1)


def descricao_pergunta(df, indice, limite=70):
    """Nome curto da pergunta para mensagens: "texto da pergunta (coluna X)"."""
    texto = rotulo_item(df.columns[indice]).replace("\n", " ")
    if len(texto) > limite:
        texto = texto[: limite - 1].rstrip() + "…"
    return f"'{texto}' (coluna {letra_coluna(indice)})"


# ---------------------------------------------------------------------------------------------
# Abrir arquivo
# ---------------------------------------------------------------------------------------------

def abrir_planilha(caminho):
    """Abre um .xlsx ou .csv e devolve um DataFrame com as respostas (primeira aba do Excel)."""
    caminho = Path(caminho)
    extensao = caminho.suffix.lower()
    if not caminho.exists():
        raise ErroUsuario("O arquivo não foi encontrado. Verifique se ele não foi movido ou apagado.")
    if extensao == ".xls":
        raise ErroUsuario("Este arquivo está no formato antigo do Excel (.xls). "
                          "Abra-o no Excel e salve como .xlsx antes de continuar.")
    if extensao not in (".xlsx", ".xlsm", ".csv"):
        raise ErroUsuario("Este tipo de arquivo não é aceito. Escolha uma planilha .xlsx ou .csv.")
    try:
        if extensao == ".csv":
            df = _abrir_csv(caminho)
        else:
            df = pd.read_excel(caminho, sheet_name=0)
    except ErroUsuario:
        raise
    except PermissionError:
        raise ErroUsuario("O arquivo está aberto em outro programa (talvez o Excel). "
                          "Feche-o e tente abrir de novo.")
    except Exception:
        raise ErroUsuario("Não consegui ler este arquivo. Verifique se é mesmo uma planilha "
                          ".xlsx ou .csv e se ela abre normalmente no Excel.")
    df = df.dropna(how="all")  # linhas totalmente vazias no fim da planilha
    if df.empty or df.shape[1] == 0:
        raise ErroUsuario("A planilha está vazia. Escolha o arquivo que contém as respostas.")
    return df.reset_index(drop=True)


def _abrir_csv(caminho):
    """CSV do Google Forms (vírgula, UTF-8) ou salvo pelo Excel brasileiro (ponto e vírgula)."""
    for codificacao in ("utf-8-sig", "cp1252"):
        try:
            return pd.read_csv(caminho, sep=None, engine="python", encoding=codificacao)
        except UnicodeDecodeError:
            continue
    raise ErroUsuario("Não consegui reconhecer as letras deste arquivo .csv. "
                      "Abra-o no Excel e salve como .xlsx.")


# ---------------------------------------------------------------------------------------------
# Conversão das respostas
# ---------------------------------------------------------------------------------------------

def converter_valor(valor):
    """Converte uma resposta em número de 1 a 5.

    Devolve (numero, tipo), em que tipo é:
      "vazio"        – célula em branco;
      "numero"       – já era um número de 1 a 5;
      "texto"        – texto reconhecido ("Concordo totalmente" → 5);
      "fora"         – número fora da escala ou com casas decimais (0, 6, 3,5);
      "desconhecido" – texto que não está na lista de conversão.
    Nos três últimos casos com problema, o número devolvido é NaN (resposta em branco).
    """
    if pd.isna(valor):
        return np.nan, "vazio"
    if isinstance(valor, (bool, np.bool_)):
        return np.nan, "desconhecido"
    if isinstance(valor, (int, float, np.integer, np.floating)):
        return _checa_escala(float(valor))
    texto = str(valor).strip()
    if texto == "":
        return np.nan, "vazio"
    try:  # número escrito como texto ("4" ou "4,0")
        return _checa_escala(float(texto.replace(",", ".")))
    except ValueError:
        pass
    chave = normalizar_texto(texto)
    if chave in _MAPA_TEXTO:
        return float(_MAPA_TEXTO[chave]), "texto"
    m = _NUMERO_NO_INICIO.match(texto)
    if m:
        return float(m.group(1)), "texto"
    return np.nan, "desconhecido"


def _checa_escala(numero):
    if np.isnan(numero):
        return np.nan, "vazio"
    if numero in ESCALA:
        return numero, "numero"
    return np.nan, "fora"


@dataclass
class ConversaoColuna:
    """Resultado da conversão de uma coluna de respostas."""
    valores: pd.Series                                  # números 1..5 ou NaN
    textos_convertidos: dict = field(default_factory=dict)  # texto original → número
    desconhecidos: dict = field(default_factory=dict)       # texto → quantas vezes apareceu
    fora_da_escala: dict = field(default_factory=dict)      # valor → quantas vezes apareceu
    vazios: int = 0
    validos: int = 0


def converter_coluna(serie):
    """Converte uma coluna inteira e guarda o que foi feito, para mostrar ao usuário."""
    conv = ConversaoColuna(valores=pd.Series(np.nan, index=serie.index, dtype=float))
    numeros = []
    for valor in serie.tolist():
        numero, tipo = converter_valor(valor)
        numeros.append(numero)
        if tipo == "vazio":
            conv.vazios += 1
        elif tipo == "texto":
            conv.textos_convertidos[str(valor).strip()] = int(numero)
        elif tipo == "desconhecido":
            chave = str(valor).strip()
            conv.desconhecidos[chave] = conv.desconhecidos.get(chave, 0) + 1
        elif tipo == "fora":
            chave = str(valor)
            conv.fora_da_escala[chave] = conv.fora_da_escala.get(chave, 0) + 1
        if not np.isnan(numero):
            conv.validos += 1
    conv.valores = pd.Series(numeros, index=serie.index, dtype=float)
    return conv


def avisos_conversao(conv, descricao):
    """Frases de aviso sobre uma coluna convertida (respostas desconhecidas ou fora da escala)."""
    avisos = []
    n_desc = sum(conv.desconhecidos.values())
    if n_desc:
        exemplo = next(iter(conv.desconhecidos))
        avisos.append(f"A pergunta {descricao} tem {n_desc} resposta(s) que não consegui entender "
                      f"(ex.: \"{exemplo[:40]}\"). Elas foram tratadas como em branco.")
    n_fora = sum(conv.fora_da_escala.values())
    if n_fora:
        exemplo = next(iter(conv.fora_da_escala))
        avisos.append(f"A pergunta {descricao} tem {n_fora} resposta(s) fora da escala de 1 a 5 "
                      f"(ex.: {exemplo}). Elas foram tratadas como em branco.")
    return avisos


# ---------------------------------------------------------------------------------------------
# Reconhecimento das perguntas da planilha
# ---------------------------------------------------------------------------------------------

@dataclass
class Pergunta:
    indice: int     # posição da coluna (0 = coluna A)
    letra: str      # letra da coluna no Excel
    rotulo: str     # texto legível da pergunta
    respostas: int  # quantas respostas válidas (1 a 5) a coluna tem


@dataclass
class InfoPlanilha:
    """Resumo da planilha para a primeira tela do programa."""
    perguntas: list
    textos_convertidos: dict  # texto → número (todas as perguntas juntas)
    avisos: list


def eh_pergunta_likert(conv):
    """Uma coluna é pergunta da escala se ao menos 80% das respostas preenchidas forem válidas."""
    preenchidas = len(conv.valores) - conv.vazios
    return preenchidas > 0 and conv.validos / preenchidas >= _MINIMO_VALIDAS_PERGUNTA


def analisar_planilha(df):
    """Encontra as perguntas da escala de 1 a 5 e resume as conversões feitas."""
    perguntas, textos, avisos = [], {}, []
    for j in range(df.shape[1]):
        conv = converter_coluna(df.iloc[:, j])
        if not eh_pergunta_likert(conv):
            continue
        perguntas.append(Pergunta(j, letra_coluna(j), rotulo_item(df.columns[j]), conv.validos))
        textos.update(conv.textos_convertidos)
        avisos += avisos_conversao(conv, descricao_pergunta(df, j))
    if not perguntas:
        raise ErroUsuario("Não encontrei nenhuma pergunta com respostas de 1 a 5 nesta planilha. "
                          "Confira se escolheu o arquivo de respostas do formulário.")
    return InfoPlanilha(perguntas, textos, avisos)


def colunas_para_grupos(df, maximo_valores=20):
    """Colunas que podem separar os respondentes em grupos (ex.: "Qual seu vínculo?").

    São colunas que não são perguntas da escala e têm entre 2 e `maximo_valores` respostas
    diferentes. Devolve uma lista de (índice, rótulo, {valor: quantidade}).
    """
    candidatas = []
    for j in range(df.shape[1]):
        serie = df.iloc[:, j]
        if eh_pergunta_likert(converter_coluna(serie)):
            continue
        valores = serie.dropna().astype(str).str.strip()
        valores = valores[valores != ""]
        contagem = valores.value_counts()
        if 2 <= len(contagem) <= maximo_valores:
            candidatas.append((j, rotulo_item(df.columns[j]), {str(k): int(v) for k, v in contagem.items()}))
    return candidatas
