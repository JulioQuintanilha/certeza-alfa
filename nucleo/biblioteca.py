"""Biblioteca de análises: cada análise fica salva numa pasta própria, dentro da pasta de trabalho.

Como no SmartPLS, as análises ficam num lugar visível (por padrão, Documentos\\Certeza & Alfa),
para que o pesquisador saiba onde estão as cópias das respostas dos participantes e possa
apagá-las quando quiser. Nada sai do computador.

Estrutura de uma análise:
    <pasta de trabalho>/<nome>/
        planilha.xlsx (ou .csv)   cópia da planilha de respostas
        configuracao.json         grupos, fatores, invertidas e combinação
        sobre.json                nome, arquivo de origem e datas

Os resultados não são gravados: são recalculados ao abrir, então nunca ficam desatualizados.

Uma análise pode ser baixada num arquivo .certeza (um .zip com os três arquivos acima) e
importada em outro computador.
"""

import json
import re
import shutil
import zipfile
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from .configuracao import abrir_configuracao, ajustar_a_planilha, salvar_configuracao
from .erros import ErroUsuario
from .leitura import abrir_planilha

SOBRE = "sobre.json"
CONFIGURACAO = "configuracao.json"
EXTENSAO = ".certeza"  # arquivo de uma análise baixada (zip)


@dataclass
class Analise:
    pasta: Path
    nome: str
    arquivo_original: str  # caminho completo da planilha de onde a análise veio
    criada: str
    alterada: str

    @property
    def planilha(self):
        return next(self.pasta.glob("planilha.*"))


def _agora():
    return datetime.now().isoformat(timespec="seconds")


def _grava_sobre(analise):
    dados = {"nome": analise.nome, "arquivo_original": analise.arquivo_original,
             "criada": analise.criada, "alterada": analise.alterada}
    (analise.pasta / SOBRE).write_text(json.dumps(dados, ensure_ascii=False, indent=2), encoding="utf-8")


def _nome_de_pasta(nome):
    """Nome válido como pasta no Windows (sem \\ / : * ? " < > |)."""
    limpo = re.sub(r'[\\/:*?"<>|]+', " ", nome)
    limpo = re.sub(r"\s+", " ", limpo).strip(" .") or "Análise"
    return limpo[:80]


def listar(raiz):
    """Análises da pasta de trabalho, da alterada mais recentemente para a mais antiga."""
    analises = []
    for pasta in Path(raiz).glob("*/"):
        try:
            d = json.loads((pasta / SOBRE).read_text(encoding="utf-8"))
            a = Analise(pasta, d["nome"], d["arquivo_original"], d["criada"], d["alterada"])
            a.planilha  # sem planilha, a pasta não é uma análise válida
            analises.append(a)
        except (OSError, ValueError, KeyError, StopIteration):
            continue  # pastas estranhas ou danificadas são ignoradas
    return sorted(analises, key=lambda a: a.alterada, reverse=True)


def _nome_livre(raiz, base):
    """Nome ainda não usado na biblioteca: "base", "base (2)", "base (3)"..."""
    usados = {a.nome.lower() for a in listar(raiz)}
    nome, n = base, 2
    while (Path(raiz) / _nome_de_pasta(nome)).exists() or nome.lower() in usados:
        nome, n = f"{base} ({n})", n + 1
    return nome


def _conferir_nome(raiz, nome, ignorar=None):
    nome = nome.strip()
    if not nome:
        raise ErroUsuario("Escreva um nome para a análise.")
    outras = {a.nome.lower() for a in listar(raiz) if a.pasta != ignorar}
    if nome.lower() in outras:
        raise ErroUsuario(f"Já existe uma análise chamada \"{nome}\". Escolha outro nome.")
    return nome


def criar(raiz, caminho_planilha):
    """Cria uma análise nova com uma cópia da planilha. O nome vem do arquivo da planilha."""
    origem = Path(caminho_planilha)
    raiz = Path(raiz)
    nome = _nome_livre(raiz, _nome_de_pasta(origem.stem))
    try:
        pasta = raiz / _nome_de_pasta(nome)
        pasta.mkdir(parents=True)
        shutil.copy2(origem, pasta / ("planilha" + origem.suffix.lower()))
        analise = Analise(pasta, nome, str(origem.resolve()), _agora(), _agora())
        _grava_sobre(analise)
    except OSError:
        raise ErroUsuario(f"Não consegui criar a análise na pasta {raiz}. Verifique se ela não está "
                          "protegida e se há espaço no disco.")
    return analise


def trocar_planilha(analise, caminho_planilha):
    """Troca a planilha de uma análise (a configuração antiga deixa de valer e é apagada)."""
    origem = Path(caminho_planilha)
    try:
        for antiga in analise.pasta.glob("planilha.*"):
            antiga.unlink()
        (analise.pasta / CONFIGURACAO).unlink(missing_ok=True)
        shutil.copy2(origem, analise.pasta / ("planilha" + origem.suffix.lower()))
    except OSError:
        raise ErroUsuario("Não consegui trocar a planilha desta análise. Feche a planilha antiga, se "
                          "estiver aberta no Excel, e tente de novo.")
    analise.arquivo_original = str(origem.resolve())
    analise.alterada = _agora()
    _grava_sobre(analise)


