# Certeza & Alfa — grau de certeza (lógica paraconsistente) e alfa de Cronbach
# Copyright (C) 2026 Júlio César Maldonado Quintanilha Neto e Carolina Yukari Veludo Watanabe
# Universidade Federal de Rondônia (UNIR)
#
# Este programa é software livre: você pode redistribuí-lo e/ou modificá-lo sob os termos da
# Licença Pública Geral GNU, versão 3, publicada pela Free Software Foundation.
# Ele é distribuído na esperança de que seja útil, mas SEM NENHUMA GARANTIA; sem mesmo a garantia
# implícita de COMERCIALIZAÇÃO ou de ADEQUAÇÃO A UM DETERMINADO FIM. Veja o arquivo LICENSE.
"""Certeza & Alfa — ponto de entrada do programa.

Analisa questionários com escala Likert pelo grau de certeza (lógica paraconsistente) e pelo
alfa de Cronbach. Tudo roda no próprio computador: nenhum dado é enviado para a internet.
"""

import sys
from pathlib import Path

# Pasta dos arquivos do programa (dentro do .exe gerado pelo PyInstaller, fica em sys._MEIPASS)
PASTA_PROGRAMA = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))


def _parar(mensagem):
    """Mostra o problema no console e espera, para a janela não fechar antes da leitura."""
    print("\n" + mensagem)
    input("\nPressione Enter para fechar...")
    sys.exit(1)


if sys.version_info < (3, 11):
    _parar(f"Este programa precisa do Python 3.11 ou mais novo, e este computador tem o "
           f"{sys.version.split()[0]}. Instale uma versão nova em python.org.")

try:
    from PySide6.QtGui import QIcon
    from PySide6.QtWidgets import QApplication

    from interface.erros import configurar_log, tratar_excecao
    from interface.janela import Janela
    from nucleo import NOME_PROGRAMA
except ImportError as erro:
    _parar(f"Falta instalar a biblioteca \"{erro.name}\". Abra o terminal nesta pasta e rode:\n\n"
           "    python -m pip install -r requirements.txt\n\n"
           "Depois abra o programa de novo.")


def main():
    configurar_log()
    sys.excepthook = tratar_excecao  # nenhum erro fecha o programa nem mostra mensagem técnica
    app = QApplication(sys.argv)
    app.setApplicationName(NOME_PROGRAMA)
    app.setWindowIcon(QIcon(str(PASTA_PROGRAMA / "recursos" / "icone.ico")))
    app.setStyle("Fusion")
    janela = Janela()  # aplica o tema (claro/escuro) escolhido ou o do Windows
    janela.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
