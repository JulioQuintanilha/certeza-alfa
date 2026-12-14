"""Botão "Como usar": o manual dentro do programa, que também pode ser salvo em PDF.

O mesmo texto (HTML simples) aparece na janela e vai para o PDF, para que quem recebeu só o
programa, sem o GitHub, tenha tudo à mão: passo a passo com imagens das telas, como ler os
resultados (Quadros 1 e 2 do artigo e faixas do alfa), privacidade, licença e referências.

O botão "Salvar manual em PDF" entrega o recursos/manual/manual.pdf, feito a partir do
docs/Manual Certeza & Alfa.docx (com a paginação arrumada: cada etapa junto do seu print).
Se esse arquivo faltar, o PDF é gerado na hora pelo próprio Qt (QPdfWriter), a partir do texto
desta janela.
"""

import html
import shutil
from pathlib import Path

from PySide6.QtCore import QMarginsF, QSizeF, QStandardPaths, Qt, QUrl
from PySide6.QtGui import QImage, QPageLayout, QPageSize, QPdfWriter, QTextDocument
from PySide6.QtWidgets import (QDialog, QFileDialog, QHBoxLayout, QMessageBox, QPushButton,
                               QTextBrowser, QVBoxLayout)

from nucleo import AUTORIA, NOME_PROGRAMA, VERSAO
from nucleo.erros import ErroUsuario

from .componentes import com_icone
from .estilo import PASTA_PROGRAMA

PASTA_IMAGENS = PASTA_PROGRAMA / "recursos" / "manual"
ARQUIVO_LICENCA = PASTA_PROGRAMA / "LICENSE"
MANUAL_PDF = PASTA_IMAGENS / "manual.pdf"  # exportado do docs/Manual Certeza & Alfa.docx


def _imagem(nome, legenda, largura):
    caminho = PASTA_IMAGENS / f"{nome}.png"
    if not caminho.exists():  # sem a imagem, o manual continua legível
        return ""
    url = QUrl.fromLocalFile(str(caminho)).toString()
    return (f'<p align="center"><img src="{url}" width="{largura}"><br>'
            f'<i>{html.escape(legenda)}</i></p>')


AVISO_GPL = """<p>Este programa é <b>software livre</b>: você pode redistribuí-lo e/ou modificá-lo sob os termos
da <b>Licença Pública Geral GNU, versão 3 (GPL-3.0)</b>, publicada pela Free Software Foundation.</p>
<p>Este programa é distribuído na esperança de que seja útil, mas <b>SEM NENHUMA GARANTIA</b>; sem mesmo a
garantia implícita de COMERCIALIZAÇÃO ou de ADEQUAÇÃO A UM DETERMINADO FIM. Veja a GNU GPL para mais detalhes.</p>
<p>Na prática: qualquer pessoa pode usar, copiar, estudar e modificar o programa. Quem distribuir uma versão
modificada precisa distribuí-la também sob a GPL-3.0, com o código-fonte.</p>
<p>O texto completo da licença (em inglês, que é a versão com valor legal) está no arquivo <b>LICENSE</b>,
que acompanha o programa, e aparece na instalação.</p>"""


def _licenca():
    if ARQUIVO_LICENCA.exists():
        texto = ARQUIVO_LICENCA.read_text(encoding="utf-8", errors="replace").strip()
        if texto.startswith("GNU GENERAL PUBLIC LICENSE") and "Version 3" in texto[:200]:
            return AVISO_GPL  # o texto inteiro tem ~12 páginas: no manual vai o aviso padrão
        return f"<pre style='white-space: pre-wrap'>{html.escape(texto)}</pre>"
    return "<p>A licença será definida com o Núcleo de Inovação Tecnológica (NIT) da universidade.</p>"


