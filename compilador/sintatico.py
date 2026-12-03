"""Análise léxica e sintática com o ANTLR, trocando as mensagens em inglês do ANTLR
por mensagens em português com a linha do erro."""
from antlr4 import CommonTokenStream, InputStream, Token
from antlr4.error.ErrorStrategy import DefaultErrorStrategy
from antlr4.error.ErrorListener import ErrorListener

from .erros import ErroCompilacao, primeiro
from .gerado.FluxoLexer import FluxoLexer
from .gerado.FluxoParser import FluxoParser

# como cada token aparece numa mensagem de "esperado ..."
_NOMES_ESPECIAIS = {
    FluxoLexer.INT_LIT: "um número inteiro",
    FluxoLexer.REAL_LIT: "um número real",
    FluxoLexer.TEXTO_LIT: "um texto",
    FluxoLexer.ID: "um nome",
    FluxoLexer.NL: "fim de linha",
    Token.EOF: "fim do arquivo",
}


def nome_token(tipo):
    if tipo in _NOMES_ESPECIAIS:
        return _NOMES_ESPECIAIS[tipo]
    literal = FluxoLexer.literalNames[tipo] if 0 < tipo < len(FluxoLexer.literalNames) else None
    if literal and literal != "<INVALID>":
        return literal
    return FluxoLexer.symbolicNames[tipo].lower()


def descrever(token):
    """O que foi encontrado: 'fim de linha', 'fim do arquivo' ou o próprio texto."""
    if token.type == Token.EOF:
        return "fim do arquivo"
    if token.type == FluxoLexer.NL:
        return "fim de linha"
    return f"'{token.text}'"


def lista_esperados(tipos):
    nomes = sorted({nome_token(t) for t in tipos})
    if not nomes:
        return None
    if len(nomes) > 4:
        return None
    if len(nomes) == 1:
        return nomes[0]
    return ", ".join(nomes[:-1]) + " ou " + nomes[-1]


