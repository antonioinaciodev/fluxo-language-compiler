"""
Geração de código intermediário Jasmin (assembly da JVM) a partir da árvore já checada.

Regras de tradução (resumo; a tabela completa está no README):
  inteiro, logico .. int (I)            logico vale 0 ou 1
  real ............. float (F)
  texto ............ java.lang.String
  lista de N t ..... vetor da JVM ([I, [F, [Ljava/lang/String;, [[I, [LM_Aluno; ...)
  molde X .......... classe M_X com um campo público por campo do molde
  variável global .. campo estático g_nome da classe Programa
  variável local ... posição na pilha de locais do método
  receita r ........ método estático f_r da classe Programa
  constante ........ não ocupa memória: o valor é colocado onde a constante é usada
  entrada / saida .. java.util.Scanner(System.in) / System.out.println

A JVM é uma máquina de pilha: cada expressão deixa o seu valor no topo da pilha e cada
operador consome os valores de cima. A classe Metodo acompanha a altura da pilha para
calcular o '.limit stack' que o Jasmin exige.
"""
from .gerado.FluxoParser import FluxoParser
from .gerado.FluxoParserVisitor import FluxoParserVisitor
from .tipos import INTEIRO, LOGICO, NADA, REAL, TEXTO, Lista, Molde

P = FluxoParser
CLASSE = "Programa"


# ----------------------------------------------------------------- nomes JVM
def jnome(nome):
    """Nomes com acento viram ASCII (média -> m_u00e9dia) para o Jasmin aceitar."""
    return "".join(c if c.isascii() and (c.isalnum() or c == "_") else f"_u{ord(c):04x}"
                   for c in nome)


def classe_molde(molde):
    return f"M_{jnome(molde.nome)}"


def desc(t):
    if t is INTEIRO or t is LOGICO:
        return "I"
    if t is REAL:
        return "F"
    if t is TEXTO:
        return "Ljava/lang/String;"
    if t is NADA:
        return "V"
    if isinstance(t, Lista):
        return "[" + desc(t.elem)
    if isinstance(t, Molde):
        return f"L{classe_molde(t)};"
    raise ValueError(f"tipo sem descritor: {t}")


def prefixo(t):
    """Prefixo das instruções tipadas: i (int), f (float) ou a (referência)."""
    if t is INTEIRO or t is LOGICO:
        return "i"
    if t is REAL:
        return "f"
    return "a"


def texto_jasmin(s):
    """Texto entre aspas para o 'ldc', com escapes (acentos viram \\uXXXX)."""
    saida = []
    for c in s:
        if c == "\\":
            saida.append("\\\\")
        elif c == '"':
            saida.append('\\"')
        elif c == "\n":
            saida.append("\\n")
        elif c == "\t":
            saida.append("\\t")
        elif ord(c) < 32 or ord(c) > 126:
            saida.append(f"\\u{ord(c):04x}")
        else:
            saida.append(c)
    return '"' + "".join(saida) + '"'


def literal_texto(token_texto):
    """Conteúdo de um literal da Fluxo, já com os escapes \\n \\t \\" \\\\ resolvidos."""
    corpo = token_texto[1:-1]
    saida, i = [], 0
    while i < len(corpo):
        c = corpo[i]
        if c == "\\" and i + 1 < len(corpo):
            saida.append({"n": "\n", "t": "\t", '"': '"', "\\": "\\"}[corpo[i + 1]])
            i += 2
        else:
            saida.append(c)
            i += 1
    return "".join(saida)


