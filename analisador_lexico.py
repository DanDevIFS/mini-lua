#!/usr/bin/env python3
"""Analisador lexico da linguagem didatica Mini-Lua.

Uso:
    python analisador_lexico.py programa.mlua
    python analisador_lexico.py programa.mlua -o tokens.txt

Por padrao, grava <nome_do_arquivo>_tokens.txt ao lado do fonte.
"""

from __future__ import annotations

from dataclasses import dataclass
import argparse
from pathlib import Path
import sys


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
    """Erro encontrado durante a analise dos caracteres do fonte."""


PALAVRAS_RESERVADAS = {
    "inteiro": "KW_INTEIRO",
    "real": "KW_REAL",
    "texto": "KW_TEXTO",
    "leia": "KW_LEIA",
    "escreva": "KW_ESCREVA",
    "se": "KW_SE",
    "senao": "KW_SENAO",
    "enquanto": "KW_ENQUANTO",
    "para": "KW_PARA",
    "do": "KW_DO",
    "end": "KW_END",
}

OPERADORES_COMPOSTOS = {
    ">=": "OP_MAIOR_IGUAL",
    "<=": "OP_MENOR_IGUAL",
    "==": "OP_IGUAL",
    "!=": "OP_DIFERENTE",
    "&&": "OP_E",
    "||": "OP_OU",
}

SIMBOLOS = {
    "=": "OP_ATRIBUICAO",
    "+": "OP_SOMA",
    "-": "OP_SUBTRACAO",
    "*": "OP_MULTIPLICACAO",
    "/": "OP_DIVISAO",
    ">": "OP_MAIOR",
    "<": "OP_MENOR",
    "!": "OP_NAO",
    "(": "PARENTESE_ESQUERDO",
    ")": "PARENTESE_DIREITO",
    ",": "VIRGULA",
    ";": "PONTO_E_VIRGULA",
}

ESCAPES_PERMITIDOS = {
    "n": "quebra de linha",
    "r": "retorno de carro",
    "t": "tabulacao",
    "\\": "barra invertida",
    "\"": "aspas duplas",
    "'": "aspas simples",
    "0": "caractere nulo",
}


