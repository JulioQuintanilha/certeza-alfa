"""Executa a análise completa: grau de certeza, alfa de Cronbach e tabela Proposições.

Origem no notebook: células 8 (subconjunto), 14 (montagem das tabelas do grau de certeza),
20 (laço do alfa por fator) e 24 (tabela cruzada). Esta é a função que a interface chama.
"""

from dataclasses import dataclass, field

import pandas as pd

from .alfa import AMOSTRA_MINIMA, analisa_alfa, matriz_fator
from .configuracao import expressao_rede
from .erros import ErroUsuario
from .grau_certeza import analisa_grupo
from .leitura import avisos_conversao, converter_coluna, descricao_pergunta, rotulo_item
from .proposicoes import tabela_proposicoes
from .rede_logica import analisar, fatores_usados, letra_do_fator

# Nome de cada tabela no relatório em Excel (uma aba por tabela)
ABA_RESULTADO = "Resultado"
ABA_FATORES = "Fatores"
ABA_ITENS = "Itens"
ABA_ALFA = "Alfa por fator"
ABA_ALFA_ITENS = "Alfa por item"
ABA_PROPOSICOES = "Proposições"


@dataclass
class ResultadoAnalise:
    tabelas: dict                                  # nome da aba → DataFrame
    avisos: list = field(default_factory=list)     # frases para mostrar ao usuário

    @property
    def resultados_grupos(self):
        return self.tabelas[ABA_RESULTADO].to_dict("records")

    @property
    def fatores(self):
        return self.tabelas[ABA_FATORES].to_dict("records")


def subconjunto(df, config, grupo):
    """Linhas do grupo (igual à função do notebook: compara o texto da célula, sem espaços)."""
    if config.coluna_grupo is None or grupo.valor is None:
        return df
    vinc = df.iloc[:, config.coluna_grupo].astype(str).str.strip()
    return df[vinc == str(grupo.valor).strip()]


def validar(df, config):
    """Confere a configuração antes de calcular. Lança ErroUsuario com o que corrigir."""
    if not config.grupos:
        raise ErroUsuario("Nenhum grupo foi definido. Volte à etapa de grupos.")
    n_col = df.shape[1]
    if config.coluna_grupo is not None and not 0 <= config.coluna_grupo < n_col:
        raise ErroUsuario("A coluna que separa os grupos não existe nesta planilha. Escolha-a de novo.")
    nomes_grupos = [g.nome.strip() for g in config.grupos]
    if len(set(nomes_grupos)) != len(nomes_grupos) or "" in nomes_grupos:
        raise ErroUsuario("Cada grupo precisa de um nome diferente. Confira os nomes dos grupos.")
    for g in config.grupos:
        if not g.fatores:
            raise ErroUsuario(f"O grupo '{g.nome}' não tem nenhum fator. Volte e crie pelo menos um.")
        nomes = [f.nome.strip() for f in g.fatores]
        if "" in nomes:
            raise ErroUsuario(f"Há um fator sem nome no grupo '{g.nome}'. Dê um nome a ele.")
        if len({n.lower() for n in nomes}) != len(nomes):
            raise ErroUsuario(f"Dois fatores do grupo '{g.nome}' têm o mesmo nome. Use nomes diferentes.")
        for f in g.fatores:
            if not f.colunas:
                raise ErroUsuario(f"O fator '{f.nome}' (grupo '{g.nome}') não tem nenhuma pergunta. "
                                  "Marque as perguntas dele ou apague o fator.")
            if any(not 0 <= j < n_col for j in f.colunas):
                raise ErroUsuario(f"O fator '{f.nome}' usa uma coluna que não existe nesta planilha. "
                                  "Monte o fator de novo.")
        repetidas = [j for j in {c for f in g.fatores for c in f.colunas}
                     if sum(j in f.colunas for f in g.fatores) > 1]
        if repetidas:
            raise ErroUsuario(f"A pergunta {descricao_pergunta(df, repetidas[0])} está em mais de um "
                              f"fator do grupo '{g.nome}'. Deixe-a em um fator só.")
        analisar(expressao_rede(config, g), len(g.fatores))  # confere a rede


