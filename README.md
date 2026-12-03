# Compilador Fluxo

Compilador da linguagem Fluxo, feito para a disciplina de Compiladores (UFPI). A especificação
da linguagem está no PDF da etapa 1.

O compilador faz a análise léxica e sintática com o ANTLR, a análise semântica em Python e
traduz o programa para Jasmin, o assembly da máquina virtual Java. O Jasmin monta os arquivos
`.class` e o compilador junta tudo num `.jar` executável.

## O que é preciso

1. Python 3.10 ou mais novo.
2. Java (JRE ou JDK) 8 ou mais novo, com o comando `java` no PATH.

Nada é instalado no sistema. O Jasmin e o ANTLR são arquivos `.jar` que já estão na pasta
`ferramentas/`, e a única biblioteca Python (o runtime do ANTLR) fica num ambiente virtual
dentro do projeto.

## Instalação

No Windows (cmd ou PowerShell), dentro da pasta do projeto:

```
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
```

No Linux ou macOS:

```
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

Se preferir ativar o ambiente (`.venv\Scripts\activate` no Windows ou
`source .venv/bin/activate` no Linux), basta usar `python` nos comandos abaixo. Os exemplos
deste arquivo usam o caminho completo, `.venv\Scripts\python`, que funciona sem ativar.

## Como usar

O compilador lê o código da entrada padrão:

```
.venv\Scripts\python fluxo.py < exemplos\3_avancado\acerto_receitas_escopo.fluxo
```

O redirecionamento com `<` funciona no cmd. No PowerShell ele não existe, então use uma das
duas formas abaixo (a segunda passa o arquivo como argumento, o que dá o mesmo resultado):

```
cmd /c ".venv\Scripts\python fluxo.py < exemplos\3_avancado\acerto_receitas_escopo.fluxo"
.venv\Scripts\python fluxo.py exemplos\3_avancado\acerto_receitas_escopo.fluxo
```

O resultado é um destes dois:

1. Se houver erro, o compilador escreve na saída padrão uma linha no formato
   `Erro <léxico|sintático|semântico> na linha N: descrição` e termina com código 1.
   É mostrado o primeiro erro do programa.
2. Se não houver erro, o compilador imprime o código intermediário (Jasmin) e gera o
   executável `saida\programa.jar`. Quando o código vem de um arquivo passado como argumento,
   o executável recebe o nome do arquivo, por exemplo `saida\acerto_receitas_escopo.jar`.

Para rodar o programa compilado:

```
java -jar saida\programa.jar
```

Os exemplos que leem dados têm um arquivo `.entrada` ao lado. Para usá-lo em vez de digitar:

```
java -jar saida\programa.jar < exemplos\3_avancado\acerto_receitas_escopo.entrada
```

(no PowerShell, de novo com `cmd /c "..."` em volta).

### Opções

| Opção | O que faz |
|---|---|
| `-n NOME` | nome do executável (padrão: nome do arquivo, ou `programa`) |
| `-o PASTA` | pasta de saída (padrão: `saida`) |
| `--sem-codigo` | não imprime o código Jasmin |
| `--executar` | roda o programa logo depois de compilar (só com o arquivo como argumento) |
| `--todos-erros` | mostra todos os erros encontrados, e não só o primeiro |

Os arquivos `.j` gerados e os `.class` montados ficam em `saida\NOME\`, caso queira olhar.

## Exemplos

Os exemplos estão em `exemplos/`, separados nos três níveis pedidos. Cada nível tem um programa
de acerto, que usa tudo o que o nível pede, e vários programas com um erro cada. O resultado
esperado de cada um está no arquivo `.esperado` com o mesmo nome.

### Nível iniciante (`exemplos/1_iniciante`)

Declarações, constantes, todos os operadores, tipos básicos e derivados, entrada e saída.

| Arquivo | Resultado |
|---|---|
| `acerto_tipos_operadores_es.fluxo` | compila e roda (usa `acerto_tipos_operadores_es.entrada`) |
| `erro_lexico_ponto_e_virgula.fluxo` | `Erro léxico na linha 6: símbolo inválido ';'` |
| `erro_sintatico_declaracao.fluxo` | `Erro sintático na linha 5: para declarar escreva o nome antes do tipo: 'preco: real'` |
| `erro_semantico_tipo.fluxo` | `Erro semântico na linha 5: valor do tipo texto não pode ser atribuído a 'idade' (inteiro)` |
| `erro_semantico_operador.fluxo` | `Erro semântico na linha 5: operador '*' não se aplica a texto` |
| `erro_semantico_lista.fluxo` | `Erro semântico na linha 7: índice 3 fora dos limites de 'notas' (tamanho 3, índices de 0 a 2)` |

### Nível intermediário (`exemplos/2_intermediario`)

Atribuição, condicionais e os três tipos de ciclo, com `interrompe` e `continua`.

| Arquivo | Resultado |
|---|---|
| `acerto_atribuicao_controle.fluxo` | compila e roda (usa `acerto_atribuicao_controle.entrada`) |
| `erro_sintatico_sem_faz.fluxo` | `Erro sintático na linha 5: esperado 'faz' depois da condição` |
| `erro_sintatico_igual.fluxo` | `Erro sintático na linha 5: esperado '->' (a atribuição é escrita 'valor -> alvo'; o sinal '=' só compara)` |
| `erro_semantico_condicao.fluxo` | `Erro semântico na linha 5: a condição deve ser do tipo logico, mas é inteiro` |
| `erro_semantico_interrompe.fluxo` | `Erro semântico na linha 6: 'interrompe' fora de um ciclo` |
| `erro_semantico_constante.fluxo` | `Erro semântico na linha 7: 'LIMITE' é constante e não pode receber valor` |

### Nível avançado (`exemplos/3_avancado`)

Receitas (funções) com tipos básicos e derivados como parâmetro e retorno, recursão, escopo
global e local.

| Arquivo | Resultado |
|---|---|
| `acerto_receitas_escopo.fluxo` | compila e roda (usa `acerto_receitas_escopo.entrada`) |
| `erro_semantico_argumentos.fluxo` | `Erro semântico na linha 7: 'media' espera 2 argumentos, mas recebeu 3` |
| `erro_semantico_tipo_argumento.fluxo` | `Erro semântico na linha 13: o argumento 1 de 'soma' (v) deve ser lista de real, mas é lista de 3 inteiro` |
| `erro_semantico_devolve.fluxo` | `Erro semântico na linha 3: a receita 'metade' devolve inteiro, mas o valor é do tipo real; use para_inteiro` |
| `erro_semantico_caminhos.fluxo` | `Erro semântico na linha 2: a receita 'sinal' deve devolver um valor do tipo texto em todos os caminhos` |
| `erro_semantico_escopo_local.fluxo` | `Erro semântico na linha 10: 'resultado' não foi declarado` |
| `erro_semantico_sem_principal.fluxo` | `Erro semântico na linha 1: o programa precisa ter a receita 'principal()'` |

### Um acerto completo

```
> .venv\Scripts\python fluxo.py exemplos\3_avancado\acerto_receitas_escopo.fluxo --sem-codigo
Compilado sem erros. Executável: saida\acerto_receitas_escopo.jar
Para executar: java -jar saida\acerto_receitas_escopo.jar

