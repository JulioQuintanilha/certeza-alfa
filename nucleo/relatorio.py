"""Relatório em Excel, com uma aba por tabela.

Origem no notebook: célula 26 (função salva). O notebook gerava dois arquivos; o programa
junta tudo em um só. A formatação é a mesma: largura de coluna automática (10 a 60) e números
com 4 casas nas tabelas do grau de certeza e 3 casas nas tabelas do alfa.
"""

import pandas as pd

from .analise import ABA_ALFA, ABA_ALFA_ITENS
from .erros import ErroUsuario

FORMATO_PADRAO = "0.0000"
FORMATOS = {ABA_ALFA: "0.000", ABA_ALFA_ITENS: "0.000"}


def salvar_excel(caminho, tabelas):
    """Grava as tabelas (nome da aba → DataFrame) em um arquivo .xlsx."""
    try:
        with pd.ExcelWriter(caminho, engine="openpyxl") as xw:
            for nome, tab in tabelas.items():
                tab.to_excel(xw, sheet_name=nome[:31], index=False)
            for ws in xw.book.worksheets:
                fmt = FORMATOS.get(ws.title, FORMATO_PADRAO)
                for col in ws.columns:
                    larg = max(len(str(c.value or "")) for c in col)
                    ws.column_dimensions[col[0].column_letter].width = min(max(10, larg + 2), 60)
                for row in ws.iter_rows():
                    for c in row:
                        # Textos vindos da planilha que começam com "=" seriam gravados como
                        # fórmula (ex.: =HYPERLINK(...)); aqui eles ficam como texto comum.
                        if c.data_type == "f":
                            c.data_type = "s"
                        elif isinstance(c.value, float):
                            c.number_format = fmt
    except PermissionError:
        raise ErroUsuario("Não consegui salvar o relatório: o arquivo está aberto no Excel ou a pasta "
                          "não permite gravação. Feche o arquivo ou escolha outro nome.")
