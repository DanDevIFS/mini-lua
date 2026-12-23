#!/usr/bin/env python3
"""Parser e analisador semantico da Mini-Lua.

Uso:
    python analisador_sintatico.py programa.mlua
    python analisador_sintatico.py programa.mlua -o programa_ast.json

O modulo reutiliza o analisador_lexico.py, constroi uma AST e verifica
regras semanticas basicas (declaracao, escopo e compatibilidade de tipos).
"""

from __future__ import annotations

from dataclasses import dataclass, fields, is_dataclass
import argparse
import json
from pathlib import Path
import sys
from typing import Any

from analisador_lexico import AnalisadorLexico, ErroLexico, Token


# ---------------------------------------------------------------------------
# AST: nos produzidos pelo parser
# ---------------------------------------------------------------------------

@dataclass
class Programa:
    comandos: list[Any]
    linha: int
    coluna: int


@dataclass
class Declaracao:
    tipo: str
    nome: str
    inicializador: Any | None
    linha: int
    coluna: int


@dataclass
class Atribuicao:
    nome: str
    valor: Any
    linha: int
    coluna: int


@dataclass
class Entrada:
    nome: str
    linha: int
    coluna: int


@dataclass
class Saida:
    argumentos: list[Any]
    linha: int
    coluna: int


@dataclass
class Condicional:
    condicao: Any
    bloco_entao: list[Any]
    bloco_senao: list[Any] | None
    linha: int
    coluna: int


@dataclass
class Enquanto:
    condicao: Any
    corpo: list[Any]
    linha: int
    coluna: int


@dataclass
class Para:
    nome: str
    inicio: Any
    limite: Any
    passo: Any | None
    corpo: list[Any]
    linha: int
    coluna: int


@dataclass
class Literal:
    valor: Any
    tipo: str
    linha: int
    coluna: int


@dataclass
class Variavel:
    nome: str
    linha: int
    coluna: int


@dataclass
class Binaria:
    esquerda: Any
    operador: str
    direita: Any
    linha: int
    coluna: int


@dataclass
class Unaria:
    operador: str
    operando: Any
    linha: int
    coluna: int


# ---------------------------------------------------------------------------
# Erros
# ---------------------------------------------------------------------------

class ErroSintatico(Exception):
    """Erro de sintaxe com localizacao no arquivo-fonte."""


@dataclass
class DiagnosticoSemantico:
    mensagem: str
    linha: int
    coluna: int

    def __str__(self) -> str:
        return f"Erro semantico (linha {self.linha}, coluna {self.coluna}): {self.mensagem}"


# ---------------------------------------------------------------------------
# Parser descendente recursivo
# ---------------------------------------------------------------------------

TIPOS_DECLARACAO = {
    "KW_INTEIRO": "inteiro",
    "KW_REAL": "real",
    "KW_TEXTO": "texto",
}

OPERADORES_RELACIONAIS = {
    "OP_MAIOR", "OP_MENOR", "OP_MAIOR_IGUAL", "OP_MENOR_IGUAL",
    "OP_IGUAL", "OP_DIFERENTE",
}

NOMES_OPERADORES = {
    "OP_OU": "||",
    "OP_E": "&&",
    "OP_IGUAL": "==",
    "OP_DIFERENTE": "!=",
    "OP_MAIOR": ">",
    "OP_MENOR": "<",
    "OP_MAIOR_IGUAL": ">=",
    "OP_MENOR_IGUAL": "<=",
    "OP_SOMA": "+",
    "OP_SUBTRACAO": "-",
    "OP_MULTIPLICACAO": "*",
    "OP_DIVISAO": "/",
    "OP_NAO": "!",
}


