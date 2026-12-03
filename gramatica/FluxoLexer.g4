// Regras léxicas da linguagem Fluxo.
lexer grammar FluxoLexer;

// ---- palavras reservadas (vêm antes de ID para vencer o empate) ----
INTEIRO    : 'inteiro' ;
REAL       : 'real' ;
TEXTO      : 'texto' ;
LOGICO     : 'logico' | 'lógico' ;
LISTA      : 'lista' ;
DE         : 'de' ;
MOLDE      : 'molde' ;
TEM        : 'tem' ;
FIM        : 'fim' ;
FIXO       : 'fixo' ;
VALE       : 'vale' ;
RECEITA    : 'receita' ;
DA         : 'dá' | 'da' ;
DEVOLVE    : 'devolve' ;
QUANDO     : 'quando' ;
FAZ        : 'faz' ;
SENAO      : 'senao' | 'senão' ;
CICLO      : 'ciclo' ;
ATE        : 'ate' | 'até' ;
PASSO      : 'passo' ;
ENQUANTO   : 'enquanto' ;
CADA       : 'cada' ;
EM         : 'em' ;
INTERROMPE : 'interrompe' ;
CONTINUA   : 'continua' ;
ENTRADA    : 'entrada' ;
SAIDA      : 'saida' | 'saída' ;
E          : 'e' ;
OU         : 'ou' ;
NAO        : 'nao' | 'não' ;
VERDADEIRO : 'verdadeiro' ;
FALSO      : 'falso' ;

// ---- operadores e pontuação (o ANTLR escolhe o casamento mais longo:
//      '->' ganha de '-', '//' ganha de '/', '<=' ganha de '<') ----
SETA       : '->' ;
DIV_INT    : '//' ;
DIFERENTE  : '/=' ;
MENOR_IG   : '<=' ;
MAIOR_IG   : '>=' ;
MENOR      : '<' ;
MAIOR      : '>' ;
IGUAL      : '=' ;
MAIS       : '+' ;
MENOS      : '-' ;
VEZES      : '*' ;
DIVIDE     : '/' ;
RESTO      : '%' ;
POTENCIA   : '^' ;
CONCAT     : '&' ;
ABRE_PAR   : '(' ;
FECHA_PAR  : ')' ;
ABRE_COL   : '[' ;
FECHA_COL  : ']' ;
VIRGULA    : ',' ;
DOIS_PONTOS: ':' ;
PONTO      : '.' ;

// ---- literais e identificadores ----
REAL_LIT   : [0-9]+ '.' [0-9]+ ;
INT_LIT    : [0-9]+ ;
TEXTO_LIT  : '"' ( ESCAPE | ~["\\\r\n] )* '"' ;
ID         : [\p{L}_] [\p{L}\p{N}_]* ;

fragment ESCAPE : '\\' [n"\\t] ;

// ---- separadores ----
// O fim da linha termina o comando, então a quebra de linha é um token.
NL         : '\r'? '\n' ;
COMENTARIO : '~' ~[\r\n]* -> skip ;
ESPACO     : [ \t]+ -> skip ;

// ---- erros léxicos: viram tokens próprios para o compilador dar a mensagem ----
TEXTO_ABERTO : '"' ( ESCAPE | ~["\\\r\n] )* ;   // aspas que não fecham na linha
SIMBOLO_INVALIDO : . ;