class EstrategiaPortugues(DefaultErrorStrategy):
    """Mantém a recuperação de erros do ANTLR, mas guarda só o primeiro erro, já com a
    mensagem em português."""

    def __init__(self):
        super().__init__()
        self.erros = []

    def _registrar(self, token, mensagem):
        self.erros.append(ErroCompilacao("sintático", token.line, mensagem))

    @staticmethod
    def _inicio_invalido(recognizer, token):
        """Mensagem para uma linha que já começa com algo que não inicia um comando."""
        if token.type in (Token.EOF, FluxoLexer.NL, FluxoLexer.FIM):
            return None
        i = token.tokenIndex
        if i > 0 and recognizer.getTokenStream().get(i - 1).type != FluxoLexer.NL:
            return None
        if token.type == FluxoLexer.SENAO:
            return "'senao' sem um 'quando' aberto antes dele"
        if token.type in (FluxoLexer.INTEIRO, FluxoLexer.REAL, FluxoLexer.TEXTO,
                          FluxoLexer.LOGICO, FluxoLexer.LISTA):
            return (f"'{token.text}' é um tipo e não pode começar um comando "
                    f"(para declarar escreva 'nome: {token.text}')")
        return f"um comando não pode começar com {descrever(token)}"

    @staticmethod
    def _declaracao_estilo_c(recognizer, token):
        """Linha que começa com um tipo seguido de um nome, como em 'real preco'."""
        tipos = (FluxoLexer.INTEIRO, FluxoLexer.REAL, FluxoLexer.TEXTO, FluxoLexer.LOGICO)
        if token.type not in tipos:
            return EstrategiaPortugues._inicio_invalido(recognizer, token)
        fluxo = recognizer.getTokenStream()
        i = token.tokenIndex
        if i > 0 and fluxo.get(i - 1).type != FluxoLexer.NL:
            return None
        seguinte = fluxo.get(i + 1)
        if seguinte.type != FluxoLexer.ID:
            return EstrategiaPortugues._inicio_invalido(recognizer, token)
        return (f"para declarar escreva o nome antes do tipo: "
                f"'{seguinte.text}: {token.text}'")

    def _esperados(self, recognizer):
        return [t for t in recognizer.getExpectedTokens() if t != Token.EPSILON]

    # faltou um token que dava para "inserir" (ex.: o 'faz' depois da condição)
    def reportMissingToken(self, recognizer):
        if self.inErrorRecoveryMode(recognizer):
            return
        self.beginErrorCondition(recognizer)
        atual = recognizer.getCurrentToken()
        esperados = self._esperados(recognizer)
        self._registrar(atual, self._mensagem_falta(recognizer, esperados, atual))

    # sobrou um token (ex.: um ')' a mais)
    def reportUnwantedToken(self, recognizer):
        if self.inErrorRecoveryMode(recognizer):
            return
        self.beginErrorCondition(recognizer)
        atual = recognizer.getCurrentToken()
        dica = self._declaracao_estilo_c(recognizer, atual)
        if dica:
            self._registrar(atual, dica)
            return
        esperados = lista_esperados(self._esperados(recognizer))
        msg = f"{descrever(atual)} não era esperado aqui"
        if esperados:
            msg += f" (esperado {esperados})"
        self._registrar(atual, msg)

    def reportInputMismatch(self, recognizer, e):
        atual = e.offendingToken
        esperados = [t for t in e.getExpectedTokens() if t != Token.EPSILON]
        self._registrar(atual, self._mensagem_falta(recognizer, esperados, atual))

    def reportNoViableAlternative(self, recognizer, e):
        atual = e.offendingToken
        dica = self._declaracao_estilo_c(recognizer, e.startToken)
        if dica:
            self._registrar(e.startToken, dica)
            return
        if atual.type == FluxoLexer.NL and e.startToken.type != FluxoLexer.NL:
            msg = f"comando incompleto: a linha terminou depois de '{e.startToken.text}'"
        else:
            msg = f"comando inválido perto de {descrever(atual)}"
        self._registrar(atual, msg)

    def reportFailedPredicate(self, recognizer, e):
        self._registrar(e.offendingToken, f"comando inválido perto de {descrever(e.offendingToken)}")

    def _mensagem_falta(self, recognizer, esperados, atual):
        dica = self._declaracao_estilo_c(recognizer, atual)
        if dica:
            return dica
        ctx = recognizer._ctx
        if FluxoLexer.FAZ in esperados and len(esperados) <= 2 and self._em_condicao(ctx):
            return "esperado 'faz' depois da condição"
        if FluxoLexer.FIM in esperados and atual.type == Token.EOF:
            inicio = self._bloco_aberto(ctx)
            if inicio is not None:
                return f"o bloco aberto na linha {inicio} não foi fechado com 'fim'"
            return "esperado 'fim' para fechar o bloco"
        if FluxoLexer.SETA in esperados and len(esperados) == 1:
            return ("esperado '->' (a atribuição é escrita 'valor -> alvo'; "
                    "o sinal '=' só compara)")
        texto = lista_esperados(esperados)
        if texto:
            return f"esperado {texto}, mas foi encontrado {descrever(atual)}"
        return f"{descrever(atual)} não era esperado aqui"

    @staticmethod
    def _em_condicao(ctx):
        while ctx is not None:
            if isinstance(ctx, FluxoParser.CondicionalContext):
                return True
            if isinstance(ctx, FluxoParser.CicloContext):
                return isinstance(ctx.cabecalho(), FluxoParser.CicloEnquantoContext)
            if isinstance(ctx, (FluxoParser.CicloContadorContext, FluxoParser.CicloCadaContext)):
                return False
            if isinstance(ctx, FluxoParser.CicloEnquantoContext):
                return True
            ctx = ctx.parentCtx
        return False

    @staticmethod
    def _bloco_aberto(ctx):
        """Linha onde começou o bloco mais interno que ainda não foi fechado."""
        blocos = (FluxoParser.CondicionalContext, FluxoParser.CicloContext,
                  FluxoParser.ReceitaContext, FluxoParser.MoldeContext)
        while ctx is not None:
            if isinstance(ctx, blocos):
                return ctx.start.line
            ctx = ctx.parentCtx
        return None


class _Silencioso(ErrorListener):
    """O ANTLR imprime erros no console por padrão; aqui eles já foram registrados."""


def analisar(codigo):
    """Faz a análise léxica e sintática. Devolve (árvore, tokens) ou lança
    ErroCompilacao com o primeiro erro encontrado."""
    lexer = FluxoLexer(InputStream(codigo))
    lexer.removeErrorListeners()
    tokens = CommonTokenStream(lexer)
    tokens.fill()

    erros = []
    for t in tokens.tokens:
        if t.type == FluxoLexer.SIMBOLO_INVALIDO:
            erros.append(ErroCompilacao("léxico", t.line, f"símbolo inválido '{t.text}'"))
            break
        if t.type == FluxoLexer.TEXTO_ABERTO:
            erros.append(ErroCompilacao("léxico", t.line, "texto não foi fechado com aspas"))
            break
        if t.type == FluxoLexer.INT_LIT and int(t.text) > 2**31 - 1:
            erros.append(ErroCompilacao(
                "léxico", t.line, f"o número {t.text} é grande demais para um inteiro"))
            break

    parser = FluxoParser(tokens)
    parser.removeErrorListeners()
    parser.addErrorListener(_Silencioso())
    estrategia = EstrategiaPortugues()
    parser._errHandler = estrategia
    arvore = parser.programa()

    # no mesmo ponto, o erro léxico vem antes do sintático que ele provoca
    erros += estrategia.erros[:1]
    erro = primeiro(erros)
    if erro is not None:
        raise erro
    return arvore, tokens