class AnalisadorLexico:
    def __init__(self, codigo_fonte: str):
        if not isinstance(codigo_fonte, str):
            raise TypeError("codigo_fonte deve ser uma string")
        self.codigo = codigo_fonte
        self.posicao = 0
        self.linha = 1
        self.coluna = 1
        self.tokens: list[Token] = []

    def terminou(self) -> bool:
        return self.posicao >= len(self.codigo)

    def olhar(self, deslocamento: int = 0) -> str:
        indice = self.posicao + deslocamento
        if indice >= len(self.codigo):
            return "\0"
        return self.codigo[indice]

    def avancar(self) -> str:
        if self.terminou():
            return "\0"
        caractere = self.codigo[self.posicao]
        self.posicao += 1
        if caractere == "\n":
            self.linha += 1
            self.coluna = 1
        else:
            self.coluna += 1
        return caractere

    def adicionar_token(self, tipo: str, inicio: int, linha: int, coluna: int) -> None:
        lexema = self.codigo[inicio:self.posicao]
        self.tokens.append(Token(tipo, lexema, linha, coluna))

    @staticmethod
    def eh_letra(caractere: str) -> bool:
        return len(caractere) == 1 and caractere.isascii() and caractere.isalpha()

    @staticmethod
    def eh_digito(caractere: str) -> bool:
        return len(caractere) == 1 and "0" <= caractere <= "9"

    def ignorar_espacos(self) -> None:
        while not self.terminou() and self.olhar().isspace():
            self.avancar()

    def ignorar_comentario(self) -> None:
        linha_inicio, coluna_inicio = self.linha, self.coluna
        # Comentario de bloco: --[[ ... ]]. Nao e aninhado.
        if self.olhar(2) == "[" and self.olhar(3) == "[":
            for _ in range(4):
                self.avancar()
            while not self.terminou():
                if self.olhar() == "]" and self.olhar(1) == "]":
                    self.avancar()
                    self.avancar()
                    return
                self.avancar()
            raise ErroLexico(
                f"Comentario de bloco nao terminado (linha {linha_inicio}, coluna {coluna_inicio})."
            )

        # Comentario de linha: -- ate o fim da linha.
        self.avancar()
        self.avancar()
        while not self.terminou() and self.olhar() not in "\r\n":
            self.avancar()

    def ler_identificador_ou_palavra(self) -> None:
        inicio = self.posicao
        linha_inicio, coluna_inicio = self.linha, self.coluna
        self.avancar()
        while (
            self.eh_letra(self.olhar())
            or self.eh_digito(self.olhar())
            or self.olhar() == "_"
        ):
            self.avancar()
        lexema = self.codigo[inicio:self.posicao]
        tipo = PALAVRAS_RESERVADAS.get(lexema, "IDENTIFICADOR")
        self.tokens.append(Token(tipo, lexema, linha_inicio, coluna_inicio))

    def ler_numero(self) -> None:
        inicio = self.posicao
        linha_inicio, coluna_inicio = self.linha, self.coluna

        if self.olhar() == ".":
            self.avancar()
            while self.eh_digito(self.olhar()):
                self.avancar()
            tipo = "NUMERO_REAL"
        else:
            while self.eh_digito(self.olhar()):
                self.avancar()
            if self.olhar() == "." and self.eh_digito(self.olhar(1)):
                self.avancar()
                while self.eh_digito(self.olhar()):
                    self.avancar()
                tipo = "NUMERO_REAL"
            else:
                tipo = "NUMERO_INTEIRO"

        self.adicionar_token(tipo, inicio, linha_inicio, coluna_inicio)

    def ler_string(self) -> None:
        inicio = self.posicao
        linha_inicio, coluna_inicio = self.linha, self.coluna
        aspas = self.avancar()

        while not self.terminou():
            caractere = self.olhar()
            if caractere == aspas:
                self.avancar()
                self.adicionar_token("STRING", inicio, linha_inicio, coluna_inicio)
                return

            if caractere in "\r\n":
                raise ErroLexico(
                    f"Quebra de linha dentro de string (linha {self.linha}, coluna {self.coluna})."
                )

            if caractere == "\\":
                self.avancar()
                if self.terminou():
                    break
                escape = self.olhar()
                if escape not in ESCAPES_PERMITIDOS:
                    raise ErroLexico(
                        f"Sequencia de escape invalida \\{escape} "
                        f"(linha {self.linha}, coluna {self.coluna})."
                    )
                self.avancar()
            else:
                self.avancar()

        raise ErroLexico(
            f"String nao terminada (linha {linha_inicio}, coluna {coluna_inicio})."
        )

    def analisar(self) -> list[Token]:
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

            if self.eh_digito(caractere) or (
                caractere == "." and self.eh_digito(self.olhar(1))
            ):
                self.ler_numero()
                continue

            if caractere in ("\"", "'"):
                self.ler_string()
                continue

            dois_caracteres = caractere + self.olhar(1)
            if dois_caracteres in OPERADORES_COMPOSTOS:
                inicio = self.posicao
                linha_inicio, coluna_inicio = self.linha, self.coluna
                self.avancar()
                self.avancar()
                self.adicionar_token(
                    OPERADORES_COMPOSTOS[dois_caracteres],
                    inicio,
                    linha_inicio,
                    coluna_inicio,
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


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Analisa lexicalmente um programa escrito em Mini-Lua."
    )
    parser.add_argument("arquivo", help="caminho do arquivo-fonte .mlua")
    parser.add_argument(
        "-o", "--saida",
        help="caminho do arquivo de tokens (padrao: <fonte>_tokens.txt)",
    )
    argumentos = parser.parse_args(argv)

    caminho = Path(argumentos.arquivo)
    caminho_saida = (
        Path(argumentos.saida)
        if argumentos.saida
        else caminho.with_name(f"{caminho.stem}_tokens.txt")
    )

    try:
        if caminho.resolve() == caminho_saida.resolve():
            print("Erro: a saida nao pode sobrescrever o arquivo-fonte.", file=sys.stderr)
            return 1

        codigo = caminho.read_text(encoding="utf-8")
        tokens = AnalisadorLexico(codigo).analisar()
        conteudo = "\n".join(str(token) for token in tokens) + "\n"
        caminho_saida.write_text(conteudo, encoding="utf-8")
        print("Analise lexica concluida com sucesso.")
        print(f"Tokens encontrados: {len(tokens) - 1}")
        print(f"Arquivo de tokens: {caminho_saida}")
        return 0
    except ErroLexico as erro:
        print(f"ERRO LEXICO: {erro}", file=sys.stderr)
        return 1
    except OSError as erro:
        print(f"Erro ao ler ou gravar arquivo: {erro}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