# ------------------------------------------------------------------- métodos
class Metodo:
    """Junta as instruções de um método e acompanha a altura da pilha de operandos."""

    def __init__(self, gerador, cabecalho, n_locais):
        self.g = gerador
        self.cabecalho = cabecalho
        self.n_locais = n_locais
        self.linhas = []
        self.sp = 0
        self.max_sp = 0
        self.ciclos = []          # [(rótulo de continuar, rótulo de sair)]

    def ins(self, texto, delta):
        self.linhas.append("  " + texto)
        self.sp += delta
        self.max_sp = max(self.max_sp, self.sp)

    def comentario(self, texto):
        self.linhas.append("  ; " + texto)

    def rotulo(self):
        self.g.contador_rotulos += 1
        return f"L{self.g.contador_rotulos}"

    def marcar(self, rotulo):
        self.linhas.append(f"{rotulo}:")

    def novo_local(self):
        n = self.n_locais
        self.n_locais += 1
        return n

    def const(self, n):
        if n == -1:
            self.ins("iconst_m1", +1)
        elif 0 <= n <= 5:
            self.ins(f"iconst_{n}", +1)
        elif -128 <= n <= 127:
            self.ins(f"bipush {n}", +1)
        elif -32768 <= n <= 32767:
            self.ins(f"sipush {n}", +1)
        else:
            self.ins(f"ldc {n}", +1)

    def carregar_local(self, tipo, slot):
        self.ins(f"{prefixo(tipo)}load {slot}", +1)

    def guardar_local(self, tipo, slot):
        self.ins(f"{prefixo(tipo)}store {slot}", -1)

    def texto(self):
        return "\n".join([self.cabecalho,
                          f"  .limit stack {max(self.max_sp, 1)}",
                          f"  .limit locals {max(self.n_locais, 1)}"]
                         + self.linhas + [".end method"])


# Funções de apoio que todo programa recebe (leitura da entrada, conversões).
APOIO = r""".method public static rt_logico_texto(I)Ljava/lang/String;
  .limit stack 1
  .limit locals 1
  iload_0
  ifeq LogicoFalso
  ldc "verdadeiro"
  areturn
LogicoFalso:
  ldc "falso"
  areturn
.end method

.method public static rt_ler_palavra()Ljava/lang/String;
  .limit stack 1
  .limit locals 0
  getstatic Programa/rt_entrada Ljava/util/Scanner;
  invokevirtual java/util/Scanner/next()Ljava/lang/String;
  areturn
.end method

.method public static rt_texto_inteiro(Ljava/lang/String;)I
  .limit stack 1
  .limit locals 1
  aload_0
  invokevirtual java/lang/String/trim()Ljava/lang/String;
  invokestatic java/lang/Integer/parseInt(Ljava/lang/String;)I
  ireturn
.end method

.method public static rt_texto_real(Ljava/lang/String;)F
  .limit stack 1
  .limit locals 1
  aload_0
  invokevirtual java/lang/String/trim()Ljava/lang/String;
  invokestatic java/lang/Float/parseFloat(Ljava/lang/String;)F
  freturn
.end method

.method public static rt_ler_inteiro()I
  .limit stack 1
  .limit locals 0
  invokestatic Programa/rt_ler_palavra()Ljava/lang/String;
  invokestatic Programa/rt_texto_inteiro(Ljava/lang/String;)I
  ireturn
.end method

.method public static rt_ler_real()F
  .limit stack 1
  .limit locals 0
  invokestatic Programa/rt_ler_palavra()Ljava/lang/String;
  invokestatic Programa/rt_texto_real(Ljava/lang/String;)F
  freturn
.end method

.method public static rt_ler_logico()I
  .limit stack 2
  .limit locals 1
  invokestatic Programa/rt_ler_palavra()Ljava/lang/String;
  astore_0
  aload_0
  ldc "verdadeiro"
  invokevirtual java/lang/String/equals(Ljava/lang/Object;)Z
  ifeq LerFalso
  iconst_1
  ireturn
LerFalso:
  aload_0
  ldc "falso"
  invokevirtual java/lang/String/equals(Ljava/lang/Object;)Z
  ifeq LerInvalido
  iconst_0
  ireturn
LerInvalido:
  new java/lang/NumberFormatException
  dup
  invokespecial java/lang/NumberFormatException/<init>()V
  athrow
.end method
"""

