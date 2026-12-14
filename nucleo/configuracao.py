"""Configuração da análise: grupos, fatores, perguntas invertidas e rede OR/AND.

Origem no notebook: célula 6 (COL_VINCULO, GRUPOS, INVERTIDAS, REDES, INCLUIR_TOTAL_ALFA).
No notebook a configuração era escrita à mão com letras de colunas; no programa ela é montada
pelas telas e pode ser salva em um arquivo .json para ser reaberta com uma nova planilha.
"""

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path

from . import NOME_PROGRAMA
from .erros import ErroUsuario
from .leitura import letra_coluna, rotulo_item
from .rede_logica import letra_do_fator

# Redes OR/AND do artigo (Da Costa et al., 1999), por quantidade de fatores. Copiadas do notebook.
REDES_ARTIGO = {
    1: "A",
    2: "AND(A,B)",
    3: "AND(OR(A,B),C)",
    4: "AND(OR(A,B),OR(C,D))",
    5: "AND(AND(OR(A,B),OR(C,D)),E)",
    6: "AND(OR(AND(A,B),C),OR(AND(D,E),F))",
}

# Modos de combinar os fatores
MODO_ARTIGO = "artigo"        # rede padrão do artigo (igual ao notebook)
MODO_TODOS = "todos"          # todos os fatores precisam ser bem avaliados (AND)
MODO_BASTA_UM = "basta_um"    # basta um fator ser bem avaliado (OR)
MODO_AVANCADO = "avancado"    # rede montada pelo usuário
MODOS = (MODO_ARTIGO, MODO_TODOS, MODO_BASTA_UM, MODO_AVANCADO)


@dataclass
class Fator:
    nome: str
    colunas: list  # posições das colunas (0 = coluna A), na ordem em que aparecem


@dataclass
class Grupo:
    nome: str
    valor: object = None          # valor da coluna de grupos; None = todos os respondentes
    fatores: list = field(default_factory=list)
    rede_avancada: str = ""       # usada só no modo avançado


@dataclass
class Configuracao:
    coluna_grupo: object = None   # posição da coluna que separa os grupos; None = sem separação
    grupos: list = field(default_factory=list)
    invertidas: list = field(default_factory=list)  # posições das colunas de sentido invertido
    modo_rede: str = MODO_ARTIGO
    incluir_total_alfa: bool = True                 # α com todos os itens do grupo juntos

    def colunas_usadas(self):
        """Todas as colunas de perguntas usadas em algum fator, sem repetição, em ordem."""
        return sorted({c for g in self.grupos for f in g.fatores for c in f.colunas})


def expressao_rede(config, grupo):
    """Expressão OR/AND usada para um grupo, conforme o modo escolhido."""
    n = len(grupo.fatores)
    letras = ",".join(letra_do_fator(i) for i in range(n))
    if config.modo_rede == MODO_ARTIGO:
        if n not in REDES_ARTIGO:
            raise ErroUsuario(f"O artigo só traz redes para até 6 fatores, e o grupo '{grupo.nome}' tem "
                              f"{n}. Escolha outra forma de combinar os fatores.")
        return REDES_ARTIGO[n]
    if config.modo_rede == MODO_TODOS:
        return "A" if n == 1 else f"AND({letras})"
    if config.modo_rede == MODO_BASTA_UM:
        return "A" if n == 1 else f"OR({letras})"
    if config.modo_rede == MODO_AVANCADO:
        if not grupo.rede_avancada.strip():
            raise ErroUsuario(f"Falta montar a combinação dos fatores do grupo '{grupo.nome}'.")
        return grupo.rede_avancada.strip().upper()
    raise ErroUsuario("A forma de combinar os fatores não foi escolhida.")


# ---------------------------------------------------------------------------------------------
# Salvar e abrir configuração
# ---------------------------------------------------------------------------------------------

def salvar_configuracao(config, df, caminho):
    """Grava a configuração em .json.

    Junto com a posição de cada coluna, grava o cabeçalho dela, para que a configuração possa
    ser reaplicada a uma nova planilha mesmo que as colunas mudem de lugar.
    """
    usadas = set(config.colunas_usadas()) | set(config.invertidas)
    if config.coluna_grupo is not None:
        usadas.add(config.coluna_grupo)
    dados = {
        "programa": NOME_PROGRAMA,
        "configuracao": asdict(config),
        "cabecalhos": {str(j): str(df.columns[j]) for j in sorted(usadas)},
    }
    try:
        Path(caminho).write_text(json.dumps(dados, ensure_ascii=False, indent=2, default=str),
                                 encoding="utf-8")
    except PermissionError:
        raise ErroUsuario("Não consegui salvar a configuração nesse lugar. Escolha outra pasta.")


def abrir_configuracao(caminho):
    """Lê uma configuração .json. Devolve (Configuracao, cabeçalhos gravados)."""
    try:
        dados = json.loads(Path(caminho).read_text(encoding="utf-8"))
        if dados.get("programa") != NOME_PROGRAMA:
            raise ValueError
        c = dados["configuracao"]
        grupos = [Grupo(**{**g, "fatores": [Fator(**f) for f in g["fatores"]]}) for g in c["grupos"]]
        config = Configuracao(**{**c, "grupos": grupos})
        if config.modo_rede not in MODOS:
            raise ValueError
        cabecalhos = {int(k): v for k, v in dados.get("cabecalhos", {}).items()}
    except ErroUsuario:
        raise
    except Exception:
        raise ErroUsuario(f"Este arquivo não é uma configuração do {NOME_PROGRAMA}. "
                          "Escolha um arquivo salvo pelo botão \"Salvar configuração\".")
    return config, cabecalhos


def ajustar_a_planilha(config, cabecalhos, df):
    """Reaplica uma configuração salva a uma planilha (talvez nova, com colunas em outro lugar).

    Cada coluna é procurada pelo cabeçalho gravado. Devolve (configuração ajustada, avisos).
    Perguntas que não existem na nova planilha saem dos fatores, com aviso.
    """
    nomes = [str(c) for c in df.columns]
    avisos = []

    def acha(j):  # nova posição da coluna, procurada pelo cabeçalho (o pandas deixa cada um único)
        return nomes.index(cabecalhos[j]) if cabecalhos.get(j) in nomes else None

    coluna_grupo = config.coluna_grupo
    if coluna_grupo is not None:
        coluna_grupo = acha(coluna_grupo)
        if coluna_grupo is None:
            raise ErroUsuario("A coluna que separava os grupos não existe nesta planilha. "
                              "Monte os grupos de novo.")
    grupos = []
    for g in config.grupos:
        fatores = []
        for f in g.fatores:
            novas = []
            for j in f.colunas:
                k = acha(j)
                if k is None:
                    texto = rotulo_item(cabecalhos.get(j, f"coluna {letra_coluna(j)}"))[:60]
                    avisos.append(f"A pergunta '{texto}' não existe nesta planilha e foi retirada do "
                                  f"fator '{f.nome}'.")
                else:
                    novas.append(k)
            fatores.append(Fator(f.nome, novas))
        grupos.append(Grupo(g.nome, g.valor, fatores, g.rede_avancada))
    invertidas = [k for k in (acha(j) for j in config.invertidas) if k is not None]
    novo = Configuracao(coluna_grupo, grupos, invertidas, config.modo_rede, config.incluir_total_alfa)
    return novo, avisos
