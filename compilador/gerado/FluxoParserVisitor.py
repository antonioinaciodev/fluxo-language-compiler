# Generated from gramatica/FluxoParser.g4 by ANTLR 4.13.2
from antlr4 import *
if "." in __name__:
    from .FluxoParser import FluxoParser
else:
    from FluxoParser import FluxoParser

# This class defines a complete generic visitor for a parse tree produced by FluxoParser.

class FluxoParserVisitor(ParseTreeVisitor):

    # Visit a parse tree produced by FluxoParser#programa.
    def visitPrograma(self, ctx:FluxoParser.ProgramaContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FluxoParser#itemGlobal.
    def visitItemGlobal(self, ctx:FluxoParser.ItemGlobalContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FluxoParser#TipoInteiro.
    def visitTipoInteiro(self, ctx:FluxoParser.TipoInteiroContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FluxoParser#TipoReal.
    def visitTipoReal(self, ctx:FluxoParser.TipoRealContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FluxoParser#TipoTexto.
    def visitTipoTexto(self, ctx:FluxoParser.TipoTextoContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FluxoParser#TipoLogico.
    def visitTipoLogico(self, ctx:FluxoParser.TipoLogicoContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FluxoParser#TipoMolde.
    def visitTipoMolde(self, ctx:FluxoParser.TipoMoldeContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FluxoParser#TipoLista.
    def visitTipoLista(self, ctx:FluxoParser.TipoListaContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FluxoParser#declaracao.
    def visitDeclaracao(self, ctx:FluxoParser.DeclaracaoContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FluxoParser#constante.
    def visitConstante(self, ctx:FluxoParser.ConstanteContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FluxoParser#molde.
    def visitMolde(self, ctx:FluxoParser.MoldeContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FluxoParser#campo.
    def visitCampo(self, ctx:FluxoParser.CampoContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FluxoParser#receita.
    def visitReceita(self, ctx:FluxoParser.ReceitaContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FluxoParser#parametros.
    def visitParametros(self, ctx:FluxoParser.ParametrosContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FluxoParser#parametro.
    def visitParametro(self, ctx:FluxoParser.ParametroContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FluxoParser#bloco.
    def visitBloco(self, ctx:FluxoParser.BlocoContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FluxoParser#comando.
    def visitComando(self, ctx:FluxoParser.ComandoContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FluxoParser#fluxo.
    def visitFluxo(self, ctx:FluxoParser.FluxoContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FluxoParser#origem.
    def visitOrigem(self, ctx:FluxoParser.OrigemContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FluxoParser#destino.
    def visitDestino(self, ctx:FluxoParser.DestinoContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FluxoParser#alvo.
    def visitAlvo(self, ctx:FluxoParser.AlvoContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FluxoParser#chamada.
    def visitChamada(self, ctx:FluxoParser.ChamadaContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FluxoParser#argumentos.
    def visitArgumentos(self, ctx:FluxoParser.ArgumentosContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FluxoParser#condicional.
    def visitCondicional(self, ctx:FluxoParser.CondicionalContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FluxoParser#ciclo.
    def visitCiclo(self, ctx:FluxoParser.CicloContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FluxoParser#CicloContador.
    def visitCicloContador(self, ctx:FluxoParser.CicloContadorContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FluxoParser#CicloEnquanto.
    def visitCicloEnquanto(self, ctx:FluxoParser.CicloEnquantoContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FluxoParser#CicloCada.
    def visitCicloCada(self, ctx:FluxoParser.CicloCadaContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FluxoParser#devolve.
    def visitDevolve(self, ctx:FluxoParser.DevolveContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FluxoParser#interrompe.
    def visitInterrompe(self, ctx:FluxoParser.InterrompeContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FluxoParser#continua.
    def visitContinua(self, ctx:FluxoParser.ContinuaContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FluxoParser#Variavel.
    def visitVariavel(self, ctx:FluxoParser.VariavelContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FluxoParser#Parenteses.
    def visitParenteses(self, ctx:FluxoParser.ParentesesContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FluxoParser#LitTexto.
    def visitLitTexto(self, ctx:FluxoParser.LitTextoContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FluxoParser#Indice.
    def visitIndice(self, ctx:FluxoParser.IndiceContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FluxoParser#Aditivo.
    def visitAditivo(self, ctx:FluxoParser.AditivoContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FluxoParser#Multiplicativo.
    def visitMultiplicativo(self, ctx:FluxoParser.MultiplicativoContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FluxoParser#OuLogico.
    def visitOuLogico(self, ctx:FluxoParser.OuLogicoContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FluxoParser#Comparacao.
    def visitComparacao(self, ctx:FluxoParser.ComparacaoContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FluxoParser#Concatenacao.
    def visitConcatenacao(self, ctx:FluxoParser.ConcatenacaoContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FluxoParser#LitInteiro.
    def visitLitInteiro(self, ctx:FluxoParser.LitInteiroContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FluxoParser#AcessoCampo.
    def visitAcessoCampo(self, ctx:FluxoParser.AcessoCampoContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FluxoParser#LitLogico.
    def visitLitLogico(self, ctx:FluxoParser.LitLogicoContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FluxoParser#Unario.
    def visitUnario(self, ctx:FluxoParser.UnarioContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FluxoParser#Negacao.
    def visitNegacao(self, ctx:FluxoParser.NegacaoContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FluxoParser#ChamadaExpr.
    def visitChamadaExpr(self, ctx:FluxoParser.ChamadaExprContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FluxoParser#LitReal.
    def visitLitReal(self, ctx:FluxoParser.LitRealContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FluxoParser#Potencia.
    def visitPotencia(self, ctx:FluxoParser.PotenciaContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FluxoParser#ELogico.
    def visitELogico(self, ctx:FluxoParser.ELogicoContext):
        return self.visitChildren(ctx)



del FluxoParser