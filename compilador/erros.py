"""Erros de compilação no formato da especificação:
    Erro <léxico | sintático | semântico> na linha <n>: <descrição>
"""


class ErroCompilacao(Exception):
    def __init__(self, fase, linha, mensagem):
        super().__init__(mensagem)
        self.fase = fase
        self.linha = linha
        self.mensagem = mensagem

    def __str__(self):
        return f"Erro {self.fase} na linha {self.linha}: {self.mensagem}"


def primeiro(erros):
    """O erro que aparece primeiro no código (menor linha; empate fica com o que foi
    encontrado antes)."""
    return min(erros, key=lambda e: e.linha) if erros else None
