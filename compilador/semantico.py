"""
Análise semântica da Fluxo (checagem de tipos e de escopo).

Percorre a árvore do ANTLR com um Visitor. Cada visitXxx de expressão devolve o tipo da
expressão (atributo sintetizado), e as declarações atualizam a tabela de símbolos
(Escopo), que tem um nível global, um por receita e um por bloco (quando, ciclo).

A análise é feita em passadas, para que uma receita possa chamar outra que está mais
abaixo no arquivo:
  1. nomes dos moldes
  2. constantes e variáveis globais, na ordem do arquivo
  3. campos dos moldes
  4. assinaturas das receitas
  5. corpos das receitas

Além de checar, o analisador anota a árvore para o gerador de código:
  tipos[ctx]     tipo de cada expressão
  simbolos[ctx]  símbolo de cada uso/declaração de variável
"""
from .erros import ErroCompilacao
from .gerado.FluxoParser import FluxoParser
from .gerado.FluxoParserVisitor import FluxoParserVisitor
from .tipos import (ERRO, INTEIRO, LOGICO, NADA, REAL, TEXTO, Escopo, Lista, Molde,
                    Receita, Simbolo, aceita, aceita_parametro, numerico)

P = FluxoParser

NATIVAS = ("tamanho", "raiz", "absoluto", "maior", "menor",
           "para_inteiro", "para_real", "para_texto")


def plural(n, palavra):
    return f"{n} {palavra}" if n == 1 else f"{n} {palavra}s"