def executar(df, config):
    """Roda a análise inteira e devolve as tabelas e os avisos."""
    validar(df, config)
    avisos = []

    # 1) Converte para 1..5 todas as colunas usadas (texto → número; fora da escala → em branco)
    dados, rotulos = {}, {}
    for j in config.colunas_usadas():
        conv = converter_coluna(df.iloc[:, j])
        dados[j] = conv.valores
        rotulos[j] = rotulo_item(df.columns[j])
        avisos += avisos_conversao(conv, descricao_pergunta(df, j))
    dados = pd.DataFrame(dados, index=df.index)
    invertidas = set(config.invertidas)

    itens_gc, fatores_gc, resultados_gc, resumos_alfa, itens_alfa = [], [], [], [], []
    for g in config.grupos:
        nome = g.nome.strip()
        linhas = subconjunto(df, config, g).index
        if len(linhas) == 0:
            raise ErroUsuario(f"Nenhum respondente tem \"{g.valor}\" na coluna dos grupos. "
                              "Volte à etapa de grupos e confira.")
        sub = dados.loc[linhas]
        expressao = expressao_rede(config, g)
        avisos += _avisos_grupo(df, g, nome, sub, expressao)

        # Parte A — grau de certeza
        i, f, r, av = analisa_grupo(sub, rotulos, nome, g.fatores, invertidas, expressao, len(linhas))
        itens_gc += i
        fatores_gc += f
        resultados_gc.append(r)
        avisos += av

        # Parte B — alfa de Cronbach (igual ao laço da célula 20 do notebook)
        blocos, ns = {}, []
        for fator in g.fatores:
            x = matriz_fator(sub, fator.colunas, rotulos, invertidas)
            blocos[fator.nome] = x
            resumo, itens = analisa_alfa(x, nome, fator.nome)
            resumos_alfa.append(resumo)
            itens_alfa += itens
            ns.append(resumo["n (completos)"])
        if config.incluir_total_alfa:
            resumo, _ = analisa_alfa(pd.concat(blocos.values(), axis=1), nome, "TOTAL (todos os itens)")
            resumos_alfa.append(resumo)
        if min(ns) < AMOSTRA_MINIMA:
            avisos.append(f"O grupo '{nome}' tem menos de {AMOSTRA_MINIMA} respostas completas em algum "
                          f"fator (mínimo: {min(ns)}). Com amostra pequena o alfa de Cronbach fica "
                          "instável; interprete-o com cautela.")

    tab_itens = pd.DataFrame(itens_gc)
    tab_alfa = pd.DataFrame(resumos_alfa)
    tab_alfa_itens = pd.DataFrame(itens_alfa)
    tabelas = {
        ABA_RESULTADO: pd.DataFrame(resultados_gc),
        ABA_FATORES: pd.DataFrame(fatores_gc),
        ABA_ITENS: tab_itens,
        ABA_ALFA: tab_alfa,
        ABA_ALFA_ITENS: tab_alfa_itens,
        ABA_PROPOSICOES: tabela_proposicoes(tab_itens, tab_alfa_itens, tab_alfa),
    }
    return ResultadoAnalise(tabelas, list(dict.fromkeys(avisos)))  # sem avisos repetidos


def _avisos_grupo(df, grupo, nome, sub, expressao):
    """Avisos sobre respostas em branco e fatores fora da rede, para um grupo."""
    avisos = []
    for fator in grupo.fatores:
        for j in fator.colunas:
            vazias = int(sub[j].isna().sum())
            if vazias == len(sub):
                avisos.append(f"A pergunta {descricao_pergunta(df, j)} não tem nenhuma resposta no grupo "
                              f"'{nome}'. Por isso o alfa do fator '{fator.nome}' não pode ser calculado; "
                              "confira se a pergunta está no fator certo.")
            elif vazias:
                avisos.append(f"A pergunta {descricao_pergunta(df, j)} tem {vazias} resposta(s) em branco "
                              f"no grupo '{nome}'. Elas serão ignoradas no cálculo, e essas pessoas ficam "
                              f"fora do alfa do fator '{fator.nome}'.")
    usados = fatores_usados(analisar(expressao, len(grupo.fatores)))
    for i, fator in enumerate(grupo.fatores):
        if i not in usados:
            avisos.append(f"O fator '{fator.nome}' (letra {letra_do_fator(i)}) não aparece na combinação "
                          f"do grupo '{nome}', então não influencia o resultado final.")
    return avisos
