"""Tipos da linguagem Fluxo e tabela de símbolos."""


class Tipo:
    basico = False

    def __eq__(self, outro):
        return self is outro

    def __hash__(self):
        return id(self)


class _Basico(Tipo):
    basico = True

    def __init__(self, nome):
        self.nome = nome

    def __str__(self):
        return self.nome


INTEIRO = _Basico("inteiro")
REAL = _Basico("real")
TEXTO = _Basico("texto")
LOGICO = _Basico("logico")
NADA = _Basico("nada")      # "tipo" de uma receita sem 'dá'
NADA.basico = False
ERRO = _Basico("erro")      # já houve erro nesta expressão: evita erros em cascata
ERRO.basico = False


class Lista(Tipo):
    """lista de N tipo. tamanho None = parâmetro que aceita lista de qualquer tamanho."""

    def __init__(self, tamanho, elem):
        self.tamanho = tamanho
        self.elem = elem

    def __eq__(self, outro):
        return (isinstance(outro, Lista) and self.tamanho == outro.tamanho
                and self.elem == outro.elem)

    def __hash__(self):
        return hash(("lista", self.tamanho, self.elem))

    def __str__(self):
        tam = f"{self.tamanho} " if self.tamanho is not None else ""
        return f"lista de {tam}{self.elem}"


class Molde(Tipo):
    def __init__(self, nome, linha):
        self.nome = nome
        self.linha = linha
        self.campos = {}        # nome -> tipo, na ordem de declaração

    def __str__(self):
        return self.nome


class Receita:
    def __init__(self, nome, params, retorno, nativa=False):
        self.nome = nome
        self.params = params        # [(nome, tipo)]
        self.retorno = retorno      # tipo básico ou NADA
        self.nativa = nativa
        self.ctx = None


def numerico(t):
    return t is INTEIRO or t is REAL


def aceita(destino, valor):
    """O valor 'valor' pode ir para um lugar do tipo 'destino'? (inteiro -> real pode)"""
    if destino is ERRO or valor is ERRO:
        return True
    if destino is valor:
        return True
    if destino is REAL and valor is INTEIRO:
        return True
    return False


def aceita_parametro(param, arg):
    """Listas e moldes vão por referência: o tipo tem de ser o mesmo, mas um parâmetro
    'lista de real' (sem tamanho) aceita lista de real de qualquer tamanho."""
    if param is ERRO or arg is ERRO:
        return True
    if isinstance(param, Lista):
        if not isinstance(arg, Lista):
            return False
        if param.tamanho is not None and param.tamanho != arg.tamanho:
            return False
        return _mesmo_elemento(param.elem, arg.elem)
    if isinstance(param, Molde):
        return param is arg
    return aceita(param, arg)


def _mesmo_elemento(p, a):
    if isinstance(p, Lista):
        return (isinstance(a, Lista) and (p.tamanho is None or p.tamanho == a.tamanho)
                and _mesmo_elemento(p.elem, a.elem))
    return p is a


class Simbolo:
    """Uma variável, parâmetro ou constante."""

    def __init__(self, nome, tipo, tipo_simbolo, linha):
        self.nome = nome
        self.tipo = tipo
        self.tipo_simbolo = tipo_simbolo   # 'global', 'local', 'parametro' ou 'constante'
        self.linha = linha
        self.slot = None                   # posição na pilha de locais da JVM
        self.expr_constante = None         # constantes: a expressão (é recalculada onde é usada)
        self.valor_constante = None        # constantes inteiras: o valor (para tamanhos de lista)

    @property
    def e_global(self):
        return self.tipo_simbolo == "global"

    @property
    def e_constante(self):
        return self.tipo_simbolo == "constante"


class Escopo:
    """Tabela de símbolos de um bloco, ligada ao bloco de fora."""

    def __init__(self, pai=None):
        self.pai = pai
        self.simbolos = {}

    def local(self, nome):
        return self.simbolos.get(nome)

    def buscar(self, nome):
        escopo = self
        while escopo is not None:
            if nome in escopo.simbolos:
                return escopo.simbolos[nome]
            escopo = escopo.pai
        return None

    def declarar(self, simbolo):
        self.simbolos[simbolo.nome] = simbolo
        return simbolo
