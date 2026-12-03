// Regras sintáticas da linguagem Fluxo.
parser grammar FluxoParser;

options { tokenVocab = FluxoLexer; }

// Um programa é uma sequência de itens globais, um por linha.
programa : NL* (itemGlobal (NL+ itemGlobal)*)? NL* EOF ;

itemGlobal
    : declaracao
    | constante
    | molde
    | receita
    ;

// ---------------------------------------------------------------- tipos
// inteiro | real | texto | logico | NomeDoMolde | lista de N tipo
// O tamanho da lista é um literal ou uma constante; só pode faltar em parâmetros.
tipo
    : INTEIRO                                  # TipoInteiro
    | REAL                                     # TipoReal
    | TEXTO                                    # TipoTexto
    | LOGICO                                   # TipoLogico
    | ID                                       # TipoMolde
    | LISTA DE tamanho=(INT_LIT | ID)? tipo    # TipoLista
    ;

// ---------------------------------------------------------- declarações
// a, b, c: inteiro       media: real vale 0.0
declaracao : ID (VIRGULA ID)* DOIS_PONTOS tipo (VALE expr)? ;

// fixo LIMITE: inteiro vale 5
constante : FIXO ID DOIS_PONTOS tipo VALE expr ;

// molde Aluno tem
//     nome: texto
// fim
molde : MOLDE ID TEM NL+ (campo NL+)* FIM ;
campo : ID (VIRGULA ID)* DOIS_PONTOS tipo ;

// receita nome(a: inteiro, v: lista de real) dá real ... fim
receita : RECEITA ID ABRE_PAR parametros? FECHA_PAR (DA tipo)? NL+ bloco FIM ;
parametros : parametro (VIRGULA parametro)* ;
parametro  : ID DOIS_PONTOS tipo ;

bloco : (comando NL+)* ;

// ------------------------------------------------------------- comandos
comando
    : declaracao
    | constante
    | fluxo
    | chamada
    | condicional
    | ciclo
    | devolve
    | interrompe
    | continua
    ;

// valor -> alvo      entrada -> alvo      valor -> saida
fluxo   : origem SETA destino ;
origem  : ENTRADA | expr ;
destino : SAIDA | alvo ;
alvo    : ID (ABRE_COL expr FECHA_COL | PONTO ID)* ;

chamada : ID ABRE_PAR argumentos? FECHA_PAR ;
argumentos : expr (VIRGULA expr)* ;

condicional
    : QUANDO expr FAZ NL+ bloco
      (SENAO QUANDO expr FAZ NL+ bloco)*
      (SENAO FAZ NL+ bloco)?
      FIM
    ;

ciclo : CICLO cabecalho FAZ NL+ bloco FIM ;
cabecalho
    : ID DE expr ATE expr (PASSO sinal=MENOS? passo=INT_LIT)?   # CicloContador
    | ENQUANTO expr                                             # CicloEnquanto
    | CADA ID EM expr                                           # CicloCada
    ;

devolve    : DEVOLVE expr? ;
interrompe : INTERROMPE ;
continua   : CONTINUA ;

// ----------------------------------------------------------- expressões
// As alternativas estão em ordem de precedência (a primeira é a mais forte),
// como na tabela da seção 3.2 da especificação.
expr
    : expr ABRE_COL expr FECHA_COL                                  # Indice
    | expr PONTO ID                                                 # AcessoCampo
    | ID ABRE_PAR argumentos? FECHA_PAR                             # ChamadaExpr
    | ABRE_PAR expr FECHA_PAR                                       # Parenteses
    | <assoc=right> expr op=POTENCIA expr                           # Potencia
    | op=(MENOS | MAIS) expr                                        # Unario
    | expr op=(VEZES | DIVIDE | DIV_INT | RESTO) expr               # Multiplicativo
    | expr op=(MAIS | MENOS) expr                                   # Aditivo
    | expr op=CONCAT expr                                           # Concatenacao
    | expr op=(MENOR | MAIOR | MENOR_IG | MAIOR_IG | IGUAL | DIFERENTE) expr  # Comparacao
    | op=NAO expr                                                   # Negacao
    | expr op=E expr                                                # ELogico
    | expr op=OU expr                                               # OuLogico
    | INT_LIT                                                       # LitInteiro
    | REAL_LIT                                                      # LitReal
    | TEXTO_LIT                                                     # LitTexto
    | (VERDADEIRO | FALSO)                                          # LitLogico
    | ID                                                            # Variavel
    ;
