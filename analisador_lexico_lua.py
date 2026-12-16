#!/usr/bin/env python3
"""Analisador léxico para o subconjunto de Lua descrito na BNF do projeto.

Uso:
    python analisador_lexico_lua_estendido.py programa.lua
    python analisador_lexico_lua_estendido.py programa.lua -o tokens.txt

Por padrão, os tokens são salvos em "programa_tokens.txt".
Este analisador reconhece while, for numerico e o operador de concatenacao '..'.

O analisador lê caracteres, agrupa-os em tokens e ignora espaços em branco,
comentários de linha (-- ...) e comentários de bloco (--[[ ... ]]).
"""

from dataclasses import dataclass
import argparse
import sys
from pathlib import Path


@dataclass(frozen=True)
class Token:
    tipo: str
    lexema: str
    linha: int
    coluna: int

    def __str__(self) -> str:
        return (
            f"Token(tipo={self.tipo}, lexema={self.lexema!r}, "
            f"linha={self.linha}, coluna={self.coluna})"
        )


class ErroLexico(Exception):
    """Erro encontrado durante a leitura dos caracteres do código-fonte."""


# Palavras reservadas da linguagem Lua usadas pela BNF.
PALAVRAS_RESERVADAS = {
    "local": "PALAVRA_RESERVADA_LOCAL",
    "if": "PALAVRA_RESERVADA_IF",
    "then": "PALAVRA_RESERVADA_THEN",
    "else": "PALAVRA_RESERVADA_ELSE",
    "end": "PALAVRA_RESERVADA_END",
    "while": "PALAVRA_RESERVADA_WHILE",
    "for": "PALAVRA_RESERVADA_FOR",
    "do": "PALAVRA_RESERVADA_DO",
    "and": "OPERADOR_LOGICO_AND",
    "or": "OPERADOR_LOGICO_OR",
    "not": "OPERADOR_LOGICO_NOT",
    "true": "LITERAL_BOOLEANO_TRUE",
    "false": "LITERAL_BOOLEANO_FALSE",
    "elseif": "PALAVRA_RESERVADA_ELSEIF",
	# Fora do escopo
    "function": "PALAVRA_RESERVADA_FUNCTION",
    "return": "PALAVRA_RESERVADA_RETURN",

}

# Estes nomes são terminais específicos da BNF do projeto, mas não são
# palavras reservadas da linguagem Lua propriamente dita.
NOMES_ESPECIAIS = {
    "print": "FUNCAO_PRINT",
    "io": "NOME_IO",
    "read": "METODO_READ",
    "tonumber": "FUNCAO_TONUMBER",
}

OPERADORES_COMPOSTOS = {
    "==": "OPERADOR_IGUAL",
    "~=": "OPERADOR_DIFERENTE",
    ">=": "OPERADOR_MAIOR_IGUAL",
    "<=": "OPERADOR_MENOR_IGUAL",
    "..": "OPERADOR_CONCATENACAO",
}

SIMBOLOS = {
    "=": "OPERADOR_ATRIBUICAO",
    "+": "OPERADOR_SOMA",
    "-": "OPERADOR_SUBTRACAO",
    "*": "OPERADOR_MULTIPLICACAO",
    "/": "OPERADOR_DIVISAO",
    ">": "OPERADOR_MAIOR",
    "<": "OPERADOR_MENOR",
    "(": "PARENTESE_ESQUERDO",
    ")": "PARENTESE_DIREITO",
    ",": "VIRGULA",
    ";": "PONTO_E_VIRGULA",
    ".": "PONTO",
}