class AnalisadorSemantico(FluxoParserVisitor):
    def __init__(self):
        super().__init__()
        self.erros = []
        self.moldes = {}                 # nome -> Molde
        self.receitas = {}               # nome -> Receita
        self.globais = Escopo()
        self.escopo = self.globais
        self.variaveis_globais = []      # (Simbolo, ctx da expressão inicial ou None)
        self.tipos = {}
        self.simbolos = {}               # ctx -> Simbolo (ou lista de Simbolo numa declaração)
        self.acessos = {}                # ctx de alvo -> [(tipo do passo, tipo resultante)]
        self.receita_atual = None
        self.ciclos = 0                  # profundidade de ciclos (para interrompe/continua)
        self.em_global = False

    # ------------------------------------------------------------------ util
    def erro(self, token_ou_linha, mensagem, fase="semântico"):
        linha = token_ou_linha if isinstance(token_ou_linha, int) else token_ou_linha.line
        self.erros.append(ErroCompilacao(fase, linha, mensagem))

    def visit(self, tree):
        resultado = super().visit(tree)
        if isinstance(tree, P.ExprContext):
            self.tipos[tree] = resultado
        return resultado

    def _novo_escopo(self):
        self.escopo = Escopo(self.escopo)

    def _fechar_escopo(self):
        self.escopo = self.escopo.pai

    # -------------------------------------------------------------- programa
    def visitPrograma(self, ctx):
        itens = [i.getChild(0) for i in ctx.itemGlobal()]
        moldes = [i for i in itens if isinstance(i, P.MoldeContext)]
        receitas = [i for i in itens if isinstance(i, P.ReceitaContext)]

        for m in moldes:                                       # 1
            nome = m.ID().getText()
            if nome in self.moldes:
                self.erro(m.ID().symbol, f"o molde '{nome}' já foi declarado")
            else:
                self.moldes[nome] = Molde(nome, m.start.line)
        self.em_global = True
        for item in itens:                                     # 2
            if isinstance(item, P.DeclaracaoContext):
                self.visitDeclaracao(item)
            elif isinstance(item, P.ConstanteContext):
                self.visitConstante(item)
        self.em_global = False
        for m in moldes:                                       # 3
            self._campos_do_molde(m)
        self._verificar_ciclos_de_moldes()
        for r in receitas:                                     # 4
            self._assinatura(r)
        for r in receitas:                                     # 5
            self._corpo(r)

        principal = self.receitas.get("principal")
        if principal is None:
            self.erro(1, "o programa precisa ter a receita 'principal()'")
        elif principal.params or principal.retorno is not NADA:
            self.erro(principal.ctx.start, "a receita 'principal' não tem parâmetros nem 'dá'")

    # ----------------------------------------------------------------- tipos
    def tipo(self, ctx, em_parametro=False):
        if isinstance(ctx, P.TipoInteiroContext):
            return INTEIRO
        if isinstance(ctx, P.TipoRealContext):
            return REAL
        if isinstance(ctx, P.TipoTextoContext):
            return TEXTO
        if isinstance(ctx, P.TipoLogicoContext):
            return LOGICO
        if isinstance(ctx, P.TipoMoldeContext):
            nome = ctx.ID().getText()
            if nome not in self.moldes:
                self.erro(ctx.ID().symbol, f"o tipo '{nome}' não foi declarado")
                return ERRO
            return self.moldes[nome]
        # lista de N tipo
        elem = self.tipo(ctx.tipo(), em_parametro)
        tamanho = None
        if ctx.tamanho is None:
            if not em_parametro:
                self.erro(ctx.start, "o tamanho da lista só pode ser omitido em parâmetros")
                return ERRO
        elif ctx.tamanho.type == P.INT_LIT:
            tamanho = int(ctx.tamanho.text)
        else:
            nome = ctx.tamanho.text
            s = self.escopo.buscar(nome)
            if s is None:
                self.erro(ctx.tamanho, f"'{nome}' não foi declarado")
                return ERRO
            if not s.e_constante or s.tipo is not INTEIRO or s.valor_constante is None:
                self.erro(ctx.tamanho, f"o tamanho da lista deve ser um número inteiro ou "
                                       f"uma constante inteira, e '{nome}' não é")
                return ERRO
            tamanho = s.valor_constante
        if tamanho is not None and tamanho < 1:
            self.erro(ctx.start, "o tamanho de uma lista deve ser maior que zero")
            return ERRO
        if elem is ERRO:
            return ERRO
        return Lista(tamanho, elem)

    # ----------------------------------------------------------- declarações
    def _declarar(self, token, nome, tipo, tipo_simbolo):
        if self.escopo.local(nome) is not None:
            self.erro(token, f"'{nome}' já foi declarado neste escopo")
            return None
        return self.escopo.declarar(Simbolo(nome, tipo, tipo_simbolo, token.line))

    # a, b: inteiro vale expr
    def visitDeclaracao(self, ctx):
        tipo = self.tipo(ctx.tipo())
        valor = ctx.expr()
        if valor is not None:
            tv = self._valor_inicial(valor)
            if tipo is not ERRO and not tipo.basico:
                self.erro(ctx.VALE().symbol, f"uma variável do tipo {tipo} não recebe valor "
                                             "com 'vale'; atribua elemento a elemento")
            elif not aceita(tipo, tv):
                self._erro_atribuicao(ctx.VALE().symbol, tv, ctx.ID(0).getText(), tipo)
        simbolos = []
        papel = "global" if self.em_global else "local"
        for id_ in ctx.ID():
            s = self._declarar(id_.symbol, id_.getText(), tipo, papel)
            if s is not None:
                simbolos.append(s)
                if self.em_global:
                    self.variaveis_globais.append((s, valor))
        self.simbolos[ctx] = simbolos

    def _valor_inicial(self, expr):
        if self.em_global and self._tem_chamada_de_receita(expr):
            self.erro(expr.start, "o valor inicial de uma variável global não pode chamar "
                                  "receitas; atribua o valor dentro de uma receita")
        return self.visit(expr)

    def _tem_chamada_de_receita(self, expr):
        if isinstance(expr, P.ChamadaExprContext) and expr.ID().getText() not in NATIVAS:
            return True
        return any(self._tem_chamada_de_receita(c) for c in (expr.getChildren())
                   if isinstance(c, P.ExprContext) or isinstance(c, P.ArgumentosContext))

    # fixo NOME: tipo vale expr
    def visitConstante(self, ctx):
        tipo = self.tipo(ctx.tipo())
        tv = self.visit(ctx.expr())
        nome = ctx.ID().getText()
        if tipo is not ERRO and not tipo.basico:
            self.erro(ctx.ID().symbol, "uma constante deve ser inteiro, real, texto ou logico")
            tipo = ERRO
        elif not aceita(tipo, tv):
            self._erro_atribuicao(ctx.VALE().symbol, tv, nome, tipo)
        if not self._e_constante(ctx.expr()):
            self.erro(ctx.expr().start, f"o valor da constante '{nome}' deve ser feito só de "
                                        "valores fixos, outras constantes e operadores")
        s = self._declarar(ctx.ID().symbol, nome, tipo, "constante")
        if s is not None:
            s.expr_constante = ctx.expr()
            if tipo is INTEIRO:
                s.valor_constante = self._valor_inteiro(ctx.expr())
        self.simbolos[ctx] = s

    def _e_constante(self, e):
        if isinstance(e, (P.LitInteiroContext, P.LitRealContext, P.LitTextoContext,
                          P.LitLogicoContext)):
            return True
        if isinstance(e, P.VariavelContext):
            s = self.simbolos.get(e)
            return s is not None and s.e_constante
        if isinstance(e, (P.ChamadaExprContext, P.IndiceContext, P.AcessoCampoContext)):
            return False
        return all(self._e_constante(c) for c in e.expr())

    def _valor_inteiro(self, e):
        """Valor de uma expressão constante inteira (para tamanhos de lista), ou None."""
        if self.tipos.get(e) is not INTEIRO:
            return None
        if isinstance(e, P.LitInteiroContext):
            return int(e.getText())
        if isinstance(e, P.VariavelContext):
            s = self.simbolos.get(e)
            return s.valor_constante if s is not None and s.e_constante else None
        if isinstance(e, P.ParentesesContext):
            return self._valor_inteiro(e.expr())
        if isinstance(e, P.UnarioContext):
            v = self._valor_inteiro(e.expr())
            return None if v is None else (-v if e.op.text == "-" else v)
        if isinstance(e, (P.AditivoContext, P.MultiplicativoContext, P.PotenciaContext)):
            a, b = self._valor_inteiro(e.expr(0)), self._valor_inteiro(e.expr(1))
            if a is None or b is None:
                return None
            op = e.op.text
            if op == "+":
                return a + b
            if op == "-":
                return a - b
            if op == "*":
                return a * b
            if op == "^":
                return a ** b if b >= 0 else None
            if b == 0:
                return None
            q = abs(a) // abs(b) * (1 if (a >= 0) == (b >= 0) else -1)   # trunca como a JVM
            return q if op == "//" else a - q * b
        return None

    # ---------------------------------------------------------------- moldes
    def _campos_do_molde(self, ctx):
        molde = self.moldes.get(ctx.ID().getText())
        if molde is None or molde.campos:
            return
        for campo in ctx.campo():
            tipo = self.tipo(campo.tipo())
            for id_ in campo.ID():
                nome = id_.getText()
                if nome in molde.campos:
                    self.erro(id_.symbol, f"o campo '{nome}' já existe no molde '{molde.nome}'")
                else:
                    molde.campos[nome] = tipo

    def _verificar_ciclos_de_moldes(self):
        def moldes_dentro(t):
            while isinstance(t, Lista):
                t = t.elem
            return [t] if isinstance(t, Molde) else []

        for molde in self.moldes.values():
            visitados, pilha = set(), [molde]
            while pilha:
                atual = pilha.pop()
                for t in atual.campos.values():
                    for m in moldes_dentro(t):
                        if m is molde:
                            self.erro(molde.linha, f"o molde '{molde.nome}' não pode conter "
                                                   "a si mesmo (nem por meio de outro molde)")
                            pilha = []
                            break
                        if m not in visitados:
                            visitados.add(m)
                            pilha.append(m)

    # -------------------------------------------------------------- receitas
    def _assinatura(self, ctx):
        nome = ctx.ID().getText()
        params = []
        for p in (ctx.parametros().parametro() if ctx.parametros() else []):
            params.append((p.ID().getText(), self.tipo(p.tipo(), em_parametro=True), p))
        retorno = NADA
        if ctx.tipo() is not None:
            retorno = self.tipo(ctx.tipo())
            if retorno is not ERRO and not retorno.basico:
                self.erro(ctx.DA().symbol, "uma receita só pode devolver inteiro, real, "
                                           "texto ou logico")
                retorno = ERRO
        receita = Receita(nome, [(n, t) for n, t, _ in params], retorno)
        receita.ctx = ctx
        receita.params_ctx = params
        if nome in NATIVAS:
            self.erro(ctx.ID().symbol, f"'{nome}' é uma função nativa e não pode ser redeclarada")
        elif nome in self.receitas:
            self.erro(ctx.ID().symbol, f"a receita '{nome}' já foi declarada")
        else:
            self.receitas[nome] = receita
        self.simbolos[ctx] = receita

    def _corpo(self, ctx):
        receita = self.simbolos[ctx]
        self.receita_atual = receita
        self.escopo = Escopo(self.globais)
        receita.simbolos_params = []
        for nome, tipo, p in receita.params_ctx:
            s = self._declarar(p.ID().symbol, nome, tipo, "parametro")
            receita.simbolos_params.append(s)
        self.visit(ctx.bloco())
        if receita.retorno not in (NADA, ERRO) and not self._sempre_devolve(ctx.bloco()):
            self.erro(ctx.ID().symbol, f"a receita '{receita.nome}' deve devolver um valor "
                                       f"do tipo {receita.retorno} em todos os caminhos")
        self.escopo = self.globais
        self.receita_atual = None

    def _sempre_devolve(self, bloco):
        for c in bloco.comando():
            filho = c.getChild(0)
            if isinstance(filho, P.DevolveContext):
                return True
            if isinstance(filho, P.CondicionalContext):
                blocos = filho.bloco()
                tem_senao = len(blocos) > len(filho.expr())
                if tem_senao and all(self._sempre_devolve(b) for b in blocos):
                    return True
        return False

    # -------------------------------------------------------------- comandos
    def visitBloco(self, ctx):
        for c in ctx.comando():
            self.visit(c)

    # valor -> alvo | entrada -> alvo | valor -> saida
    def visitFluxo(self, ctx):
        origem, destino = ctx.origem(), ctx.destino()
        da_entrada = origem.ENTRADA() is not None
        tipo_valor = None if da_entrada else self.visit(origem.expr())
        seta = ctx.SETA().symbol

        if destino.SAIDA() is not None:
            if da_entrada:
                self.erro(seta, "'entrada' deve ir para uma variável, elemento de lista ou "
                                "campo de molde, e não para 'saida'")
            elif tipo_valor is NADA:
                self.erro(seta, "esta receita não devolve valor, então não há o que escrever "
                                "na saída")
            elif tipo_valor is not ERRO and not tipo_valor.basico:
                self.erro(seta, f"não é possível escrever um valor do tipo {tipo_valor} na saída "
                                "de uma vez; escreva elemento a elemento")
            return

        alvo = destino.alvo()
        tipo_alvo = self._alvo(alvo)
        if tipo_alvo is ERRO:
            return
        nome = alvo.getText()
        if da_entrada:
            if not tipo_alvo.basico:
                self.erro(seta, f"'entrada' lê um valor de cada vez, e '{nome}' é do tipo "
                                f"{tipo_alvo}")
            return
        if not tipo_alvo.basico:
            if tipo_valor is not ERRO:
                self.erro(seta, f"'{nome}' é do tipo {tipo_alvo}; listas e moldes não recebem "
                                f"valor de uma vez, atribua elemento a elemento")
        elif not aceita(tipo_alvo, tipo_valor):
            self._erro_atribuicao(seta, tipo_valor, nome, tipo_alvo)

    def _erro_atribuicao(self, token, tipo_valor, nome, tipo_alvo):
        if tipo_valor is NADA:
            self.erro(token, "esta receita não devolve valor, então não pode ser atribuída")
            return
        dica = "; use para_inteiro" if tipo_valor is REAL and tipo_alvo is INTEIRO else ""
        self.erro(token, f"valor do tipo {tipo_valor} não pode ser atribuído a '{nome}' "
                         f"({tipo_alvo}){dica}")

    def _alvo(self, ctx):
        """Tipo do lugar que recebe o valor: x, v[i], a.campo, turma[0].notas[1]..."""
        nome = ctx.ID(0).getText()
        s = self.escopo.buscar(nome)
        if s is None:
            self.erro(ctx.start, f"'{nome}' não foi declarado")
            return ERRO
        if s.e_constante:
            self.erro(ctx.start, f"'{nome}' é constante e não pode receber valor")
            return ERRO
        self.simbolos[ctx] = s
        tipo = s.tipo
        passos = []
        base = nome
        filhos = list(ctx.getChildren())[1:]
        i = 0
        while i < len(filhos):
            f = filhos[i]
            if f.symbol.type == P.ABRE_COL:
                expr = filhos[i + 1]
                ti = self.visit(expr)
                tipo = self._indexar(f.symbol, tipo, ti, expr, base)
                passos.append(("indice", expr, tipo))
                base += f"[{expr.getText()}]"
                i += 3
            else:
                nome_campo = filhos[i + 1]
                tipo = self._campo(f.symbol, tipo, nome_campo.getText(), base)
                passos.append(("campo", nome_campo.getText(), tipo))
                base += "." + nome_campo.getText()
                i += 2
            if tipo is ERRO:
                return ERRO
        self.acessos[ctx] = passos
        return tipo

    def visitChamada(self, ctx):
        self._chamada(ctx.ID().symbol, ctx.argumentos(), como_expressao=False)

    def visitCondicional(self, ctx):
        for e in ctx.expr():
            self._condicao(e, ctx.QUANDO(0).symbol)
        for b in ctx.bloco():
            self._novo_escopo()
            self.visit(b)
            self._fechar_escopo()

    def _condicao(self, expr, token):
        t = self.visit(expr)
        if t is not ERRO and t is not LOGICO:
            self.erro(expr.start, f"a condição deve ser do tipo logico, mas é {t}")

    def visitCiclo(self, ctx):
        self._novo_escopo()
        self.visit(ctx.cabecalho())
        self.ciclos += 1
        self.visit(ctx.bloco())
        self.ciclos -= 1
        self._fechar_escopo()

    # ciclo i de A ate B passo -2
    def visitCicloContador(self, ctx):
        for e in ctx.expr():
            t = self.visit(e)
            if t is not ERRO and t is not INTEIRO:
                self.erro(e.start, f"os limites do ciclo devem ser inteiros, mas "
                                   f"'{e.getText()}' é {t}")
        if ctx.passo is not None and int(ctx.passo.text) == 0:
            self.erro(ctx.passo, "o passo do ciclo não pode ser zero")
        self.simbolos[ctx] = self._declarar(ctx.ID().symbol, ctx.ID().getText(), INTEIRO, "local")

    def visitCicloEnquanto(self, ctx):
        self._condicao(ctx.expr(), ctx.ENQUANTO().symbol)

    # ciclo cada x em v
    def visitCicloCada(self, ctx):
        t = self.visit(ctx.expr())
        elem = ERRO
        if isinstance(t, Lista):
            elem = t.elem
        elif t is not ERRO:
            self.erro(ctx.expr().start, f"'ciclo cada' percorre uma lista, mas "
                                        f"'{ctx.expr().getText()}' é {t}")
        self.simbolos[ctx] = self._declarar(ctx.ID().symbol, ctx.ID().getText(), elem, "local")

    def visitDevolve(self, ctx):
        r = self.receita_atual
        token = ctx.DEVOLVE().symbol
        if ctx.expr() is None:
            if r.retorno not in (NADA, ERRO):
                self.erro(token, f"a receita '{r.nome}' deve devolver um valor do tipo "
                                 f"{r.retorno}")
            return
        t = self.visit(ctx.expr())
        if r.retorno is NADA:
            self.erro(token, f"a receita '{r.nome}' não tem 'dá', então não devolve valor")
        elif not aceita(r.retorno, t):
            dica = "; use para_inteiro" if t is REAL and r.retorno is INTEIRO else ""
            self.erro(token, f"a receita '{r.nome}' devolve {r.retorno}, mas o valor é do "
                             f"tipo {t}{dica}")

    def visitInterrompe(self, ctx):
        if self.ciclos == 0:
            self.erro(ctx.start, "'interrompe' fora de um ciclo")

    def visitContinua(self, ctx):
        if self.ciclos == 0:
            self.erro(ctx.start, "'continua' fora de um ciclo")

    # ------------------------------------------------------------ expressões
    def visitLitInteiro(self, ctx):
        return INTEIRO

    def visitLitReal(self, ctx):
        return REAL

    def visitLitTexto(self, ctx):
        return TEXTO

    def visitLitLogico(self, ctx):
        return LOGICO

    def visitParenteses(self, ctx):
        return self.visit(ctx.expr())

    def visitVariavel(self, ctx):
        nome = ctx.getText()
        s = self.escopo.buscar(nome)
        if s is None:
            if nome in self.receitas or nome in NATIVAS:
                self.erro(ctx.start, f"'{nome}' é uma receita; para chamá-la use "
                                     f"{nome}(...)")
            else:
                self.erro(ctx.start, f"'{nome}' não foi declarado")
            return ERRO
        self.simbolos[ctx] = s
        return s.tipo

    def visitIndice(self, ctx):
        tb = self.visit(ctx.expr(0))
        ti = self.visit(ctx.expr(1))
        return self._indexar(ctx.ABRE_COL().symbol, tb, ti, ctx.expr(1), ctx.expr(0).getText())

    def _indexar(self, token, tb, ti, expr_indice, nome):
        if tb is ERRO:
            return ERRO
        if not isinstance(tb, Lista):
            self.erro(token, f"'{nome}' não é uma lista (é {tb}) e não pode ter índice")
            return ERRO
        if ti is not ERRO and ti is not INTEIRO:
            self.erro(token, f"o índice de uma lista deve ser inteiro, mas é {ti}")
            return ERRO
        if isinstance(expr_indice, P.LitInteiroContext) and tb.tamanho is not None:
            i = int(expr_indice.getText())
            if i >= tb.tamanho:
                self.erro(token, f"índice {i} fora dos limites de '{nome}' "
                                 f"(tamanho {tb.tamanho}, índices de 0 a {tb.tamanho - 1})")
        return tb.elem

    def visitAcessoCampo(self, ctx):
        tb = self.visit(ctx.expr())
        return self._campo(ctx.PONTO().symbol, tb, ctx.ID().getText(), ctx.expr().getText())

    def _campo(self, token, tb, campo, nome):
        if tb is ERRO:
            return ERRO
        if not isinstance(tb, Molde):
            self.erro(token, f"'{nome}' não é um molde (é {tb}) e não tem o campo '{campo}'")
            return ERRO
        if campo not in tb.campos:
            self.erro(token, f"o molde '{tb.nome}' não tem o campo '{campo}'")
            return ERRO
        return tb.campos[campo]

    def visitChamadaExpr(self, ctx):
        return self._chamada(ctx.ID().symbol, ctx.argumentos(), como_expressao=True)

    def _chamada(self, token, argumentos, como_expressao):
        nome = token.text
        exprs = argumentos.expr() if argumentos is not None else []
        tipos = [self.visit(e) for e in exprs]
        if nome in NATIVAS:
            return self._nativa(token, nome, tipos)
        r = self.receitas.get(nome)
        if r is None:
            self.erro(token, f"a receita '{nome}' não foi declarada")
            return ERRO
        if nome == "principal":
            self.erro(token, "a receita 'principal' não pode ser chamada")
            return ERRO
        if len(tipos) != len(r.params):
            self.erro(token, f"'{nome}' espera {plural(len(r.params), 'argumento')}, "
                             f"mas recebeu {len(tipos)}")
            return r.retorno
        for i, (ta, (pnome, tp)) in enumerate(zip(tipos, r.params), start=1):
            if ta is NADA:
                self.erro(token, f"o argumento {i} de '{nome}' é uma receita que não devolve "
                                 "valor")
            elif not aceita_parametro(tp, ta):
                self.erro(token, f"o argumento {i} de '{nome}' ({pnome}) deve ser {tp}, "
                                 f"mas é {ta}")
        if como_expressao and r.retorno is NADA:
            self.erro(token, f"a receita '{nome}' não tem 'dá', então não devolve valor para "
                             "ser usado numa expressão")
            return ERRO
        return r.retorno

    def _nativa(self, token, nome, tipos):
        esperado = 2 if nome in ("maior", "menor") else 1
        if len(tipos) != esperado:
            self.erro(token, f"'{nome}' espera {plural(esperado, 'argumento')}, mas recebeu "
                             f"{len(tipos)}")
            return ERRO
        if ERRO in tipos:
            return ERRO
        t = tipos[0]
        if nome == "tamanho":
            if not isinstance(t, Lista) and t is not TEXTO:
                self.erro(token, f"'tamanho' espera uma lista ou um texto, mas recebeu {t}")
                return ERRO
            return INTEIRO
        if nome in ("raiz", "absoluto"):
            if not numerico(t):
                self.erro(token, f"'{nome}' espera inteiro ou real, mas recebeu {t}")
                return ERRO
            return REAL if nome == "raiz" else t
        if nome in ("maior", "menor"):
            if not all(numerico(x) for x in tipos):
                self.erro(token, f"'{nome}' espera dois valores inteiros ou reais, mas recebeu "
                                 f"{tipos[0]} e {tipos[1]}")
                return ERRO
            return INTEIRO if all(x is INTEIRO for x in tipos) else REAL
        if nome == "para_inteiro":
            if t not in (INTEIRO, REAL, TEXTO):
                self.erro(token, f"'para_inteiro' converte real ou texto, mas recebeu {t}")
                return ERRO
            return INTEIRO
        if nome == "para_real":
            if t not in (INTEIRO, REAL, TEXTO):
                self.erro(token, f"'para_real' converte inteiro ou texto, mas recebeu {t}")
                return ERRO
            return REAL
        if not t.basico:                                # para_texto
            self.erro(token, f"'para_texto' converte inteiro, real, texto ou logico, mas "
                             f"recebeu {t}")
            return ERRO
        return TEXTO

    # ------------------------------------------------------------ operadores
    def _operandos_invalidos(self, ctx, tipos, validos):
        ruins = []
        for t in tipos:
            if t not in validos and t not in ruins:
                ruins.append(t)
        if ruins:
            self.erro(ctx.op, f"operador '{ctx.op.text}' não se aplica a "
                              f"{' e '.join(str(t) for t in ruins)}")
        return bool(ruins)

    def visitPotencia(self, ctx):
        return self._aritmetico(ctx)

    def visitUnario(self, ctx):
        t = self.visit(ctx.expr())
        if t is ERRO:
            return ERRO
        if self._operandos_invalidos(ctx, [t], (INTEIRO, REAL)):
            return ERRO
        return t

    def visitMultiplicativo(self, ctx):
        op = ctx.op.text
        if op in ("//", "%"):
            a, b = self.visit(ctx.expr(0)), self.visit(ctx.expr(1))
            if ERRO in (a, b):
                return ERRO
            if self._operandos_invalidos(ctx, [a, b], (INTEIRO,)):
                return ERRO
            return INTEIRO
        if op == "/":
            return ERRO if self._aritmetico(ctx) is ERRO else REAL
        return self._aritmetico(ctx)

    def visitAditivo(self, ctx):
        return self._aritmetico(ctx)

    def _aritmetico(self, ctx):
        a, b = self.visit(ctx.expr(0)), self.visit(ctx.expr(1))
        if ERRO in (a, b):
            return ERRO
        if self._operandos_invalidos(ctx, [a, b], (INTEIRO, REAL)):
            return ERRO
        return INTEIRO if a is INTEIRO and b is INTEIRO else REAL

    def visitConcatenacao(self, ctx):
        a, b = self.visit(ctx.expr(0)), self.visit(ctx.expr(1))
        if ERRO in (a, b):
            return ERRO
        if self._operandos_invalidos(ctx, [a, b], (INTEIRO, REAL, TEXTO, LOGICO)):
            return ERRO
        return TEXTO

    def visitComparacao(self, ctx):
        for lado in ctx.expr():
            if isinstance(lado, P.ComparacaoContext):
                self.erro(ctx.op, "comparações não podem ser encadeadas; use 'e' "
                                  "(por exemplo: a < b e b < c)", fase="sintático")
                return ERRO
        a, b = self.visit(ctx.expr(0)), self.visit(ctx.expr(1))
        if ERRO in (a, b):
            return ERRO
        op = ctx.op.text
        if isinstance(ctx.expr(0), P.ConcatenacaoContext) and a is TEXTO and b is not TEXTO:
            fonte = ctx.start.getInputStream()
            direita = fonte.getText(ctx.expr(0).expr(1).start.start, ctx.stop.stop)
            self.erro(ctx.op, f"o '{op}' está comparando o texto montado com '&' com {b}; "
                              f"para mostrar o resultado da comparação use parênteses: "
                              f"& ({direita})")
            return ERRO
        if op in ("=", "/="):
            if numerico(a) and numerico(b):
                return LOGICO
            if a is b and a.basico:
                return LOGICO
            if a.basico and b.basico:
                self.erro(ctx.op, f"não é possível comparar {a} com {b}")
            else:
                self._operandos_invalidos(ctx, [a, b], (INTEIRO, REAL, TEXTO, LOGICO))
            return ERRO
        if self._operandos_invalidos(ctx, [a, b], (INTEIRO, REAL)):
            return ERRO
        return LOGICO

    def visitNegacao(self, ctx):
        t = self.visit(ctx.expr())
        if t is ERRO:
            return ERRO
        if self._operandos_invalidos(ctx, [t], (LOGICO,)):
            return ERRO
        return LOGICO

    def visitELogico(self, ctx):
        return self._logico(ctx)

    def visitOuLogico(self, ctx):
        return self._logico(ctx)

    def _logico(self, ctx):
        a, b = self.visit(ctx.expr(0)), self.visit(ctx.expr(1))
        if ERRO in (a, b):
            return ERRO
        if self._operandos_invalidos(ctx, [a, b], (LOGICO,)):
            return ERRO
        return LOGICO
