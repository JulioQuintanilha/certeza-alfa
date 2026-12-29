<div align="center">

<img src="docs/logo.png" width="110" alt="Ícone do Certeza & Alfa">

# Certeza & Alfa

**Analise questionários Likert por lógica paraconsistente e alfa de Cronbach, sem programar.**

![Versão](https://img.shields.io/badge/vers%C3%A3o-1.0.0-2563eb)
![Windows](https://img.shields.io/badge/plataforma-Windows-2563eb)
![Offline](https://img.shields.io/badge/funciona-100%25%20offline-15803d)
[![Licença](https://img.shields.io/badge/licen%C3%A7a-GPL--3.0-b45309)](LICENSE)
[![DOI](https://img.shields.io/badge/DOI-10.5281%2Fzenodo.25765320-2563eb)](https://doi.org/10.5281/zenodo.25765320)

### [⬇ Baixar para Windows](https://github.com/JulioQuintanilha/certeza-alfa/releases/latest)

Grátis e de código aberto. Não precisa instalar o Python nem ter senha de administrador.

<img src="recursos/manual/resultados.png" width="80%" alt="Tela de resultados, com o resumo de cada grupo em frases simples">

</div>

## O que ele faz

Você abre a planilha de respostas (a que o Google Forms exporta, por exemplo), segue seis etapas na tela e recebe os resultados prontos. O programa responde a duas perguntas:

| Pergunta | Método | O que você recebe |
|---|---|---|
| **As pessoas concordam com as afirmações?** | Grau de certeza, pela lógica paraconsistente (Sanches, Meireles e De Sordi, 2011) | Grau de certeza e de contradição de cada grupo e fator, com o gráfico QUPC |
| **As perguntas de um fator medem a mesma coisa?** | Alfa de Cronbach | Alfa por fator, com intervalo de confiança, e o efeito de retirar cada pergunta |

Foi feito para pesquisadores e estudantes de Direito e de ciências humanas que usam questionários com **escala Likert de 5 pontos**.

- **Frases simples antes dos números.** O resumo diz o que os resultados significam, e cada número técnico tem um **?** que o explica.
- **Privacidade.** Tudo roda no seu computador. As respostas dos participantes não são enviadas para a internet.
- **Resultados para levar.** Relatório em Excel e gráfico em imagem.
- **Cálculos conferidos.** Os testes automáticos comparam o programa com o exemplo resolvido do artigo e com o notebook que deu origem a ele.

## Veja por dentro

| Monte os fatores marcando as perguntas | Veja cada fator no gráfico QUPC |
|:---:|:---:|
| <img src="recursos/manual/fatores.png" alt="Etapa de fatores"> | <img src="recursos/manual/grafico.png" alt="Gráfico QUPC de dois grupos"> |
| **Separe os respondentes em grupos** | **Guarde todas as suas análises** |
| <img src="recursos/manual/grupos.png" alt="Etapa de grupos"> | <img src="recursos/manual/inicio.png" alt="Tela Minhas análises"> |

## Comece em 3 passos

1. **[Baixe o instalador](https://github.com/JulioQuintanilha/certeza-alfa/releases/latest)** (`Instalar_CertezaAlfa_1.0.0.exe`) e siga as telas.
2. **Abra uma planilha.** Para experimentar, use uma destas, com respostas **fictícias**:

   | Planilha | Conteúdo | Fatores (colunas) | Invertidas |
   |---|---|---|---|
   | [Ensino remoto](exemplos/planilha_ficticia_ensino_remoto.xlsx) | 60 respostas de estudantes e professores | D:H, I:L, M:Q e R:U | O |
   | [Juizado Especial Cível](exemplos/planilha_ficticia_juizado_numeros.xlsx) | 140 respostas de autores, réus e advogados | D:H, I:L e M:Q | G e K |

3. **Siga as etapas** até os resultados. Se tiver dúvida, veja o [manual com imagens (PDF)](recursos/manual/manual.pdf).

## Como citar

> QUINTANILHA NETO, Júlio César Maldonado; WATANABE, Carolina Yukari Veludo. **Certeza & Alfa**: software livre para análise de escalas Likert por lógica paraconsistente e alfa de Cronbach. Versão 1.0.0. Porto Velho: Universidade Federal de Rondônia, 2026. DOI: [10.5281/zenodo.25765320](https://doi.org/10.5281/zenodo.25765320). Disponível em: https://github.com/JulioQuintanilha/certeza-alfa.

---

## Documentação completa

- [Para quem só vai usar o programa](#para-quem-só-vai-usar-o-programa)
- [Onde ficam os dados](#onde-ficam-os-dados)
- [Método e referências](#método-e-referências)
- [Problemas comuns](#problemas-comuns)
- [Como gerar o programa (.exe) e o instalador](#como-gerar-o-programa-exe-e-o-instalador)
- [Como distribuir](#como-distribuir)
- [Para quem vai mexer no código](#para-quem-vai-mexer-no-código)
- [Licença e autoria](#licença-e-autoria)

## Para quem só vai usar o programa

1. Baixe o **`Instalar_CertezaAlfa_1.0.0.exe`** na [página de downloads](https://github.com/JulioQuintanilha/certeza-alfa/releases/latest), clique duas vezes nele e siga as telas (Avançar → Instalar). Não precisa de senha de administrador.
   *Recebeu de alguém um `CertezaAlfa.zip` em vez do instalador? Clique com o botão direito nele, escolha **Extrair tudo** e abra o `CertezaAlfa.exe` de dentro da pasta.*
2. Abra o **Certeza & Alfa** pelo menu Iniciar ou pelo atalho da área de trabalho.
3. Na primeira vez, o Windows pode mostrar o aviso *"O Windows protegeu o computador"*. Clique em **Mais informações** e depois em **Executar assim mesmo**. O aviso aparece porque o programa é novo e não tem uma assinatura digital paga, não porque tem algum problema.
4. Siga as telas. Em **Minhas análises**, o botão **Como usar** (embaixo, ao lado de **Abrir a pasta das análises**) abre o manual completo, com imagens, que também pode ser salvo em PDF.

| Etapa | O que fazer |
|---|---|
| Minhas análises | Clique em **Nova análise**, ou clique duas vezes numa análise já feita para abri-la. |
| 1. Abrir planilha | Escolha o arquivo `.xlsx` ou `.csv` com as respostas, por exemplo o exportado pelo Google Forms. |
| 2. Grupos | Diga se os respondentes devem ser separados em grupos, por exemplo servidores e gestores. |
| 3. Fatores | Crie os fatores e marque as perguntas de cada um. Dica: marque a primeira e a última pergunta do fator e clique em **Marcar intervalo** (ou use **Marcar todas** para pegar todas as perguntas que sobraram). |
| 4. Invertidas | Só marque as frases escritas "ao contrário". Na dúvida, não marque nada. |
| 5. Combinação | Deixe a opção recomendada, que é a combinação padrão do artigo. |
| 6. Resultados | Comece pela aba **Resumo**, com as frases; depois veja o gráfico e as tabelas. Para levar os resultados para fora do programa, use **Baixar resultados**, no alto da tela. |

- **Em *Minhas análises*,** passe o mouse sobre uma análise para ver os ícones. Cada ação pede confirmação antes:

  | Ícone | Ação | Atalho |
  |---|---|---|
  | lápis | Renomear | F2 |
  | duas folhas | Duplicar (fazer uma cópia) | — |
  | seta para baixo | Baixar a análise num arquivo `.certeza` | — |
  | lixeira | Apagar (vai para a Lixeira do Windows) | Delete |

  O botão direito do mouse mostra as mesmas opções. Para abrir, clique duas vezes ou aperte Enter.
- **Importar análise** traz para o programa um arquivo `.certeza` baixado em outro computador, com a planilha e todas as escolhas. Assim dá para mandar a análise inteira para a orientadora, por exemplo.
- Cada número técnico tem um **?** ao lado, que explica em uma frase o que ele significa.
- No alto da tela ficam as etapas. Clique numa etapa já feita para voltar direto a ela.
- As tabelas mostram primeiro só as colunas principais. Marque **Mostrar todas as colunas** para ver o resto. O relatório em Excel sempre traz todas.
- **Tema escuro:** na primeira vez, o programa segue o modo claro ou escuro do Windows. Para trocar, use o botão da lua (ou do sol) em **Minhas análises**, ao lado de **Importar análise**; a escolha fica guardada.
- **Teclado:** dá para fazer tudo sem mouse. Tab passa pelos botões na ordem da tela, Espaço marca e desmarca, e Enter aperta o botão em destaque.

## Onde ficam os dados

| O quê | Onde | Para quê |
|---|---|---|
| Análises salvas | `Documentos\Certeza & Alfa\` (uma pasta por análise) | Reabrir depois, como uma biblioteca. Cada pasta tem uma **cópia da planilha de respostas** e as escolhas feitas nas etapas. |
| Registro de erros | `%LOCALAPPDATA%\CertezaAlfa\registro_de_erros.log` | Ajudar quem dá suporte, se algo inesperado acontecer. Guarda só detalhes técnicos, não as respostas. |
| Tema escolhido | Registro do Windows (`HKEY_CURRENT_USER\Software\CertezaAlfa`) | Lembrar se o programa usa o tema claro ou o escuro. |

- **Salvamento automático:** a análise é salva sozinha a cada **Avançar**, ao clicar em **Minhas análises** e ao fechar o programa. Os resultados não são gravados: são recalculados ao reabrir, em menos de um segundo.
- **Ética em pesquisa / LGPD:** as cópias das planilhas ficam numa pasta visível de propósito. Quando a pesquisa terminar, apague as análises pelo botão **Apagar** em *Minhas análises* e **esvazie a Lixeira**, ou apague a pasta `Documentos\Certeza & Alfa`. Apagar uma análise não mexe na planilha original nem nos relatórios que você baixou.
- **Apagar vai para a Lixeira:** se apagar uma análise por engano, recupere-a pela Lixeira do Windows.
- **Arquivos `.certeza` levam as respostas:** uma análise baixada contém a cópia da planilha com as respostas dos participantes. Envie só para quem pode ver esses dados.

## Método e referências

**Grau de certeza (lógica paraconsistente).** Para cada fator, μ1 é a proporção de respostas concordantes e μ2 a de discordantes, e as respostas neutras contam metade para cada lado. Os fatores são combinados por uma rede de conectivos OR (maior valor) e AND (menor valor). Daí saem o grau de certeza G1 = μ1 − μ2 e o grau de contradição G2 = μ1 + μ2 − 1, normalizados por (valor + 1) / 2 e interpretados pelo Quadro 2 do artigo.

**Alfa de Cronbach.** Calculado por fator, com intervalo de confiança de 95% (Feldt), alfa padronizado, correlação item-total corrigida e alfa se o item for excluído. A interpretação segue George e Mallery (2003). Com menos de 30 respostas, o programa avisa que o alfa fica instável.

- SANCHES, C.; MEIRELES, M.; DE SORDI, J. O. Análise qualitativa por meio da lógica paraconsistente: método de interpretação e síntese de informação obtida por escalas Likert. In: III Encontro de Ensino e Pesquisa em Administração e Contabilidade (EnEPQ), João Pessoa, 2011.
- DA COSTA, N. C.; ABE, J. M.; MUROLO, A. C.; SILVA FILHO, J. I.; LEITE, C. F. S. *Lógica paraconsistente anotada*. São Paulo: Atlas, 1999.
- DAVIS, J. *Levantamento de dados em sociologia*. Rio de Janeiro: Zahar, 1976.
- MACNAUGHTON, R. T. Numbers, scales and qualitative research. *Lancet*, n. 347, p. 1099-1100, 1996.
- WILDER Jr., J. W. *New concepts in technical trading systems*. Nova York: Trend Research, 1981.
- CRONBACH, L. J. Coefficient alpha and the internal structure of tests. *Psychometrika*, v. 16, n. 3, p. 297-334, 1951.
- FELDT, L. S. The approximate sampling distribution of Kuder-Richardson reliability coefficient twenty. *Psychometrika*, v. 30, n. 3, p. 357-370, 1965.
- GEORGE, D.; MALLERY, P. *SPSS for Windows step by step: a simple guide and reference*. 4. ed. Boston: Allyn & Bacon, 2003.

## Problemas comuns

| Problema | O que fazer |
|---|---|
| "O Windows protegeu o computador" | **Mais informações → Executar assim mesmo**. Veja o passo 3 em [Para quem só vai usar](#para-quem-só-vai-usar-o-programa). |
| O antivírus bloqueou o programa | Isso acontece com programas novos sem assinatura digital. Libere a pasta `CertezaAlfa` no antivírus ou peça ajuda ao suporte de TI. |
| O programa demora a abrir na primeira vez | É normal: na primeira vez o Windows prepara as fontes do gráfico. Das próximas vezes abre mais rápido. |
| `build.bat`: "O Python nao foi encontrado" | Instale o Python marcando **"Add python.exe to PATH"** e abra o `build.bat` de novo. |
| `build.bat` falhou no PyInstaller | Se a mensagem falar da versão do Python, instale o **Python 3.13**, que é bem testado com o PyInstaller, e rode o `build.bat` de novo. |
| Apareceu "Algo inesperado aconteceu" | O programa continua aberto. Envie o arquivo `%LOCALAPPDATA%\CertezaAlfa\registro_de_erros.log` para quem cuida do programa. Para achá-lo, cole esse endereço na barra do Explorador. |

## Como gerar o programa (.exe) e o instalador

Isto é feito **uma vez**, por quem vai distribuir o programa. Quem só vai usar não precisa fazer nada disso.

1. **Instale o Python 3.11 ou mais novo** pelo site [python.org](https://www.python.org/downloads/).
   Na primeira tela do instalador, marque **"Add python.exe to PATH"**.
2. **Instale o Inno Setup 6** (gratuito) pelo site [jrsoftware.org](https://jrsoftware.org/isdl.php). Ele só é usado para montar o instalador; quem instala o programa não precisa dele.
3. **Baixe esta pasta do projeto** e descompacte, se ela vier em `.zip`.
4. **Clique duas vezes em `build.bat`.** Uma janela preta vai:
   1. instalar as bibliotecas, o que leva alguns minutos na primeira vez;
   2. rodar os testes, que conferem os cálculos com o artigo e com o notebook original. **Se algum teste falhar, o programa não é gerado**, para não distribuir cálculos errados;
   3. gerar o programa com o PyInstaller, na pasta `dist\CertezaAlfa`;
   4. gerar o instalador com o Inno Setup.
5. No fim, a pasta **`instalador`** abre sozinha, com o **`Instalar_CertezaAlfa_1.0.0.exe`** dentro.

Sem o Inno Setup, o `build.bat` gera só a pasta `dist\CertezaAlfa` e avisa como ter o instalador.

O instalador não pede senha de administrador: instala só para o usuário, em `%LOCALAPPDATA%\Programs\Certeza & Alfa`. Ele mostra a licença (arquivo `LICENSE`), cria o atalho no menu Iniciar e pode ser desinstalado pelas Configurações do Windows. **Desinstalar não apaga as análises** salvas em `Documentos\Certeza & Alfa`.

## Como distribuir

1. Envie o **`Instalar_CertezaAlfa_1.0.0.exe`**: por e-mail, se couber, pelo Google Drive, por pendrive etc. No GitHub, anexe-o a uma *Release* (o instalador não vai no repositório).
2. Quem recebe segue os passos de [Para quem só vai usar o programa](#para-quem-só-vai-usar-o-programa).

Sem o instalador, dá para mandar a pasta inteira: clique com o botão direito em `dist\CertezaAlfa`, escolha **Enviar para → Pasta compactada** e envie o `.zip`.

## Para quem vai mexer no código

### Rodar sem gerar o .exe

Abra o terminal na pasta do projeto: na barra de endereço do Explorador, digite `cmd` e aperte Enter. Depois rode:

```bat
python -m pip install -r requirements.txt
python main.py
```

### Rodar os testes

```bat
python -m unittest discover -s testes -v
```

Os testes conferem:
- o exemplo resolvido do artigo (G1 = 0,2117; G2 = −0,0617; G1n = 0,6059; G2n = 0,4692) e a Tabela 1 do artigo inteira;
- todas as tabelas do programa contra o **notebook original** (`testes/dados/notebook_original.ipynb`, com nomes de grupos e fatores genéricos) na planilha de exemplo, com diferença máxima de 0,0001. As respostas dessa planilha são **fictícias**: têm a mesma estrutura de um questionário real, mas nenhum dado de pessoas reais;
- planilhas com problema (células vazias, texto inesperado, coluna errada, arquivo corrompido), que precisam virar uma mensagem clara e nunca um erro técnico;
- a interface inteira, percorrida como um usuário faria;
- o design: contraste das cores nos dois temas (WCAG 2.2), foco do teclado visível em todo tipo de botão, ordem do Tab e clique no texto das perguntas.

Se o notebook original mudar, gere a referência de novo com `python testes/gerar_referencia.py`.

### Atualizar o manual

O botão **Salvar manual em PDF** entrega o arquivo `recursos/manual/manual.pdf`. Para mudar o manual: edite `docs/Manual Certeza & Alfa.docx`, salve-o em PDF (no Word: *Arquivo → Salvar como → PDF*) e substitua o `recursos/manual/manual.pdf`. O texto da janela **Como usar** fica em `interface/manual.py`; mantenha os dois com o mesmo conteúdo.

### Estrutura das pastas

```
main.py             abre o programa
nucleo/             só cálculo e arquivos, sem nada de interface
  leitura.py        abrir .xlsx/.csv, texto da pergunta, texto → número
  grau_certeza.py   lógica paraconsistente (Parte A do notebook)
  alfa.py           alfa de Cronbach (Parte B)
  proposicoes.py    concordância × consistência (Parte C)
  rede_logica.py    combinação dos fatores com AND/OR
  interpretacao.py  faixas de Davis e de George & Mallery, frases simples
  analise.py        junta tudo e monta as tabelas
  configuracao.py   grupos, fatores e combinação; salvar/abrir .json
  biblioteca.py     "Minhas análises"
  grafico.py        gráfico QUPC
  relatorio.py      relatório em Excel
interface/          telas (PySide6); estilo.py tem os temas claro e escuro;
                    manual.py é o "Como usar" (e o manual em PDF)
docs/               manual em Word (fonte do PDF que o programa entrega)
testes/             testes automáticos e dados de referência (fictícios)
exemplos/           planilhas fictícias para experimentar o programa
recursos/           ícone, o "✓" das caixinhas e as imagens do manual (recursos/manual)
build.bat           gera o .exe e o instalador
instalador.iss      receita do instalador (Inno Setup)
```

Os cálculos foram extraídos do notebook `grau_certeza_e_alfa.ipynb` **sem alteração** de fórmulas, regras de agregação ou faixas de interpretação. O código é comentado em português.

## Licença e autoria

- **Licença:** [GNU GPL versão 3 (GPL-3.0)](LICENSE). O Certeza & Alfa é software livre: qualquer pessoa pode usar, copiar, estudar e modificar o programa; quem distribuir uma versão modificada precisa distribuí-la também sob a GPL-3.0, com o código-fonte. O programa é distribuído **sem nenhuma garantia**. O `build.bat` coloca o `LICENSE` dentro do programa (seção *Sobre* do **Como usar**) e o instalador o mostra antes de instalar.
- **Autoria:** Júlio César Maldonado Quintanilha Neto e Carolina Yukari Veludo Watanabe (orientadora), Universidade Federal de Rondônia (UNIR). O mesmo texto está em `AUTORIA`, em `nucleo/__init__.py`, e aparece no **Como usar**.
- **Bibliotecas usadas:** Python, PySide6 (LGPL), pandas, NumPy, SciPy, openpyxl, matplotlib e PyInstaller, todas de software livre.