class Parser:
    def __init__(self, tokens: list[Token]):
        if not tokens:
            raise ValueError("A lista de tokens nao pode estar vazia")
        self.tokens = tokens
        self.posicao = 0

    @property
    def atual(self) -> Token:
        return self.tokens[min(self.posicao, len(self.tokens) - 1)]

    def olhar(self, deslocamento: int = 1) -> Token:
        indice = self.posicao + deslocamento
        return self.tokens[min(indice, len(self.tokens) - 1)]

    def avancar(self) -> Token:
        token = self.atual
        if token.tipo != "EOF":
            self.posicao += 1
        return token

    def aceitar(self, tipo: str) -> Token | None:
        if self.atual.tipo == tipo:
            return self.avancar()
        return None

    def esperar(self, tipo: str, descricao: str | None = None) -> Token:
        if self.atual.tipo == tipo:
            return self.avancar()
        esperado = descricao or tipo
        encontrado = f"{self.atual.tipo} ({self.atual.lexema!r})"
        raise ErroSintatico(
            f"Esperado {esperado}, mas encontrado {encontrado} "
            f"na linha {self.atual.linha}, coluna {self.atual.coluna}."
        )

    def parse(self) -> Programa:
        inicio = self.atual
        comandos = self._bloco({"EOF"})
        self.esperar("EOF", "fim do arquivo")
        return Programa(comandos, inicio.linha, inicio.coluna)

    def _bloco(self, terminadores: set[str]) -> list[Any]:
        comandos: list[Any] = []
        while self.atual.tipo not in terminadores and self.atual.tipo != "EOF":
            posicao_anterior = self.posicao
            comandos.append(self._comando())
            if self.posicao == posicao_anterior:
                raise RuntimeError("O parser nao avancou durante a leitura de um comando")
        return comandos

    def _comando(self) -> Any:
        tipo = self.atual.tipo
        if tipo in TIPOS_DECLARACAO:
            no = self._declaracao()
            self.esperar("PONTO_E_VIRGULA", "';' apos a declaracao")
            return no
        if tipo == "IDENTIFICADOR":
            no = self._atribuicao()
            self.esperar("PONTO_E_VIRGULA", "';' apos a atribuicao")
            return no
        if tipo == "KW_LEIA":
            no = self._entrada()
            self.esperar("PONTO_E_VIRGULA", "';' apos o comando leia")
            return no
        if tipo == "KW_ESCREVA":
            no = self._saida()
            self.esperar("PONTO_E_VIRGULA", "';' apos o comando escreva")
            return no
        if tipo == "KW_SE":
            return self._condicional()
        if tipo == "KW_ENQUANTO":
            return self._enquanto()
        if tipo == "KW_PARA":
            return self._para()
        raise ErroSintatico(
            f"Inicio de comando inesperado: {tipo} ({self.atual.lexema!r}) "
            f"na linha {self.atual.linha}, coluna {self.atual.coluna}."
        )

    def _declaracao(self) -> Declaracao:
        token_tipo = self.avancar()
        nome = self.esperar("IDENTIFICADOR", "identificador apos o tipo")
        inicializador = None
        if self.aceitar("OP_ATRIBUICAO"):
            inicializador = self._expressao()
        return Declaracao(
            TIPOS_DECLARACAO[token_tipo.tipo], nome.lexema, inicializador,
            token_tipo.linha, token_tipo.coluna,
        )

    def _atribuicao(self) -> Atribuicao:
        nome = self.esperar("IDENTIFICADOR")
        self.esperar("OP_ATRIBUICAO", "'=' na atribuicao")
        valor = self._expressao()
        return Atribuicao(nome.lexema, valor, nome.linha, nome.coluna)

    def _entrada(self) -> Entrada:
        inicio = self.esperar("KW_LEIA")
        self.esperar("PARENTESE_ESQUERDO", "'(' apos leia")
        nome = self.esperar("IDENTIFICADOR", "identificador dentro de leia")
        self.esperar("PARENTESE_DIREITO", "')' apos o identificador")
        return Entrada(nome.lexema, inicio.linha, inicio.coluna)

    def _saida(self) -> Saida:
        inicio = self.esperar("KW_ESCREVA")
        self.esperar("PARENTESE_ESQUERDO", "'(' apos escreva")
        argumentos: list[Any] = []
        if self.atual.tipo != "PARENTESE_DIREITO":
            argumentos.append(self._expressao())
            while self.aceitar("VIRGULA"):
                argumentos.append(self._expressao())
        self.esperar("PARENTESE_DIREITO", "')' apos os argumentos de escreva")
        return Saida(argumentos, inicio.linha, inicio.coluna)

    def _condicional(self) -> Condicional:
        inicio = self.esperar("KW_SE")
        condicao = self._expressao()
        self.esperar("KW_DO", "'do' apos a condicao de se")
        bloco_entao = self._bloco({"KW_SENAO", "KW_END"})
        bloco_senao = None
        if self.aceitar("KW_SENAO"):
            bloco_senao = self._bloco({"KW_END"})
        self.esperar("KW_END", "'end' para fechar se")
        return Condicional(condicao, bloco_entao, bloco_senao, inicio.linha, inicio.coluna)

    def _enquanto(self) -> Enquanto:
        inicio = self.esperar("KW_ENQUANTO")
        condicao = self._expressao()
        self.esperar("KW_DO", "'do' apos a condicao de enquanto")
        corpo = self._bloco({"KW_END"})
        self.esperar("KW_END", "'end' para fechar enquanto")
        return Enquanto(condicao, corpo, inicio.linha, inicio.coluna)

    def _para(self) -> Para:
        inicio_token = self.esperar("KW_PARA")
        nome = self.esperar("IDENTIFICADOR", "identificador do para")
        self.esperar("OP_ATRIBUICAO", "'=' apos o identificador do para")
        inicio = self._expressao()
        self.esperar("VIRGULA", "',' entre inicio e limite do para")
        limite = self._expressao()
        passo = None
        if self.aceitar("VIRGULA"):
            passo = self._expressao()
        self.esperar("KW_DO", "'do' apos os parametros do para")
        corpo = self._bloco({"KW_END"})
        self.esperar("KW_END", "'end' para fechar para")
        return Para(nome.lexema, inicio, limite, passo, corpo, inicio_token.linha, inicio_token.coluna)

    # Precedencia: ||, &&, relacional, aditiva, multiplicativa, unaria.
    # A concatenacao nao pertence ao escopo desta Mini-Lua.
    def _expressao(self) -> Any:
        return self._expressao_ou()

    def _expressao_ou(self) -> Any:
        no = self._expressao_e()
        while self.atual.tipo == "OP_OU":
            op = self.avancar()
            direita = self._expressao_e()
            no = Binaria(no, "||", direita, op.linha, op.coluna)
        return no

    def _expressao_e(self) -> Any:
        no = self._comparacao()
        while self.atual.tipo == "OP_E":
            op = self.avancar()
            direita = self._comparacao()
            no = Binaria(no, "&&", direita, op.linha, op.coluna)
        return no

    def _comparacao(self) -> Any:
        no = self._expressao_aditiva()
        if self.atual.tipo in OPERADORES_RELACIONAIS:
            op = self.avancar()
            direita = self._expressao_aditiva()
            no = Binaria(no, NOMES_OPERADORES[op.tipo], direita, op.linha, op.coluna)
            if self.atual.tipo in OPERADORES_RELACIONAIS:
                token = self.atual
                raise ErroSintatico(
                    f"Comparacoes encadeadas nao sao permitidas; operador "
                    f"{token.lexema!r} inesperado na linha {token.linha}, coluna {token.coluna}."
                )
        return no

    def _expressao_aditiva(self) -> Any:
        no = self._expressao_multiplicativa()
        while self.atual.tipo in {"OP_SOMA", "OP_SUBTRACAO"}:
            op = self.avancar()
            direita = self._expressao_multiplicativa()
            no = Binaria(no, NOMES_OPERADORES[op.tipo], direita, op.linha, op.coluna)
        return no

    def _expressao_multiplicativa(self) -> Any:
        no = self._expressao_unaria()
        while self.atual.tipo in {"OP_MULTIPLICACAO", "OP_DIVISAO"}:
            op = self.avancar()
            direita = self._expressao_unaria()
            no = Binaria(no, NOMES_OPERADORES[op.tipo], direita, op.linha, op.coluna)
        return no

    def _expressao_unaria(self) -> Any:
        if self.atual.tipo in {"OP_NAO", "OP_SUBTRACAO"}:
            op = self.avancar()
            return Unaria(NOMES_OPERADORES[op.tipo], self._expressao_unaria(), op.linha, op.coluna)
        return self._valor()

    def _valor(self) -> Any:
        token = self.atual
        if self.aceitar("NUMERO_INTEIRO"):
            return Literal(int(token.lexema), "inteiro", token.linha, token.coluna)
        if self.aceitar("NUMERO_REAL"):
            return Literal(float(token.lexema), "real", token.linha, token.coluna)
        if self.aceitar("STRING"):
            return Literal(token.lexema[1:-1], "texto", token.linha, token.coluna)
        if self.aceitar("IDENTIFICADOR"):
            return Variavel(token.lexema, token.linha, token.coluna)
        if self.aceitar("PARENTESE_ESQUERDO"):
            expressao = self._expressao()
            self.esperar("PARENTESE_DIREITO", "')' para fechar a expressao")
            return expressao
        raise ErroSintatico(
            f"Esperado numero, texto, identificador ou '('; encontrado "
            f"{token.tipo} ({token.lexema!r}) na linha {token.linha}, coluna {token.coluna}."
        )