> java -jar saida\acerto_receitas_escopo.jar < exemplos\3_avancado\acerto_receitas_escopo.entrada
Ana: 8.75 (aprovado)
Bruno: 5.5 (recuperação)
Caio: 3.5 (reprovado)
média da turma: 5.9166665
maior média: 8.75
maior média dobrada: 17.5
fatorial de 6: 720
chamadas de fat: 6
fib(15): 610
primos até 20: 2 3 5 7 11 13 17 19
```

### Código intermediário gerado

Para este programa:

```
receita dobro(n: inteiro) dá inteiro
    devolve n * 2
fim

receita principal()
    x: inteiro
    entrada -> x
    "dobro: " & dobro(x) -> saida
fim
```

o compilador imprime, entre outras coisas, os dois métodos abaixo. Cada comando aparece como
comentário antes das instruções que ele gerou.

```
.method public static f_dobro(I)I
  .limit stack 2
  .limit locals 1
  ; receita dobro, linha 1
  ; linha 2: devolve n * 2
  iload 0
  iconst_2
  imul
  ireturn
  iconst_0
  ireturn
.end method

.method public static f_principal()V
  .limit stack 3
  .limit locals 1
  ; receita principal, linha 5
  ; linha 6: x: inteiro
  iconst_0
  istore 0
  ; linha 7: entrada -> x
  invokestatic Programa/rt_ler_inteiro()I
  istore 0
  ; linha 8: "dobro: " & dobro(x) -> saida
  getstatic java/lang/System/out Ljava/io/PrintStream;
  ldc "dobro: "
  iload 0
  invokestatic Programa/f_dobro(I)I
  invokestatic java/lang/String/valueOf(I)Ljava/lang/String;
  invokevirtual java/lang/String/concat(Ljava/lang/String;)Ljava/lang/String;
  invokevirtual java/io/PrintStream/println(Ljava/lang/String;)V
  return
