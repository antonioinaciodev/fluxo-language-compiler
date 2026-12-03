"""
Compilador da linguagem Fluxo.

Uso:
    python fluxo.py < programa.fluxo          (lê o código da entrada padrão)
    python fluxo.py programa.fluxo            (ou de um arquivo)

Opções:
    -n NOME        nome do executável (padrão: nome do arquivo, ou "programa")
    -o PASTA       pasta de saída (padrão: saida)
    --sem-codigo   não imprime o código Jasmin
    --executar     executa o programa depois de compilar (só quando o código vem
                   de um arquivo, porque a entrada padrão fica livre para o programa)
    --todos-erros  mostra todos os erros encontrados, e não só o primeiro

Se houver erro, escreve na saída padrão "Erro <fase> na linha <n>: <descrição>".
Se não houver, imprime o código intermediário Jasmin e gera o executável
<PASTA>/<NOME>.jar, que roda com:  java -jar <PASTA>/<NOME>.jar
"""
import os
import shutil
import subprocess
import sys
import zipfile

from compilador.erros import ErroCompilacao
from compilador.gerador import CLASSE, GeradorJasmin
from compilador.semantico import AnalisadorSemantico
from compilador.sintatico import analisar

RAIZ = os.path.dirname(os.path.abspath(__file__))
JASMIN = os.pathsep.join(os.path.join(RAIZ, "ferramentas", jar)
                         for jar in ("jasmin.jar", "java_cup.jar"))


def ler_codigo(caminho):
    dados = open(caminho, "rb").read() if caminho else sys.stdin.buffer.read()
    try:
        return dados.decode("utf-8-sig")
    except UnicodeDecodeError:
        return dados.decode("cp1252")       # arquivo salvo no padrão antigo do Windows


def compilar(codigo, todos_erros=False):
    """Análises léxica, sintática e semântica. Devolve o analisador semântico ou
    lança ErroCompilacao (ou uma lista delas, com todos_erros)."""
    arvore, _ = analisar(codigo)
    analisador = AnalisadorSemantico()
    analisador.visit(arvore)
    if analisador.erros:
        erros = sorted(analisador.erros, key=lambda e: e.linha)
        if todos_erros:
            raise ListaDeErros(erros)
        raise erros[0]
    return analisador


class ListaDeErros(Exception):
    def __init__(self, erros):
        super().__init__()
        self.erros = erros


def montar(arquivos, pasta, nome):
    """Grava os .j, monta com o Jasmin (.class) e empacota num .jar executável."""
    java = shutil.which("java")
    if java is None:
        raise RuntimeError("não encontrei o 'java' no PATH; ele é necessário para montar e "
                           "executar o programa")
    destino = os.path.join(pasta, nome)
    os.makedirs(destino, exist_ok=True)
    for antigo in os.listdir(destino):
        if antigo.endswith((".j", ".class")):
            os.remove(os.path.join(destino, antigo))
    caminhos = []
    for arquivo, texto in arquivos.items():
        caminho = os.path.join(destino, arquivo)
        with open(caminho, "w", encoding="utf-8", newline="\n") as f:
            f.write(texto)
        caminhos.append(caminho)
    r = subprocess.run([java, "-cp", JASMIN, "jasmin.Main", "-d", destino] + caminhos,
                       capture_output=True, text=True)
    classes = [c[:-2] + ".class" for c in caminhos]
    if r.returncode != 0 or not all(os.path.exists(c) for c in classes):
        raise RuntimeError("o Jasmin não conseguiu montar o código:\n" + r.stdout + r.stderr)
    jar = os.path.join(pasta, f"{nome}.jar")
    with zipfile.ZipFile(jar, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("META-INF/MANIFEST.MF",
                   f"Manifest-Version: 1.0\nMain-Class: {CLASSE}\nCreated-By: compilador Fluxo\n\n")
        for c in classes:
            z.write(c, os.path.basename(c))
    return jar


def main(argv):
    args = argv[1:]
    opcoes = {"-n": None, "-o": "saida"}
    flags = set()
    arquivo = None
    i = 0
    while i < len(args):
        a = args[i]
        if a in opcoes:
            if i + 1 >= len(args):
                print(f"a opção {a} precisa de um valor", file=sys.stderr)
                return 2
            opcoes[a] = args[i + 1]
            i += 2
            continue
        if a.startswith("--"):
            flags.add(a)
        elif arquivo is None:
            arquivo = a
        else:
            print(__doc__, file=sys.stderr)
            return 2
        i += 1
    if "--ajuda" in flags or "--help" in flags:
        print(__doc__)
        return 0
    if "--executar" in flags and arquivo is None:
        print("--executar só funciona quando o código vem de um arquivo "
              "(python fluxo.py programa.fluxo --executar)", file=sys.stderr)
        return 2

    for fluxo_saida in (sys.stdout, sys.stderr):
        fluxo_saida.reconfigure(encoding="utf-8", errors="replace")

    nome = opcoes["-n"] or (os.path.splitext(os.path.basename(arquivo))[0] if arquivo
                            else "programa")
    try:
        codigo = ler_codigo(arquivo)
    except OSError as e:
        print(f"não foi possível ler o arquivo: {e}", file=sys.stderr)
        return 2

    try:
        analisador = compilar(codigo, "--todos-erros" in flags)
    except ErroCompilacao as e:
        print(e)
        return 1
    except ListaDeErros as e:
        for erro in e.erros:
            print(erro)
        return 1

    arquivos = GeradorJasmin(analisador).gerar()
    if "--sem-codigo" not in flags:
        for arquivo_j, texto in arquivos.items():
            print(f"; ===================== {arquivo_j} =====================")
            print(texto)
    try:
        jar = montar(arquivos, opcoes["-o"], nome)
    except RuntimeError as e:
        print(e, file=sys.stderr)
        return 3
    print(f"\nCompilado sem erros. Para executar: java -jar {jar}",
          file=sys.stderr)
    if "--executar" in flags:
        sys.stderr.flush()
        return subprocess.run([shutil.which("java"), "-jar", jar]).returncode
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