def html_do_manual(largura_imagem=720):
    """Texto completo do manual em HTML (o mesmo para a janela e para o PDF)."""
    img = lambda nome, legenda: _imagem(nome, legenda, largura_imagem)  # noqa: E731
    autoria = html.escape(AUTORIA) if AUTORIA else "a preencher"
    return f"""
<h1>{NOME_PROGRAMA} — como usar</h1>
<p>Versão {VERSAO}. Este manual também pode ser salvo em PDF pelo botão <b>Salvar manual em PDF</b>.</p>

<h2>1. O que o programa faz</h2>
<p>Analisa questionários com escala Likert de 5 pontos (de "discordo totalmente" a "concordo totalmente")
por dois métodos:</p>
<ul>
<li><b>Grau de certeza</b>, pela lógica paraconsistente (Sanches, Meireles e De Sordi, 2011): mostra o quanto
as pessoas concordam com as afirmações de cada fator e se as respostas são consistentes;</li>
<li><b>Alfa de Cronbach</b>: mostra se as perguntas de cada fator medem a mesma coisa.</li>
</ul>
<p><b>Privacidade:</b> tudo roda no seu computador. O programa não envia nada para a internet.</p>

<h2>2. Antes de começar: a planilha</h2>
<ul>
<li>A <b>primeira linha</b> traz o texto de cada pergunta; depois vem <b>uma linha por pessoa</b>, com uma
coluna por pergunta. É assim que o Google Forms entrega as respostas (no Google Forms: <i>Respostas → Ver no
Planilhas → Arquivo → Fazer download → .xlsx</i>).</li>
<li>As respostas podem ser números (1 a 5) ou textos como "Concordo" e "Concordo totalmente". Uma resposta
em branco não tem problema: o programa avisa e ignora só ela.</li>
<li>Pode ter outras colunas (data, idade, comentários): o programa só usa as perguntas de 1 a 5.</li>
<li>Para separar grupos (por exemplo, estudantes e professores), basta uma coluna com a resposta de cada
pessoa, como a coluna B do exemplo abaixo.</li>
</ul>
<p><b>Exemplo:</b> o começo da planilha fictícia de ensino remoto, exportada do Google Forms.</p>
{img("planilha", "Primeiras linhas de uma planilha de respostas (dados fictícios)")}
<p>Neste exemplo, as perguntas analisadas começam na coluna <b>D</b> (a planilha completa continua até a coluna U);
a coluna <b>B</b> separa os grupos (estudantes e professores, que aparecem mais abaixo); as colunas A e C são
ignoradas. A célula vazia em <b>F5</b> é uma resposta em branco. O texto da pergunta fica entre colchetes no
fim do cabeçalho, como o Google Forms faz. As respostas podem estar em texto ou em números, e as duas formas
podem até se misturar na mesma planilha: a coluna <b>E</b> do exemplo está em números. A correspondência é:
Discordo totalmente = 1, Discordo = 2, Nem concordo nem discordo (indiferente) = 3, Concordo = 4 e
Concordo totalmente = 5.</p>

<h2>3. Passo a passo</h2>
<h3>Minhas análises</h3>
<p>É a tela inicial. Clique em <b>Nova análise</b> para começar, ou clique duas vezes numa análise salva para
abri-la. Passe o mouse sobre uma análise para ver os ícones de renomear, duplicar, baixar e apagar.
<b>Importar análise</b> traz uma análise (.certeza) que alguém te mandou. Este manual abre pelo botão
<b>Como usar</b>, embaixo, ao lado de <b>Abrir a pasta das análises</b>.</p>
{img("inicio", "Minhas análises")}

<h3>Etapa 1 — Planilha</h3>
<p>Clique em <b>Abrir planilha</b> e escolha o arquivo .xlsx ou .csv. O programa mostra as primeiras linhas,
quantas respostas e perguntas encontrou e avisos (respostas em branco ou que ele não entendeu).</p>
{img("abrir", "Etapa 1: a planilha aberta, com os avisos")}

<h3>Etapa 2 — Grupos</h3>
<p>Se o questionário foi respondido por públicos diferentes (por exemplo, estudantes e professores), escolha
a pergunta que separa esses grupos. Cada grupo é analisado separadamente.</p>
{img("grupos", "Etapa 2: grupos separados pelo vínculo")}

<h3>Etapa 3 — Fatores</h3>
<p>Um <b>fator</b> é um conjunto de perguntas sobre o mesmo assunto. Clique em <b>Novo fator</b>, dê um nome e
marque as perguntas. Atalhos: marque a primeira e a última e clique em <b>Marcar intervalo</b>; ou use
<b>Marcar todas</b> para pegar todas as que sobraram. Se os grupos responderam às mesmas perguntas, use
<b>Copiar os fatores do grupo anterior</b>.</p>
{img("fatores", "Etapa 3: quatro fatores montados")}

<h3>Etapa 4 — Invertidas</h3>
<p>Marque só as perguntas escritas "ao contrário", em que concordar é algo ruim (por exemplo, "Sinto-me
esgotado"). Nelas, 5 vira 1, 4 vira 2 e assim por diante, antes do cálculo. Na dúvida, não marque nada.</p>
{img("invertidas", "Etapa 4: uma pergunta invertida marcada")}

<h3>Etapa 5 — Combinação</h3>
<p>Diz como os fatores se juntam num resultado só. Deixe a opção recomendada, que é a combinação padrão do
artigo. <i>AND</i> exige que todos os fatores sejam bem avaliados; <i>OR</i> basta um.</p>
{img("combinacao", "Etapa 5: a combinação recomendada")}

<h3>Etapa 6 — Resultados</h3>
<p>Comece pela aba <b>Resumo</b>, com as frases simples, e depois veja o gráfico e as tabelas. Cada número
técnico tem um <b>?</b> que explica o que ele significa. Para levar os resultados para fora do programa
(Excel, imagem do gráfico ou configuração), use <b>Baixar resultados</b>, no alto da tela.</p>
{img("resultados", "Etapa 6: o resumo de cada grupo")}
{img("grafico", "O gráfico QUPC")}
<p>A análise é salva sozinha. Para mudar algo (tirar uma pergunta, marcar uma invertida), clique na etapa,
no alto da tela, e calcule de novo.</p>

<h2>4. Como ler os resultados</h2>
<h3>Grau de concordância (GCp e GCf)</h3>
<p>Vai de 0 a 100. A interpretação segue o Quadro 1 do artigo (Davis, 1976, adaptado):</p>
<table border="1" cellpadding="4" cellspacing="0">
<tr><th>Valor</th><th>Interpretação</th><th>Valor</th><th>Interpretação</th></tr>
<tr><td>90 ou mais</td><td>concordância muito forte</td><td>40 a 49,99</td><td>discordância desprezível</td></tr>
<tr><td>80 a 89,99</td><td>concordância substancial</td><td>30 a 39,99</td><td>discordância baixa</td></tr>
<tr><td>70 a 79,99</td><td>concordância moderada</td><td>20 a 29,99</td><td>discordância moderada</td></tr>
<tr><td>60 a 69,99</td><td>concordância baixa</td><td>10 a 19,99</td><td>discordância substancial</td></tr>
<tr><td>50 a 59,99</td><td>concordância desprezível</td><td>9,99 ou menos</td><td>discordância muito forte</td></tr>
</table>

<h3>Grau de certeza (G1n) e grau de contradição (G2n)</h3>
<p>Vão de 0 a 1. A interpretação segue o Quadro 2 do artigo:</p>
<table border="1" cellpadding="4" cellspacing="0">
<tr><th>Valor</th><th>G1n: o quanto as pessoas aderem às proposições</th>
<th>G2n: qualidade dos dados</th></tr>
<tr><td>0,900 ou mais</td><td>aderência ampla</td><td>dados muito contraditórios</td></tr>
<tr><td>0,700 a 0,899</td><td>aderência substancial</td><td>dados conflitantes</td></tr>
<tr><td>0,300 a 0,699</td><td>aderência moderada</td><td>dados consistentes</td></tr>
<tr><td>0,100 a 0,299</td><td>aderência baixa</td><td>dados incompletos</td></tr>
<tr><td>0 a 0,099</td><td>aderência desprezível</td><td>dados que são ignorados</td></tr>
</table>
<p>No <b>gráfico QUPC</b>, o eixo horizontal é o grau de certeza (de FALSIDADE a VERDADE) e o vertical o grau de
contradição (de INDETERMINAÇÃO a INCONSISTÊNCIA).</p>

<h3>Alfa de Cronbach</h3>
<p>Interpretação segundo George e Mallery (2003): 0,9 ou mais excelente; 0,8 bom; 0,7 aceitável;
0,6 questionável; 0,5 pobre; abaixo de 0,5 inaceitável. Com menos de 30 respostas o alfa fica instável e o
programa avisa. Um alfa muito baixo pode indicar uma pergunta invertida que não foi marcada: veja a
coluna <i>Excluir aumenta α?</i> na aba <b>Alfa por pergunta</b>.</p>

<h3>Proposições</h3>
<p>A coluna <b>Leitura</b> junta o grau de concordância de cada frase (nos termos do Quadro 1) com a coerência
dela no fator (correlação item-total corrigida de 0,30 ou mais).</p>

<h2>5. Onde ficam os dados</h2>
<ul>
<li>As análises ficam em <b>Documentos\\Certeza &amp; Alfa</b>, uma pasta por análise, com uma cópia da
planilha e as escolhas feitas.</li>
<li><b>Ética em pesquisa / LGPD:</b> quando a pesquisa terminar, apague as análises (ícone da lixeira) e
esvazie a Lixeira do Windows. Um arquivo .certeza leva as respostas dos participantes: envie só para quem
pode ver esses dados.</li>
</ul>

<h2>6. Sobre</h2>
<p><b>{NOME_PROGRAMA}</b>, versão {VERSAO}.<br>Autoria: {autoria}.</p>
<p><b>Referências</b></p>
<p>SANCHES, C.; MEIRELES, M.; DE SORDI, J. O. Análise qualitativa por meio da lógica paraconsistente:
método de interpretação e síntese de informação obtida por escalas Likert. In: III EnEPQ, João Pessoa, 2011.<br>
DAVIS, J. Levantamento de dados em sociologia. Rio de Janeiro: Zahar, 1976.<br>
CRONBACH, L. J. Coefficient alpha and the internal structure of tests. Psychometrika, v. 16, n. 3, 1951.<br>
GEORGE, D.; MALLERY, P. SPSS for Windows step by step. 4. ed. Boston: Allyn &amp; Bacon, 2003.</p>
<p><b>Licença</b></p>
{_licenca()}
<p>Feito com Python, PySide6 (LGPL), pandas, NumPy, SciPy, openpyxl e matplotlib, todos de software livre.</p>
"""