def salvar(analise, config, df):
    """Grava a configuração atual da análise (salvamento automático)."""
    try:
        salvar_configuracao(config, df, analise.pasta / CONFIGURACAO)
        analise.alterada = _agora()
        _grava_sobre(analise)
    except OSError:
        raise ErroUsuario("Não consegui salvar a análise. Verifique se a pasta Documentos não está "
                          "cheia ou protegida.")


def abrir(analise):
    """Lê a planilha guardada e a configuração. Devolve (df, configuração ou None, avisos)."""
    df = abrir_planilha(analise.planilha)
    if not (analise.pasta / CONFIGURACAO).exists():
        return df, None, []
    config, cabecalhos = abrir_configuracao(analise.pasta / CONFIGURACAO)
    config, avisos = ajustar_a_planilha(config, cabecalhos, df)
    return df, config, avisos


def renomear(analise, novo_nome):
    analise.nome = _conferir_nome(analise.pasta.parent, novo_nome, ignorar=analise.pasta)
    _grava_sobre(analise)


def nome_da_copia(analise):
    """Sugestão de nome para duplicar: "Nome (cópia)", sem repetir nomes existentes."""
    return _nome_livre(analise.pasta.parent, f"{analise.nome} (cópia)")


def duplicar(analise, novo_nome):
    """Faz uma cópia da análise (planilha e escolhas) com outro nome."""
    raiz = analise.pasta.parent
    nome = _conferir_nome(raiz, novo_nome)
    destino = raiz / _nome_de_pasta(nome)
    n = 2
    while destino.exists():  # nomes diferentes podem virar a mesma pasta (ex.: "a:b" e "a b")
        destino, n = raiz / f"{_nome_de_pasta(nome)} ({n})", n + 1
    try:
        shutil.copytree(analise.pasta, destino)
    except OSError:
        raise ErroUsuario("Não consegui duplicar a análise. Verifique se há espaço no disco.")
    copia = Analise(destino, nome, analise.arquivo_original, _agora(), _agora())
    _grava_sobre(copia)
    return copia


def exportar(analise, caminho):
    """Baixa a análise num único arquivo .certeza (planilha + escolhas), para levar a outro lugar."""
    try:
        with zipfile.ZipFile(caminho, "w", zipfile.ZIP_DEFLATED) as z:
            for arquivo in [analise.planilha, analise.pasta / SOBRE, analise.pasta / CONFIGURACAO]:
                if arquivo.exists():
                    z.write(arquivo, arquivo.name)
    except OSError:
        raise ErroUsuario("Não consegui salvar o arquivo nesse lugar. Escolha outra pasta ou outro nome.")


def importar(raiz, caminho):
    """Traz para a biblioteca uma análise baixada (.certeza). Devolve a análise criada."""
    raiz = Path(raiz)
    pasta = None
    try:
        with zipfile.ZipFile(caminho) as z:
            nomes = z.namelist()
            planilhas = [n for n in nomes if re.fullmatch(r"planilha\.(xlsx|xlsm|csv)", n)]
            permitidos = {SOBRE, CONFIGURACAO, *planilhas}
            # só os arquivos esperados, sem pastas (protege contra arquivos que tentam sair da pasta)
            if SOBRE not in nomes or len(planilhas) != 1 or not set(nomes) <= permitidos:
                raise ValueError
            sobre = json.loads(z.read(SOBRE).decode("utf-8"))
            nome = _nome_livre(raiz, str(sobre["nome"]).strip() or "Análise importada")
            pasta = raiz / _nome_de_pasta(nome)
            n = 2
            while pasta.exists():
                pasta, n = raiz / f"{_nome_de_pasta(nome)} ({n})", n + 1
            pasta.mkdir(parents=True)
            for arquivo in nomes:
                (pasta / arquivo).write_bytes(z.read(arquivo))
    except (zipfile.BadZipFile, ValueError, KeyError, UnicodeDecodeError, TypeError):
        raise ErroUsuario("Este arquivo não é uma análise do Certeza & Alfa. Escolha um arquivo "
                          f"{EXTENSAO} baixado pelo programa.")
    except OSError:
        if pasta is not None:
            shutil.rmtree(pasta, ignore_errors=True)  # não deixa pasta pela metade na biblioteca
        raise ErroUsuario("Não consegui ler este arquivo ou criar a análise. Verifique se o arquivo "
                          "não está aberto em outro programa.")
    analise = Analise(pasta, nome, str(sobre.get("arquivo_original", "")), str(sobre.get("criada", _agora())),
                      _agora())
    _grava_sobre(analise)
    try:
        abrir(analise)  # confere se a planilha e as escolhas abrem de verdade
    except ErroUsuario:
        shutil.rmtree(pasta, ignore_errors=True)
        raise ErroUsuario("A análise importada está danificada e não pôde ser aberta. Peça o arquivo "
                          "de novo a quem enviou.")
    return analise


def conferir_pasta(analise):
    """Segurança antes de apagar: a pasta precisa ser mesmo uma análise do programa."""
    if not (analise.pasta / SOBRE).exists():
        raise ErroUsuario("Esta pasta não parece ser uma análise do programa e não foi apagada.")


def apagar(analise):
    """Apaga de vez a pasta da análise (cópia da planilha e configuração)."""
    conferir_pasta(analise)
    try:
        shutil.rmtree(analise.pasta)
    except OSError:
        raise ErroUsuario("Não consegui apagar a análise. Feche a planilha dela, se estiver aberta "
                          "no Excel, e tente de novo.")