# ---------------------------------------------------------------------------
# Analise semantica
# ---------------------------------------------------------------------------

@dataclass
class Simbolo:
    tipo: str
    linha: int
    coluna: int


class AnalisadorSemantico:
    TIPOS_NUMERICOS = {"inteiro", "real"}

    def __init__(self):
        self.escopos: list[dict[str, Simbolo]] = [{}]
        self.erros: list[DiagnosticoSemantico] = []

    def _erro(self, mensagem: str, no: Any) -> None:
        self.erros.append(DiagnosticoSemantico(mensagem, no.linha, no.coluna))

    def _declarar(self, nome: str, simbolo: Simbolo, no: Any) -> None:
        atual = self.escopos[-1]
        if nome in atual:
            self._erro(f"Variavel '{nome}' ja foi declarada neste bloco.", no)
            return
        atual[nome] = simbolo

    def _buscar(self, nome: str, no: Any) -> Simbolo | None:
        for escopo in reversed(self.escopos):
            if nome in escopo:
                return escopo[nome]
        self._erro(f"Variavel '{nome}' foi utilizada antes de ser declarada.", no)
        return None

    def _compativel(self, destino: str, origem: str) -> bool:
        if destino == origem:
            return True
        # Conversao segura permitida: inteiro -> real. O inverso pode perder precisao.
        return destino == "real" and origem == "inteiro"

    def analisar(self, programa: Programa) -> list[DiagnosticoSemantico]:
        self._bloco(programa.comandos, novo_escopo=False)
        return self.erros

    def _bloco(self, comandos: list[Any], novo_escopo: bool = True) -> None:
        if novo_escopo:
            self.escopos.append({})
        try:
            for comando in comandos:
                self._comando(comando)
        finally:
            if novo_escopo:
                self.escopos.pop()

    def _comando(self, no: Any) -> None:
        if isinstance(no, Declaracao):
            tipo_inicializador = self._expressao(no.inicializador) if no.inicializador is not None else None
            self._declarar(no.nome, Simbolo(no.tipo, no.linha, no.coluna), no)
            if tipo_inicializador is not None and not self._compativel(no.tipo, tipo_inicializador):
                self._erro(
                    f"Tipos incompativeis na inicializacao de '{no.nome}': "
                    f"esperado '{no.tipo}', recebido '{tipo_inicializador}'.",
                    no,
                )
            return

        if isinstance(no, Atribuicao):
            simbolo = self._buscar(no.nome, no)
            tipo_valor = self._expressao(no.valor)
            if simbolo is not None and not self._compativel(simbolo.tipo, tipo_valor):
                self._erro(
                    f"Tipos incompativeis na atribuicao de '{no.nome}': "
                    f"variavel do tipo '{simbolo.tipo}' recebeu '{tipo_valor}'.",
                    no,
                )
            return

        if isinstance(no, Entrada):
            self._buscar(no.nome, no)
            return

        if isinstance(no, Saida):
            for argumento in no.argumentos:
                self._expressao(argumento)
            return

        if isinstance(no, Condicional):
            tipo_condicao = self._expressao(no.condicao)
            if tipo_condicao != "logico":
                self._erro(f"A condicao de 'se' deve ser logica, mas recebeu '{tipo_condicao}'.", no)
            self._bloco(no.bloco_entao)
            if no.bloco_senao is not None:
                self._bloco(no.bloco_senao)
            return

        if isinstance(no, Enquanto):
            tipo_condicao = self._expressao(no.condicao)
            if tipo_condicao != "logico":
                self._erro(f"A condicao de 'enquanto' deve ser logica, mas recebeu '{tipo_condicao}'.", no)
            self._bloco(no.corpo)
            return

        if isinstance(no, Para):
            tipos = [self._expressao(no.inicio), self._expressao(no.limite)]
            if no.passo is not None:
                tipos.append(self._expressao(no.passo))
            for tipo in tipos:
                if tipo not in self.TIPOS_NUMERICOS:
                    self._erro(f"Os valores de controle de 'para' devem ser numericos, mas foi recebido '{tipo}'.", no)
            tipo_indice = "real" if "real" in tipos else "inteiro"
            self.escopos.append({})
            try:
                self._declarar(no.nome, Simbolo(tipo_indice, no.linha, no.coluna), no)
                self._bloco(no.corpo)
            finally:
                self.escopos.pop()
            return

        raise TypeError(f"No de AST nao tratado semanticamente: {type(no).__name__}")

    def _expressao(self, no: Any) -> str:
        if isinstance(no, Literal):
            return no.tipo
        if isinstance(no, Variavel):
            simbolo = self._buscar(no.nome, no)
            return simbolo.tipo if simbolo is not None else "desconhecido"
        if isinstance(no, Unaria):
            tipo = self._expressao(no.operando)
            if no.operador == "-":
                if tipo not in self.TIPOS_NUMERICOS:
                    self._erro(f"O operador unario '-' exige numero, mas recebeu '{tipo}'.", no)
                    return "desconhecido"
                return tipo
            if no.operador == "!":
                if tipo != "logico":
                    self._erro(f"O operador '!' exige uma expressao logica, mas recebeu '{tipo}'.", no)
                    return "desconhecido"
                return "logico"
        if isinstance(no, Binaria):
            esquerda = self._expressao(no.esquerda)
            direita = self._expressao(no.direita)
            op = no.operador

            if op in {"+", "-", "*", "/"}:
                if esquerda not in self.TIPOS_NUMERICOS or direita not in self.TIPOS_NUMERICOS:
                    self._erro(
                        f"O operador '{op}' exige operandos numericos, mas recebeu "
                        f"'{esquerda}' e '{direita}'.",
                        no,
                    )
                    return "desconhecido"
                if op == "/" or "real" in {esquerda, direita}:
                    return "real"
                return "inteiro"

            if op in {">", "<", ">=", "<="}:
                if esquerda not in self.TIPOS_NUMERICOS or direita not in self.TIPOS_NUMERICOS:
                    self._erro(
                        f"O operador '{op}' exige operandos numericos, mas recebeu "
                        f"'{esquerda}' e '{direita}'.",
                        no,
                    )
                return "logico"

            if op in {"==", "!="}:
                ambos_numericos = esquerda in self.TIPOS_NUMERICOS and direita in self.TIPOS_NUMERICOS
                if esquerda != direita and not ambos_numericos and "desconhecido" not in {esquerda, direita}:
                    self._erro(
                        f"Nao e possivel comparar valores dos tipos '{esquerda}' e '{direita}' com '{op}'.",
                        no,
                    )
                return "logico"

            if op in {"&&", "||"}:
                if esquerda != "logico" or direita != "logico":
                    self._erro(
                        f"O operador '{op}' exige operandos logicos, mas recebeu "
                        f"'{esquerda}' e '{direita}'.",
                        no,
                    )
                return "logico"

        self._erro("Expressao com tipo nao reconhecido.", no)
        return "desconhecido"