.end method
```

O `iconst_0 / ireturn` no fim de `f_dobro` é um retorno padrão que o gerador coloca em toda
receita. Ele nunca é executado (a análise semântica garante que todo caminho tem `devolve`),
mas deixa o método sempre bem formado para a JVM.

## Testes

O script `testar.py` compila todos os programas de `exemplos/` e `testes/`, roda os que
compilam (com o `.entrada`, quando existe) e compara o resultado com o `.esperado`:

```
.venv\Scripts\python testar.py
```

A pasta `testes/` tem casos que não estão nos exemplos: erros de execução (divisão por zero,
índice fora da lista, entrada inválida ou que acabou), nomes com acento, moldes dentro de
moldes, passo negativo, sombreamento de variáveis, funções nativas e mais alguns erros de
compilação.

## Como o compilador funciona

```
código .fluxo -> léxico -> sintático -> semântico -> gerador -> .j -> Jasmin -> .class -> .jar
```

| Arquivo | Papel |
|---|---|
| `gramatica/FluxoLexer.g4` | regras léxicas (tokens) |
| `gramatica/FluxoParser.g4` | regras sintáticas |
| `compilador/gerado/` | analisador léxico e sintático gerados pelo ANTLR a partir das gramáticas |
| `compilador/sintatico.py` | roda o ANTLR e troca as mensagens de erro dele por mensagens em português |
| `compilador/semantico.py` | tabela de símbolos, escopos e verificação de tipos |
| `compilador/tipos.py` | representação dos tipos e dos símbolos |
| `compilador/gerador.py` | tradução da árvore para Jasmin |
| `fluxo.py` | linha de comando: junta as fases, chama o Jasmin e monta o `.jar` |

### Regras léxicas

As palavras reservadas são `inteiro real texto logico lista de molde tem fim fixo vale receita
dá devolve quando faz senao ciclo ate passo enquanto cada em interrompe continua entrada saida e
ou nao verdadeiro falso`. Também são aceitas as formas com acento `lógico`, `senão`, `até`,
`saída`, `não` e a forma sem acento `da`.

Nomes começam com letra (acentuada ou não) ou `_`, seguida de letras, dígitos ou `_`. Números
inteiros são só dígitos e precisam caber em 32 bits. Números reais têm ponto e dígitos dos dois
lados (`2.5`, e não `2.` nem `.5`). Textos ficam entre aspas duplas, na mesma linha, e aceitam
`\n`, `\t`, `\"` e `\\`. Comentários começam com `~` e vão até o fim da linha. A quebra de linha
é um token, porque é ela que termina cada comando.

Os erros léxicos são: símbolo que não pertence à linguagem, texto sem aspas de fechamento e
inteiro grande demais.

### Regras sintáticas

Um programa é uma sequência de declarações globais, constantes, moldes e receitas. Cada comando
ocupa uma linha, e os blocos (`molde`, `receita`, `quando`, `ciclo`) terminam com `fim`. A
precedência dos operadores, da mais forte para a mais fraca, é:

1. índice `v[i]`, campo `a.x` e chamada `f(x)`
2. `^` (associa à direita, então `2 ^ 3 ^ 2` é `2 ^ 9`)
3. `+` e `-` unários
4. `*`, `/`, `//`, `%`
5. `+`, `-`
6. `&` (concatenação)
7. `=`, `/=`, `<`, `<=`, `>`, `>=` (não podem ser encadeados)
8. `nao`
9. `e`
10. `ou`

Como `&` é mais forte que as comparações, `"a > b: " & a > b` compara um texto com um número.
Para mostrar o resultado de uma comparação no meio de um texto, use parênteses:
`"a > b: " & (a > b)`. O compilador avisa isso na mensagem de erro.

### Regras semânticas