# Erros de execução: a exceção da JVM vira uma mensagem em português.
ERROS_EXECUCAO = [
    ("java/lang/ArithmeticException", "divisão inteira por zero"),
    ("java/lang/ArrayIndexOutOfBoundsException", "índice fora dos limites da lista"),
    ("java/util/NoSuchElementException", "a entrada terminou antes de ler todos os valores"),
    ("java/lang/NumberFormatException", "valor inválido: não é um número (ou logico) válido"),
    ("java/lang/StackOverflowError", "recursão profunda demais"),
]


class GeradorJasmin(FluxoParserVisitor):
    def __init__(self, analisador):
        super().__init__()
        self.a = analisador
        self.contador_rotulos = 0
        self.m = None

    # -------------------------------------------------------------- arquivos
    def gerar(self):
        """Devolve {nome do arquivo .j: texto}, com a classe Programa por último."""
        arquivos = {}
        for molde in self.a.moldes.values():
            arquivos[f"{classe_molde(molde)}.j"] = self._classe_molde(molde)
        arquivos[f"{CLASSE}.j"] = self._classe_principal()
        return arquivos

    def _classe_molde(self, molde):
        cls = classe_molde(molde)
        linhas = [f"; molde {molde.nome}", f".class public {cls}", ".super java/lang/Object", ""]
        for nome, tipo in molde.campos.items():
            linhas.append(f".field public \"c_{jnome(nome)}\" {desc(tipo)}")
        linhas.append("")
        # construtor: cada campo começa com o valor inicial do seu tipo
        self.m = Metodo(self, ".method public <init>()V", n_locais=1)
        self.m.ins("aload_0", +1)
        self.m.ins("invokespecial java/lang/Object/<init>()V", -1)
        for nome, tipo in molde.campos.items():
            if tipo is TEXTO or isinstance(tipo, (Lista, Molde)):
                self.m.ins("aload_0", +1)
                self._valor_padrao(tipo)
                self.m.ins(f"putfield {cls}/c_{jnome(nome)} {desc(tipo)}", -2)
        self.m.ins("return", 0)
        linhas.append(self.m.texto())
        return "\n".join(linhas) + "\n"

    def _classe_principal(self):
        linhas = [f".class public {CLASSE}", ".super java/lang/Object", "",
                  ".field public static \"rt_entrada\" Ljava/util/Scanner;"]
        for s, _ in self.a.variaveis_globais:
            linhas.append(f".field public static \"g_{jnome(s.nome)}\" {desc(s.tipo)}"
                          f"   ; global {s.nome}: {s.tipo}")
        linhas.append("")

        # <clinit>: prepara a leitura da entrada e dá o valor inicial das globais
        self.m = Metodo(self, ".method static <clinit>()V", n_locais=0)
        m = self.m
        m.ins("new java/util/Scanner", +1)
        m.ins("dup", +1)
        m.ins("getstatic java/lang/System/in Ljava/io/InputStream;", +1)
        m.ins("invokespecial java/util/Scanner/<init>(Ljava/io/InputStream;)V", -2)
        m.ins(f"putstatic {CLASSE}/rt_entrada Ljava/util/Scanner;", -1)
        for s, valor in self.a.variaveis_globais:
            m.comentario(f"linha {s.linha}: global {s.nome}")
            if valor is not None:
                self._expr(valor, s.tipo)
            else:
                self._valor_padrao(s.tipo)
            m.ins(f"putstatic {CLASSE}/g_{jnome(s.nome)} {desc(s.tipo)}", -1)
        m.ins("return", 0)
        linhas += [m.texto(), ""]

        linhas += [self._main(), ""]
        for receita in self.a.receitas.values():
            linhas += [self._receita(receita), ""]
        linhas.append("; ---- funções de apoio (entrada e conversões) ----")
        linhas.append(APOIO)
        return "\n".join(linhas)

    def _main(self):
        """Ponto de entrada da JVM: chama 'principal' e traduz os erros de execução."""
        m = Metodo(self, ".method public static main([Ljava/lang/String;)V", n_locais=2)
        m.marcar("Inicio")
        m.ins(f"invokestatic {CLASSE}/f_principal()V", 0)
        m.marcar("Fim")
        m.ins("return", 0)
        for i, (_, msg) in enumerate(ERROS_EXECUCAO):
            m.sp = 1                                  # a exceção está na pilha
            m.marcar(f"Trata{i}")
            m.ins("pop", -1)
            m.ins(f"ldc {texto_jasmin(msg)}", +1)
            m.ins("goto Mensagem", 0)
        m.sp = 1
        m.marcar("Mensagem")
        m.ins("astore_1", -1)
        m.ins("getstatic java/lang/System/out Ljava/io/PrintStream;", +1)
        m.ins(f"ldc {texto_jasmin('Erro de execução: ')}", +1)
        m.ins("aload_1", +1)
        m.ins("invokevirtual java/lang/String/concat(Ljava/lang/String;)Ljava/lang/String;", -1)
        m.ins("invokevirtual java/io/PrintStream/println(Ljava/lang/String;)V", -2)
        m.ins("iconst_1", +1)
        m.ins("invokestatic java/lang/System/exit(I)V", -1)
        m.ins("return", 0)
        for i, (excecao, _) in enumerate(ERROS_EXECUCAO):
            m.linhas.append(f".catch {excecao} from Inicio to Fim using Trata{i}")
        return m.texto()

    def _receita(self, receita):
        params = "".join(desc(t) for _, t in receita.params)
        cab = f".method public static f_{jnome(receita.nome)}({params}){desc(receita.retorno)}"
        self.m = Metodo(self, cab, n_locais=0)
        self.m.comentario(f"receita {receita.nome}, linha {receita.ctx.start.line}")
        for s in receita.simbolos_params:
            slot = self.m.novo_local()
            if s is not None:
                s.slot = slot
        self.receita = receita
        self.visit(receita.ctx.bloco())
        # Final do método: a JVM não aceita que a execução "caia" para fora do código.
        r = receita.retorno
        if r is NADA:
            self.m.ins("return", 0)
        else:
            self._valor_padrao(r)
            self.m.ins(f"{prefixo(r)}return", -1)
        return self.m.texto()

    # ------------------------------------------------------- valores e tipos
    def _valor_padrao(self, t):
        """Empilha o valor inicial de um tipo: 0, 0.0, "", falso, ou a lista/molde alocado."""
        m = self.m
        if t is INTEIRO or t is LOGICO:
            m.ins("iconst_0", +1)
        elif t is REAL:
            m.ins("fconst_0", +1)
        elif t is TEXTO:
            m.ins('ldc ""', +1)
        elif isinstance(t, Molde):
            cls = classe_molde(t)
            m.ins(f"new {cls}", +1)
            m.ins("dup", +1)
            m.ins(f"invokespecial {cls}/<init>()V", -1)
        else:
            self._alocar_lista(t)

    def _alocar_lista(self, t):
        m = self.m
        m.const(t.tamanho)
        if t.elem is INTEIRO or t.elem is LOGICO:
            m.ins("newarray int", 0)
            return
        if t.elem is REAL:
            m.ins("newarray float", 0)
            return
        # lista de textos, de listas ou de moldes: cada posição recebe o valor inicial
        if t.elem is TEXTO:
            m.ins("anewarray java/lang/String", 0)
        elif isinstance(t.elem, Molde):
            m.ins(f"anewarray {classe_molde(t.elem)}", 0)
        else:
            m.ins(f"anewarray {desc(t.elem)}", 0)
        i = m.novo_local()
        m.const(0)
        m.ins(f"istore {i}", -1)
        topo, fim = m.rotulo(), m.rotulo()
        m.marcar(topo)
        m.ins(f"iload {i}", +1)
        m.const(t.tamanho)
        m.ins(f"if_icmpge {fim}", -2)
        m.ins("dup", +1)
        m.ins(f"iload {i}", +1)
        self._valor_padrao(t.elem)
        m.ins("aastore", -3)
        m.ins(f"iinc {i} 1", 0)
        m.ins(f"goto {topo}", 0)
        m.marcar(fim)

    def _converter(self, de, para):
        """inteiro -> real é a única conversão automática."""
        if de is INTEIRO and para is REAL:
            self.m.ins("i2f", 0)

    def _expr(self, ctx, tipo_destino=None):
        """Empilha o valor de 'ctx', convertido para 'tipo_destino' se preciso."""
        self.visit(ctx)
        if tipo_destino is not None:
            self._converter(self.a.tipos[ctx], tipo_destino)

    def _para_texto(self, t):
        m = self.m
        if t is INTEIRO:
            m.ins("invokestatic java/lang/String/valueOf(I)Ljava/lang/String;", 0)
        elif t is REAL:
            m.ins("invokestatic java/lang/String/valueOf(F)Ljava/lang/String;", 0)
        elif t is LOGICO:
            m.ins(f"invokestatic {CLASSE}/rt_logico_texto(I)Ljava/lang/String;", 0)

    def _carregar(self, s):
        if s.e_constante:
            self._expr(s.expr_constante, s.tipo)
        elif s.e_global:
            self.m.ins(f"getstatic {CLASSE}/g_{jnome(s.nome)} {desc(s.tipo)}", +1)
        else:
            self.m.carregar_local(s.tipo, s.slot)

    def _guardar(self, s):
        if s.e_global:
            self.m.ins(f"putstatic {CLASSE}/g_{jnome(s.nome)} {desc(s.tipo)}", -1)
        else:
            self.m.guardar_local(s.tipo, s.slot)

    # -------------------------------------------------------------- comandos
    def _fonte(self, ctx):
        entrada = ctx.start.getInputStream()
        return entrada.getText(ctx.start.start, ctx.stop.stop).replace("\r", "").replace("\n", " ")

    def visitBloco(self, ctx):
        for c in ctx.comando():
            filho = c.getChild(0)
            if isinstance(filho, (P.CondicionalContext, P.CicloContext)):
                texto = self._fonte(filho).split(" faz")[0] + " faz"
            else:
                texto = self._fonte(c)
            self.m.comentario(f"linha {c.start.line}: {texto}")
            self.visit(filho)

    def visitDeclaracao(self, ctx):
        for s in self.a.simbolos[ctx]:
            s.slot = self.m.novo_local()
            if ctx.expr() is not None:
                self._expr(ctx.expr(), s.tipo)
            else:
                self._valor_padrao(s.tipo)
            self._guardar(s)

    def visitConstante(self, ctx):
        pass                      # constantes não ocupam memória

    def visitFluxo(self, ctx):
        m = self.m
        origem, destino = ctx.origem(), ctx.destino()
        if destino.SAIDA() is not None:
            t = self.a.tipos[origem.expr()]
            m.ins("getstatic java/lang/System/out Ljava/io/PrintStream;", +1)
            self._expr(origem.expr())
            if t is LOGICO:
                self._para_texto(LOGICO)
                t = TEXTO
            m.ins(f"invokevirtual java/io/PrintStream/println({desc(t)})V", -2)
            return
        alvo = destino.alvo()
        s = self.a.simbolos[alvo]
        passos = self.a.acessos.get(alvo, [])
        tipo_alvo = passos[-1][2] if passos else s.tipo

        def valor():
            if origem.ENTRADA() is not None:
                leitura = {INTEIRO: "rt_ler_inteiro()I", REAL: "rt_ler_real()F",
                           TEXTO: "rt_ler_palavra()Ljava/lang/String;",
                           LOGICO: "rt_ler_logico()I"}[tipo_alvo]
                m.ins(f"invokestatic {CLASSE}/{leitura}", +1)
            else:
                self._expr(origem.expr(), tipo_alvo)

        if not passos:
            valor()
            self._guardar(s)
            return
        # v[i] -> ...   a.campo -> ...   turma[0].notas[1] -> ...
        self._carregar(s)
        tipo = s.tipo
        for n, (passo, dado, tipo_seguinte) in enumerate(passos):
            ultimo = n == len(passos) - 1
            if passo == "indice":
                self._expr(dado)
                if ultimo:
                    valor()
                    m.ins(f"{'a' if prefixo(tipo_seguinte) == 'a' else prefixo(tipo_seguinte)}"
                          f"astore", -3)
                else:
                    m.ins("aaload", -1)
            else:
                cls = classe_molde(tipo)
                if ultimo:
                    valor()
                    m.ins(f"putfield {cls}/c_{jnome(dado)} {desc(tipo_seguinte)}", -2)
                else:
                    m.ins(f"getfield {cls}/c_{jnome(dado)} {desc(tipo_seguinte)}", 0)
            tipo = tipo_seguinte

    def visitChamada(self, ctx):
        tipo = self._chamada(ctx.ID().getText(), ctx.argumentos())
        if tipo is not NADA:
            self.m.ins("pop", -1)          # o valor devolvido não é usado

    def visitCondicional(self, ctx):
        m = self.m
        fim = m.rotulo()
        conds, blocos = ctx.expr(), ctx.bloco()
        for cond, bloco in zip(conds, blocos):
            proximo = m.rotulo()
            self._expr(cond)
            m.ins(f"ifeq {proximo}", -1)
            self.visit(bloco)
            m.ins(f"goto {fim}", 0)
            m.marcar(proximo)
        if len(blocos) > len(conds):        # senao faz
            self.visit(blocos[-1])
        m.marcar(fim)

    def visitCiclo(self, ctx):
        cab = ctx.cabecalho()
        m = self.m
        topo, continuar, fim = m.rotulo(), m.rotulo(), m.rotulo()

        if isinstance(cab, P.CicloContadorContext):
            # i vai de A até B (inclusive) somando o passo
            s = self.a.simbolos[cab]
            s.slot = m.novo_local()
            limite = m.novo_local()
            passo = int(cab.passo.text) if cab.passo is not None else 1
            if cab.sinal is not None:
                passo = -passo
            self._expr(cab.expr(0))
            m.ins(f"istore {s.slot}", -1)
            self._expr(cab.expr(1))
            m.ins(f"istore {limite}", -1)
            m.marcar(topo)
            m.ins(f"iload {s.slot}", +1)
            m.ins(f"iload {limite}", +1)
            m.ins(f"{'if_icmpgt' if passo > 0 else 'if_icmplt'} {fim}", -2)
            self._corpo_ciclo(ctx, continuar, fim)
            m.marcar(continuar)
            if -32768 <= passo <= 32767:
                m.ins(f"iinc {s.slot} {passo}", 0)
            else:
                m.ins(f"iload {s.slot}", +1)
                m.const(passo)
                m.ins("iadd", -1)
                m.ins(f"istore {s.slot}", -1)
            m.ins(f"goto {topo}", 0)

        elif isinstance(cab, P.CicloEnquantoContext):
            m.marcar(topo)
            m.marcar(continuar)
            self._expr(cab.expr())
            m.ins(f"ifeq {fim}", -1)
            self._corpo_ciclo(ctx, continuar, fim)
            m.ins(f"goto {topo}", 0)

        else:
            # ciclo cada x em v: percorre os índices 0 .. tamanho(v) - 1
            s = self.a.simbolos[cab]
            lista, indice = m.novo_local(), m.novo_local()
            s.slot = m.novo_local()
            self._expr(cab.expr())
            m.ins(f"astore {lista}", -1)
            m.const(0)
            m.ins(f"istore {indice}", -1)
            m.marcar(topo)
            m.ins(f"iload {indice}", +1)
            m.ins(f"aload {lista}", +1)
            m.ins("arraylength", 0)
            m.ins(f"if_icmpge {fim}", -2)
            m.ins(f"aload {lista}", +1)
            m.ins(f"iload {indice}", +1)
            m.ins(f"{prefixo(s.tipo)}aload", -1)
            m.guardar_local(s.tipo, s.slot)
            self._corpo_ciclo(ctx, continuar, fim)
            m.marcar(continuar)
            m.ins(f"iinc {indice} 1", 0)
            m.ins(f"goto {topo}", 0)
        m.marcar(fim)

    def _corpo_ciclo(self, ctx, continuar, fim):
        self.m.ciclos.append((continuar, fim))
        self.visit(ctx.bloco())
        self.m.ciclos.pop()

    def visitInterrompe(self, ctx):
        self.m.ins(f"goto {self.m.ciclos[-1][1]}", 0)

    def visitContinua(self, ctx):
        self.m.ins(f"goto {self.m.ciclos[-1][0]}", 0)

    def visitDevolve(self, ctx):
        r = self.receita.retorno
        if ctx.expr() is None:
            self.m.ins("return", 0)
            return
        self._expr(ctx.expr(), r)
        self.m.ins(f"{prefixo(r)}return", -1)

    # ------------------------------------------------------------ expressões
    def visitLitInteiro(self, ctx):
        self.m.const(int(ctx.getText()))

    def visitLitReal(self, ctx):
        self.m.ins(f"ldc {ctx.getText()}", +1)

    def visitLitTexto(self, ctx):
        self.m.ins(f"ldc {texto_jasmin(literal_texto(ctx.getText()))}", +1)

    def visitLitLogico(self, ctx):
        self.m.const(1 if ctx.VERDADEIRO() is not None else 0)

    def visitParenteses(self, ctx):
        self._expr(ctx.expr())

    def visitVariavel(self, ctx):
        self._carregar(self.a.simbolos[ctx])

    def visitIndice(self, ctx):
        self._expr(ctx.expr(0))
        self._expr(ctx.expr(1))
        self.m.ins(f"{prefixo(self.a.tipos[ctx])}aload", -1)

    def visitAcessoCampo(self, ctx):
        molde = self.a.tipos[ctx.expr()]
        campo = ctx.ID().getText()
        self._expr(ctx.expr())
        self.m.ins(f"getfield {classe_molde(molde)}/c_{jnome(campo)} "
                   f"{desc(molde.campos[campo])}", 0)

    def visitChamadaExpr(self, ctx):
        self._chamada(ctx.ID().getText(), ctx.argumentos())

    def _chamada(self, nome, argumentos):
        exprs = argumentos.expr() if argumentos is not None else []
        if nome not in self.a.receitas:
            return self._nativa(nome, exprs)
        r = self.a.receitas[nome]
        for e, (_, tp) in zip(exprs, r.params):
            self._expr(e, tp if tp is REAL else None)
        volta = 0 if r.retorno is NADA else 1
        params = "".join(desc(t) for _, t in r.params)
        self.m.ins(f"invokestatic {CLASSE}/f_{jnome(nome)}({params}){desc(r.retorno)}",
                   -len(r.params) + volta)
        return r.retorno

    def _nativa(self, nome, exprs):
        m = self.m
        tipos = [self.a.tipos[e] for e in exprs]
        t = tipos[0]
        if nome == "tamanho":
            self._expr(exprs[0])
            if t is TEXTO:
                m.ins("invokevirtual java/lang/String/length()I", 0)
            else:
                m.ins("arraylength", 0)
            return INTEIRO
        if nome == "raiz":
            self._expr(exprs[0])
            m.ins("i2d" if t is INTEIRO else "f2d", +1)
            m.ins("invokestatic java/lang/Math/sqrt(D)D", 0)
            m.ins("d2f", -1)
            return REAL
        if nome == "absoluto":
            self._expr(exprs[0])
            d = desc(t)
            m.ins(f"invokestatic java/lang/Math/abs({d}){d}", 0)
            return t
        if nome in ("maior", "menor"):
            r = INTEIRO if all(x is INTEIRO for x in tipos) else REAL
            for e in exprs:
                self._expr(e, r)
            d = desc(r)
            m.ins(f"invokestatic java/lang/Math/{'max' if nome == 'maior' else 'min'}"
                  f"({d}{d}){d}", -1)
            return r
        self._expr(exprs[0])
        if nome == "para_inteiro":
            if t is REAL:
                m.ins("f2i", 0)
            elif t is TEXTO:
                m.ins(f"invokestatic {CLASSE}/rt_texto_inteiro(Ljava/lang/String;)I", 0)
            return INTEIRO
        if nome == "para_real":
            if t is INTEIRO:
                m.ins("i2f", 0)
            elif t is TEXTO:
                m.ins(f"invokestatic {CLASSE}/rt_texto_real(Ljava/lang/String;)F", 0)
            return REAL
        self._para_texto(t)                          # para_texto
        return TEXTO

    def visitPotencia(self, ctx):
        # Math.pow trabalha com double: converte os dois lados e depois volta
        m = self.m
        for e in ctx.expr():
            self._expr(e)
            m.ins("i2d" if self.a.tipos[e] is INTEIRO else "f2d", +1)
        m.ins("invokestatic java/lang/Math/pow(DD)D", -2)
        m.ins("d2i" if self.a.tipos[ctx] is INTEIRO else "d2f", -1)

    def visitUnario(self, ctx):
        self._expr(ctx.expr())
        if ctx.op.text == "-":
            self.m.ins(f"{prefixo(self.a.tipos[ctx])}neg", 0)

    _ARITMETICOS = {"+": "add", "-": "sub", "*": "mul", "/": "div", "//": "div", "%": "rem"}

    def visitMultiplicativo(self, ctx):
        self._aritmetico(ctx)

    def visitAditivo(self, ctx):
        self._aritmetico(ctx)

    def _aritmetico(self, ctx):
        r = self.a.tipos[ctx]
        self._expr(ctx.expr(0), r)
        self._expr(ctx.expr(1), r)
        self.m.ins(f"{prefixo(r)}{self._ARITMETICOS[ctx.op.text]}", -1)

    def visitConcatenacao(self, ctx):
        for e in ctx.expr():
            self._expr(e)
            self._para_texto(self.a.tipos[e])
        self.m.ins("invokevirtual java/lang/String/concat(Ljava/lang/String;)Ljava/lang/String;",
                   -1)

    _SALTO = {"<": "lt", ">": "gt", "<=": "le", ">=": "ge", "=": "eq", "/=": "ne"}

    def visitComparacao(self, ctx):
        m = self.m
        a, b = (self.a.tipos[e] for e in ctx.expr())
        op = ctx.op.text
        verdadeiro, fim = m.rotulo(), m.rotulo()
        if a is TEXTO:
            self._expr(ctx.expr(0))
            self._expr(ctx.expr(1))
            m.ins("invokevirtual java/lang/String/equals(Ljava/lang/Object;)Z", -1)
            if op == "/=":
                m.const(1)
                m.ins("ixor", -1)
            return
        r = REAL if REAL in (a, b) else INTEIRO
        self._expr(ctx.expr(0), r)
        self._expr(ctx.expr(1), r)
        if r is REAL:
            # fcmpg/fcmpl deixam -1, 0 ou 1; o salto compara esse resultado com 0
            m.ins("fcmpg" if op in ("<", "<=") else "fcmpl", -1)
            m.ins(f"if{self._SALTO[op]} {verdadeiro}", -1)
        else:
            m.ins(f"if_icmp{self._SALTO[op]} {verdadeiro}", -2)
        altura = m.sp
        m.const(0)
        m.ins(f"goto {fim}", 0)
        m.sp = altura
        m.marcar(verdadeiro)
        m.const(1)
        m.marcar(fim)

    def visitNegacao(self, ctx):
        self._expr(ctx.expr())
        self.m.const(1)
        self.m.ins("ixor", -1)

    # e / ou em curto-circuito: o segundo lado só é calculado se for preciso
    def visitELogico(self, ctx):
        self._curto_circuito(ctx, "ifeq", 0)

    def visitOuLogico(self, ctx):
        self._curto_circuito(ctx, "ifne", 1)

    def _curto_circuito(self, ctx, salto, resultado_atalho):
        m = self.m
        atalho, fim = m.rotulo(), m.rotulo()
        self._expr(ctx.expr(0))
        m.ins(f"{salto} {atalho}", -1)
        altura = m.sp
        self._expr(ctx.expr(1))
        m.ins(f"goto {fim}", 0)
        m.sp = altura
        m.marcar(atalho)
        m.const(resultado_atalho)
        m.marcar(fim)
