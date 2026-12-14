"""Erros com mensagem pronta para o usuário."""


class ErroUsuario(Exception):
    """Problema nos dados ou na configuração que o próprio usuário consegue resolver.

    A mensagem já vem escrita em português simples, dizendo o que aconteceu e o que fazer,
    e pode ser mostrada diretamente na tela.
    """