# ---------------------------------------------------------------------------
# Serializacao da AST e interface de linha de comando
# ---------------------------------------------------------------------------

def ast_para_dict(objeto: Any) -> Any:
    if is_dataclass(objeto):
        return {
            "no": type(objeto).__name__,
            **{campo.name: ast_para_dict(getattr(objeto, campo.name)) for campo in fields(objeto)},
        }
    if isinstance(objeto, list):
        return [ast_para_dict(item) for item in objeto]
    return objeto


def main(argv: list[str] | None = None) -> int:
    argumentos_parser = argparse.ArgumentParser(
        description="Analisa a sintaxe e a semantica de um programa Mini-Lua."
    )
    argumentos_parser.add_argument("arquivo", help="arquivo-fonte .mlua")
    argumentos_parser.add_argument("-o", "--saida", help="arquivo JSON para salvar a AST")
    args = argumentos_parser.parse_args(argv)

    fonte_path = Path(args.arquivo)
    ast_path = Path(args.saida) if args.saida else fonte_path.with_name(f"{fonte_path.stem}_ast.json")

    try:
        codigo = fonte_path.read_text(encoding="utf-8")
        tokens = AnalisadorLexico(codigo).analisar()
        arvore = Parser(tokens).parse()
    except ErroLexico as erro:
        print(f"ERRO LEXICO: {erro}", file=sys.stderr)
        return 1
    except ErroSintatico as erro:
        print(f"ERRO SINTATICO: {erro}", file=sys.stderr)
        return 1
    except OSError as erro:
        print(f"ERRO DE ARQUIVO: {erro}", file=sys.stderr)
        return 1

    try:
        ast_path.write_text(
            json.dumps(ast_para_dict(arvore), ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
    except OSError as erro:
        print(f"ERRO AO GRAVAR AST: {erro}", file=sys.stderr)
        return 1

    semantico = AnalisadorSemantico()
    erros = semantico.analisar(arvore)
    print(f"Analise sintatica concluida: {len(tokens) - 1} tokens analisados.")
    print(f"AST salva em: {ast_path}")

    if erros:
        for erro in erros:
            print(erro, file=sys.stderr)
        print(f"Analise semantica encontrou {len(erros)} erro(s).", file=sys.stderr)
        return 1

    print("Analise semantica concluida sem erros.")
    print("Programa Mini-Lua valido sintatica e semanticamente.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