1. Todo nome precisa ser declarado antes de ser usado, e não pode ser declarado duas vezes no
   mesmo escopo. Blocos de `quando` e `ciclo` abrem um escopo novo, onde se pode reaproveitar um
   nome de fora.
2. Constantes (`fixo`) não podem receber valor. O tamanho de uma lista deve ser um número
   inteiro ou uma constante inteira.
3. Os tipos dos dois lados de `->` devem ser compatíveis. A única conversão automática é de
   inteiro para real. As outras são feitas com `para_inteiro`, `para_real` e `para_texto`.
4. Operadores aritméticos só aceitam números, `e`, `ou` e `nao` só aceitam logico, e `&` aceita
   qualquer tipo básico. A `/` sempre dá real e a `//` exige dois inteiros.
5. As condições de `quando` e `ciclo enquanto` devem ser logico. O contador de `ciclo de ... ate`
   e os limites são inteiros, e `ciclo cada` só percorre listas.
6. Chamadas de receita devem ter o número e os tipos certos de argumentos. Uma receita com `dá`
   precisa devolver um valor desse tipo em todos os caminhos, e uma sem `dá` não devolve valor
   e não pode ser usada numa expressão.
7. `interrompe` e `continua` só podem aparecer dentro de um ciclo.
8. O valor inicial de uma variável global não pode chamar receitas.
9. Um molde não pode conter a si mesmo, nem por meio de outro molde.
10. O programa precisa ter a receita `principal()`, sem parâmetros e sem `dá`.

### Tradução para Jasmin

O programa inteiro vira a classe `Programa`, e cada molde vira uma classe própria.

| Fluxo | JVM |
|---|---|
| `inteiro`, `logico` | `int` (logico é 0 ou 1) |
| `real` | `float` |
| `texto` | `java.lang.String` |
| `lista de N tipo` | vetor (`[I`, `[F`, `[Ljava/lang/String;` ...), criado com o tamanho N e preenchido com valores padrão |
| `molde Aluno` | classe `M_Aluno` com um campo público para cada campo do molde |
| variável global | campo estático `g_nome` da classe `Programa`, iniciado no `<clinit>` |
| variável local e parâmetro | variável local do método (`iload`, `fstore`, `aload` ...) |
| constante | o valor é colocado direto onde a constante é usada |
| `receita nome(...)` | método estático `f_nome` |
| `receita principal()` | `f_principal`, chamado pelo `main` |
| `valor -> saida` | `System.out.println` |
| `entrada -> x` | lê uma palavra com `java.util.Scanner` e converte para o tipo de `x` |
| `&` | `String.valueOf` em cada lado e `String.concat` |
| `^` | `Math.pow` (com conversão de volta para int quando os dois lados são inteiros) |
| `e`, `ou` | desvios condicionais, avaliando o lado direito só quando precisa |
| comparações | `if_icmp..` para inteiros, `fcmpl`/`fcmpg` para reais, `equals` para textos |
| `quando ... senao` | rótulos e desvios (`ifeq`, `goto`) |
| `ciclo i de A ate B` | contador numa variável local, limite calculado uma vez, `iinc` no fim |
| `ciclo cada x em v` | índice escondido percorrendo o vetor |

Valores padrão: inteiros e reais começam em 0, logico em falso, texto em `""`, e listas e moldes
já vêm criados, com os elementos também no valor padrão.

Moldes e listas são passados por referência, então uma receita que altera um elemento ou campo
recebido altera o original. Os tipos básicos são passados por valor.

Erros que só aparecem durante a execução (divisão inteira por zero, índice fora da lista,
entrada inválida, entrada que acabou e recursão profunda demais) são tratados no `main` e
mostrados como `Erro de execução: ...`.

Nomes com acento são aceitos em Fluxo, mas o Jasmin só entende ASCII, então cada letra acentuada
vira `_uXXXX` no código gerado (`média` vira `f_m_u00e9dia`, por exemplo).

## Regenerar o analisador

Os arquivos de `compilador/gerado/` já estão prontos. Só é preciso gerá-los de novo se alguma
das gramáticas for alterada:

```
java -jar ferramentas\antlr-4.13.2-complete.jar -Dlanguage=Python3 -visitor -no-listener -Xexact-output-dir -o compilador\gerado gramatica\FluxoLexer.g4 gramatica\FluxoParser.g4
```
