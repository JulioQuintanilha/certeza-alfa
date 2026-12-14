"""Tratamento de erros: o programa nunca fecha sozinho e nunca mostra mensagem técnica.

- ErroUsuario (problema nos dados ou na configuração): mostra a mensagem dele, que já diz
  o que aconteceu e o que fazer.
- Qualquer outro erro: mostra uma mensagem amigável e grava os detalhes técnicos no arquivo
  de log, para quem for dar suporte.
"""

import logging
import os
import sys
import traceback
from pathlib import Path

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication, QMessageBox

from nucleo import NOME_PROGRAMA
from nucleo.erros import ErroUsuario


def pasta_de_dados():
    """%LOCALAPPDATA%\\CertezaAlfa no Windows; ~/.certeza_alfa nos outros sistemas."""
    base = os.environ.get("LOCALAPPDATA")
    pasta = Path(base) / "CertezaAlfa" if base else Path.home() / ".certeza_alfa"
    pasta.mkdir(parents=True, exist_ok=True)
    return pasta


ARQUIVO_LOG = None


def configurar_log():
    global ARQUIVO_LOG
    try:
        ARQUIVO_LOG = pasta_de_dados() / "registro_de_erros.log"
        logging.basicConfig(filename=ARQUIVO_LOG, encoding="utf-8", level=logging.INFO,
                            format="%(asctime)s %(levelname)s %(message)s")
    except OSError:
        ARQUIVO_LOG = None  # sem log, mas o programa continua funcionando


def avisar(mensagem, titulo="Atenção"):
    QMessageBox.warning(QApplication.activeWindow(), titulo, mensagem)


_mensagem_na_tela = False  # evita abrir uma janela de erro para cada repetição do mesmo erro


def tratar_excecao(tipo, valor, tb):
    """Substitui o sys.excepthook: nenhum erro fecha o programa.

    Esta função nunca pode falhar. A mensagem é mostrada depois que o erro termina
    (QTimer.singleShot), porque o erro pode ter acontecido com a memória de chamadas já
    esgotada, quando não dá para abrir janela nenhuma.
    """
    try:
        if QApplication.instance() is None:
            sys.__excepthook__(tipo, valor, tb)
        elif isinstance(valor, ErroUsuario):
            QTimer.singleShot(0, lambda: avisar(str(valor)))
        else:
            try:
                detalhes = "".join(traceback.format_exception(tipo, valor, tb))
            except BaseException:  # ex.: pilha de chamadas esgotada
                detalhes = repr(valor)
            logging.error("Erro inesperado:\n%s", detalhes)
            QTimer.singleShot(0, _mostrar_erro)
    except BaseException:
        pass


def _mostrar_erro():
    global _mensagem_na_tela
    if _mensagem_na_tela:
        return
    _mensagem_na_tela = True
    try:
        onde = f"\n\nOs detalhes foram gravados em:\n{ARQUIVO_LOG}" if ARQUIVO_LOG else ""
        QMessageBox.critical(QApplication.activeWindow(), NOME_PROGRAMA,
                             "Algo inesperado aconteceu, mas o programa continua aberto. "
                             "Tente fazer a última ação de novo; se o problema continuar, envie o "
                             f"arquivo de registro para quem cuida do programa.{onde}")
    finally:
        _mensagem_na_tela = False