class AnalisadorLexico:
    def __init__(self, codigo_fonte: str):
        self.codigo = codigo_fonte
        self.posicao = 0
        self.linha = 1
        self.coluna = 1
        self.tokens = []

    def terminou(self) -> bool:
        return self.posicao >= len(self.codigo)

    def olhar(self, deslocamento: int = 0) -> str:
        indice = self.posicao + deslocamento
        if indice >= len(self.codigo):
            return "\0"
        return self.codigo[indice]

    def avancar(self) -> str:
        """Consome um caractere e atualiza linha e coluna."""
        caractere = self.codigo[self.posicao]
        self.posicao += 1
        if caractere == "\n":
            self.linha += 1
            self.coluna = 1
        else:
            self.coluna += 1
        return caractere

    def adicionar_token(self, tipo: str, inicio: int, linha: int, coluna: int):
        lexema = self.codigo[inicio:self.posicao]
        self.tokens.append(Token(tipo, lexema, linha, coluna))

    @staticmethod
    def eh_letra(caractere: str) -> bool:
        return caractere.isascii() and caractere.isalpha()

    @staticmethod
    def eh_digito(caractere: str) -> bool:
        return "0" <= caractere <= "9"

    def ignorar_espacos(self):
        while self.olhar().isspace():
            self.avancar()

    def ignorar_comentario(self):
        """Ignora comentários Lua de linha e o formato simples --[[ ... ]]."""
        linha_inicio, coluna_inicio = self.linha, self.coluna

        # Comentário de bloco: --[[ texto ]]
        if self.olhar() == "-" and self.olhar(1) == "-" and self.olhar(2) == "[" and self.olhar(3) == "[":
            for _ in range(4):
                self.avancar()

            while not self.terminou():
                if self.olhar() == "]" and self.olhar(1) == "]":
                    self.avancar()
                    self.avancar()
                    return
                self.avancar()

            raise ErroLexico(
                f"Comentário de bloco não terminado (linha {linha_inicio}, coluna {coluna_inicio})."
            )

        # Comentário de linha: -- texto até a quebra de linha.
        self.avancar()
        self.avancar()
        while not self.terminou() and self.olhar() != "\n":
            self.avancar()

    def ler_identificador_ou_palavra(self):
        inicio = self.posicao
        linha_inicio, coluna_inicio = self.linha, self.coluna

        self.avancar()  # primeira letra ou '_'
        while self.eh_letra(self.olhar()) or self.eh_digito(self.olhar()) or self.olhar() == "_":
            self.avancar()

        lexema = self.codigo[inicio:self.posicao]
        tipo = PALAVRAS_RESERVADAS.get(lexema)
        if tipo is None:
            tipo = NOMES_ESPECIAIS.get(lexema, "IDENTIFICADOR")

        self.tokens.append(Token(tipo, lexema, linha_inicio, coluna_inicio))

    def ler_numero(self):
        inicio = self.posicao
        linha_inicio, coluna_inicio = self.linha, self.coluna

        if self.olhar() == ".":
            # Número decimal iniciado por ponto, por exemplo: .75
            self.avancar()
            while self.eh_digito(self.olhar()):
                self.avancar()
            tipo = "NUMERO_DECIMAL"
        else:
            while self.eh_digito(self.olhar()):
                self.avancar()

            # O ponto só pertence ao número quando vier seguido de dígito.
            if self.olhar() == "." and self.eh_digito(self.olhar(1)):
                self.avancar()
                while self.eh_digito(self.olhar()):
                    self.avancar()
                tipo = "NUMERO_DECIMAL"
            else:
                tipo = "NUMERO_INTEIRO"

        self.adicionar_token(tipo, inicio, linha_inicio, coluna_inicio)

    def ler_string(self):
        inicio = self.posicao
        linha_inicio, coluna_inicio = self.linha, self.coluna
        aspas = self.avancar()
        escapes_simples = {"a", "b", "f", "n", "r", "t", "v", "\\", "\"", "'"}

        while not self.terminou():
            caractere = self.olhar()

            if caractere == aspas:
                self.avancar()
                self.adicionar_token("STRING", inicio, linha_inicio, coluna_inicio)
                return

            if caractere == "\n":
                raise ErroLexico(
                    f"Quebra de linha dentro de string (linha {self.linha}, coluna {self.coluna})."
                )

            if caractere == "\\":
                self.avancar()
                if self.terminou():
                    break

                escape = self.olhar()
                if escape in escapes_simples:
                    self.avancar()
                elif self.eh_digito(escape):
                    # Lua aceita escape decimal com até três algarismos.
                    for _ in range(3):
                        if self.eh_digito(self.olhar()):
                            self.avancar()
                        else:
                            break
                else:
                    raise ErroLexico(
                        f"Sequência de escape inválida \\{escape} "
                        f"(linha {self.linha}, coluna {self.coluna})."
                    )
            else:
                self.avancar()

        raise ErroLexico(
            f"String não terminada (linha {linha_inicio}, coluna {coluna_inicio})."
        )

    def analisar(self):
        while not self.terminou():
            caractere = self.olhar()

            if caractere.isspace():
                self.ignorar_espacos()
                continue

            if caractere == "-" and self.olhar(1) == "-":
                self.ignorar_comentario()
                continue

            if self.eh_letra(caractere) or caractere == "_":
                self.ler_identificador_ou_palavra()
                continue

            if self.eh_digito(caractere) or (caractere == "." and self.eh_digito(self.olhar(1))):
                self.ler_numero()
                continue

            if caractere in ("\"", "'"):
                self.ler_string()
                continue

            # Operadores de dois caracteres devem ser reconhecidos antes
            # dos operadores de um caractere (regra do maior casamento).
            dois_caracteres = caractere + self.olhar(1)
            if dois_caracteres in OPERADORES_COMPOSTOS:
                inicio = self.posicao
                linha_inicio, coluna_inicio = self.linha, self.coluna
                self.avancar()
                self.avancar()
                self.adicionar_token(
                    OPERADORES_COMPOSTOS[dois_caracteres], inicio, linha_inicio, coluna_inicio
                )
                continue

            if caractere in SIMBOLOS:
                inicio = self.posicao
                linha_inicio, coluna_inicio = self.linha, self.coluna
                self.avancar()
                self.adicionar_token(SIMBOLOS[caractere], inicio, linha_inicio, coluna_inicio)
                continue

            raise ErroLexico(
                f"Caractere inesperado {caractere!r} "
                f"(linha {self.linha}, coluna {self.coluna})."
            )

        self.tokens.append(Token("EOF", "", self.linha, self.coluna))
        return self.tokens