def salvar_pdf(caminho):
    """Grava o manual em PDF: a versão diagramada que vem com o programa ou, se faltar, uma gerada agora."""
    try:
        if MANUAL_PDF.exists():
            shutil.copyfile(MANUAL_PDF, caminho)
        else:
            _gerar_pdf(caminho)
    except OSError:
        raise ErroUsuario("Não consegui salvar o manual em PDF nesse lugar. Escolha outra pasta e tente de novo.")
    if not Path(caminho).exists():
        raise ErroUsuario("Não consegui salvar o manual em PDF. Escolha outra pasta e tente de novo.")


def _gerar_pdf(caminho):
    """Gera o PDF (A4) a partir do texto da janela, com as mesmas imagens."""
    escritor = QPdfWriter(str(caminho))
    escritor.setPageSize(QPageSize(QPageSize.A4))
    escritor.setPageMargins(QMarginsF(15, 15, 15, 15), QPageLayout.Millimeter)
    escritor.setResolution(96)
    escritor.setTitle(f"{NOME_PROGRAMA} — como usar")
    escritor.setCreator(NOME_PROGRAMA)
    doc = QTextDocument()
    doc.setHtml(html_do_manual(largura_imagem=620))
    doc.setPageSize(QSizeF(escritor.width(), escritor.height()))
    doc.print_(escritor)


LARGURA_NA_JANELA = 720


class _TextoComImagensSuaves(QTextBrowser):
    """Reduz os prints com suavização. Sem isto, o Qt encolhe a imagem pulando pixels: as linhas
    finas (como as grades da planilha de exemplo) somem e as letras ficam serrilhadas."""

    def loadResource(self, tipo, url):
        if tipo == QTextDocument.ImageResource and url.isLocalFile():
            imagem = QImage(url.toLocalFile())
            if not imagem.isNull():
                escala = self.devicePixelRatioF()
                largura = int(LARGURA_NA_JANELA * escala)
                if imagem.width() > largura:
                    imagem = imagem.scaledToWidth(largura, Qt.SmoothTransformation)
                imagem.setDevicePixelRatio(escala)
                return imagem
        return super().loadResource(tipo, url)


class DialogoComoUsar(QDialog):
    """Janela "Como usar" com o manual e o botão para salvar em PDF."""

    def __init__(self, pai=None):
        super().__init__(pai)
        self.setWindowTitle(f"Como usar o {NOME_PROGRAMA}")
        self.texto = _TextoComImagensSuaves()
        self.texto.setOpenExternalLinks(False)  # nada abre a internet
        self.texto.setHtml(html_do_manual(LARGURA_NA_JANELA))
        btn_pdf = com_icone(QPushButton("Salvar manual em PDF"), "baixar")
        btn_pdf.clicked.connect(self.salvar)
        btn_fechar = QPushButton("Fechar")
        btn_fechar.clicked.connect(self.accept)
        botoes = QHBoxLayout()
        botoes.addWidget(btn_pdf)
        botoes.addStretch()
        botoes.addWidget(btn_fechar)
        layout = QVBoxLayout(self)
        layout.addWidget(self.texto, 1)
        layout.addLayout(botoes)
        self.resize(900, 700)

    def salvar(self):
        pasta = QStandardPaths.writableLocation(QStandardPaths.DocumentsLocation)
        caminho, _ = QFileDialog.getSaveFileName(
            self, "Salvar manual em PDF", str(Path(pasta) / "Manual Certeza & Alfa.pdf"), "PDF (*.pdf)")
        if not caminho:
            return
        if not caminho.lower().endswith(".pdf"):
            caminho += ".pdf"
        salvar_pdf(caminho)
        QMessageBox.information(self, "Arquivo salvo", f"O manual foi salvo em:\n{caminho}")