def main():
    parser = argparse.ArgumentParser(
        description="Analisa lexicalmente o subconjunto de Lua com while e for numerico."
    )
    parser.add_argument("arquivo", help="caminho do arquivo .lua que será analisado")
    parser.add_argument(
        "-o", "--saida",
        help=(
            "caminho do arquivo que receberá os tokens; "
            "por padrão, será criado <nome_do_arquivo>_tokens.txt"
        ),
    )
    argumentos = parser.parse_args()

    caminho = Path(argumentos.arquivo)
    # Remove o sufixo "_estendido" do nome-base, quando existir, para
    # manter o mesmo padrão de nome usado pelo analisador principal.
    nome_base = caminho.stem.removesuffix("_estendido")
    caminho_saida = (
        Path(argumentos.saida)
        if argumentos.saida
        else caminho.with_name(f"{nome_base}_tokens.txt")
    )

    # Evita que o arquivo de saída sobrescreva acidentalmente o código-fonte.
    if caminho.resolve() == caminho_saida.resolve():
        print("Erro: o arquivo de saída não pode ser o próprio arquivo-fonte.", file=sys.stderr)
        return 1

    try:
        codigo = caminho.read_text(encoding="utf-8")
        analisador = AnalisadorLexico(codigo)
        tokens = analisador.analisar()

        # Cada token é gravado em uma linha do arquivo de saída.
        conteudo = "\n".join(str(token) for token in tokens) + "\n"
        caminho_saida.write_text(conteudo, encoding="utf-8")

        print(f"Análise léxica concluída com sucesso.")
        print(f"Quantidade de tokens: {len(tokens) - 1}")  # EOF não é contado.
        print(f"Arquivo de tokens criado: {caminho_saida}")

    except OSError as erro:
        print(f"Erro ao ler ou gravar arquivo: {erro}", file=sys.stderr)
        return 1
    except ErroLexico as erro:
        print(f"ERRO LÉXICO: {erro}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
