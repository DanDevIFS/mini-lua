"""Testes unitários do analisador léxico do projeto.

Execute nesta pasta:
    python -m unittest -v

Ou, na pasta que contém esta pasta:
    python -m unittest discover -s testes_analisador_lexico -p "test_*.py" -v

Os testes usam apenas a biblioteca padrão unittest do Python.
"""

import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

try:
    # Importação usada quando os testes são descobertos a partir da pasta pai.
    from .analisador_lexico_lua import AnalisadorLexico, ErroLexico, main
except ImportError:
    # Importação usada quando o comando é executado dentro desta pasta.
    from analisador_lexico_lua import AnalisadorLexico, ErroLexico, main


class TestAnalisadorLexico(unittest.TestCase):
    """Testa o reconhecimento dos tokens e dos erros léxicos."""

    def analisar(self, codigo):
        """Executa o analisador e devolve os tokens produzidos."""
        return AnalisadorLexico(codigo).analisar()

    def tokens_sem_eof(self, codigo):
        """Devolve os tokens sem o marcador final EOF."""
        return self.analisar(codigo)[:-1]

    def test_codigo_vazio_produz_apenas_eof(self):
        tokens = self.analisar("")
        self.assertEqual(len(tokens), 1)
        self.assertEqual(tokens[0].tipo, "EOF")
        self.assertEqual(tokens[0].lexema, "")
        self.assertEqual((tokens[0].linha, tokens[0].coluna), (1, 1))

    def test_identificador_e_palavra_reservada(self):
        tokens = self.tokens_sem_eof("local localidade nome_2")
        self.assertEqual(
            [(t.tipo, t.lexema) for t in tokens],
            [
                ("PALAVRA_RESERVADA_LOCAL", "local"),
                ("IDENTIFICADOR", "localidade"),
                ("IDENTIFICADOR", "nome_2"),
            ],
        )

    def test_palavras_reservadas_de_repeticao_e_condicional(self):
        tokens = self.tokens_sem_eof("while for do if then else end")
        self.assertEqual(
            [t.tipo for t in tokens],
            [
                "PALAVRA_RESERVADA_WHILE",
                "PALAVRA_RESERVADA_FOR",
                "PALAVRA_RESERVADA_DO",
                "PALAVRA_RESERVADA_IF",
                "PALAVRA_RESERVADA_THEN",
                "PALAVRA_RESERVADA_ELSE",
                "PALAVRA_RESERVADA_END",
            ],
        )

    def test_nomes_especiais(self):
        tokens = self.tokens_sem_eof("print io read tonumber")
        self.assertEqual(
            [t.tipo for t in tokens],
            ["FUNCAO_PRINT", "NOME_IO", "METODO_READ", "FUNCAO_TONUMBER"],
        )

    def test_palavras_reservadas_adicionais_reconhecidas_lexicamente(self):
        tokens = self.tokens_sem_eof("elseif function return")
        self.assertEqual(
            [t.tipo for t in tokens],
            [
                "PALAVRA_RESERVADA_ELSEIF",
                "PALAVRA_RESERVADA_FUNCTION",
                "PALAVRA_RESERVADA_RETURN",
            ],
        )

    def test_numeros_inteiros_e_decimais(self):
        tokens = self.tokens_sem_eof("0 42 3.14 .75")
        self.assertEqual(
            [(t.tipo, t.lexema) for t in tokens],
            [
                ("NUMERO_INTEIRO", "0"),
                ("NUMERO_INTEIRO", "42"),
                ("NUMERO_DECIMAL", "3.14"),
                ("NUMERO_DECIMAL", ".75"),
            ],
        )

    def test_strings_com_aspas_simples_duplas_e_escape(self):
        tokens = self.tokens_sem_eof(r'''"Ana" 'texto' "linha\n2"''')
        self.assertEqual([t.tipo for t in tokens], ["STRING", "STRING", "STRING"])
        self.assertEqual([t.lexema for t in tokens], ['"Ana"', "'texto'", r'"linha\n2"'])

    def test_operadores_compostos_sao_um_unico_token(self):
        tokens = self.tokens_sem_eof("== ~= >= <= ..")
        self.assertEqual(
            [(t.tipo, t.lexema) for t in tokens],
            [
                ("OPERADOR_IGUAL", "=="),
                ("OPERADOR_DIFERENTE", "~="),
                ("OPERADOR_MAIOR_IGUAL", ">="),
                ("OPERADOR_MENOR_IGUAL", "<="),
                ("OPERADOR_CONCATENACAO", ".."),
            ],
        )

    def test_operadores_e_simbolos_individuais(self):
        tokens = self.tokens_sem_eof("= + - * / > < ( ) , ; .")
        self.assertEqual(
            [t.tipo for t in tokens],
            [
                "OPERADOR_ATRIBUICAO",
                "OPERADOR_SOMA",
                "OPERADOR_SUBTRACAO",
                "OPERADOR_MULTIPLICACAO",
                "OPERADOR_DIVISAO",
                "OPERADOR_MAIOR",
                "OPERADOR_MENOR",
                "PARENTESE_ESQUERDO",
                "PARENTESE_DIREITO",
                "VIRGULA",
                "PONTO_E_VIRGULA",
                "PONTO",
            ],
        )

    def test_espacos_e_comentarios_sao_ignorados(self):
        codigo = (
            "local x = 1 -- comentario de linha\n"
            "--[[ comentario de bloco\nsegunda linha ]]\n"
            "print(x)"
        )
        tokens = self.analisar(codigo)
        self.assertEqual(
            [(t.tipo, t.lexema) for t in tokens],
            [
                ("PALAVRA_RESERVADA_LOCAL", "local"),
                ("IDENTIFICADOR", "x"),
                ("OPERADOR_ATRIBUICAO", "="),
                ("NUMERO_INTEIRO", "1"),
                ("FUNCAO_PRINT", "print"),
                ("PARENTESE_ESQUERDO", "("),
                ("IDENTIFICADOR", "x"),
                ("PARENTESE_DIREITO", ")"),
                ("EOF", ""),
            ],
        )
        self.assertEqual((tokens[-2].linha, tokens[-2].coluna), (4, 8))

    def test_linha_e_coluna_dos_tokens(self):
        tokens = self.analisar("local x = 10\nprint(x)")
        self.assertEqual(
            [(t.lexema, t.linha, t.coluna) for t in tokens],
            [
                ("local", 1, 1),
                ("x", 1, 7),
                ("=", 1, 9),
                ("10", 1, 11),
                ("print", 2, 1),
                ("(", 2, 6),
                ("x", 2, 7),
                (")", 2, 8),
                ("", 2, 9),
            ],
        )

    def test_caractere_inesperado_gera_erro(self):
        with self.assertRaisesRegex(ErroLexico, "Caractere inesperado"):
            self.analisar("local x = @10")

    def test_string_nao_terminada_gera_erro(self):
        with self.assertRaisesRegex(ErroLexico, "String não terminada"):
            self.analisar('local nome = "Ana')

    def test_quebra_de_linha_dentro_de_string_gera_erro(self):
        with self.assertRaisesRegex(ErroLexico, "Quebra de linha dentro de string"):
            self.analisar('"primeira linha\nsegunda linha"')

    def test_escape_invalido_gera_erro(self):
        with self.assertRaisesRegex(ErroLexico, "Sequência de escape inválida"):
            self.analisar(r'"texto\q"')

    def test_comentario_de_bloco_nao_terminado_gera_erro(self):
        with self.assertRaisesRegex(ErroLexico, "Comentário de bloco não terminado"):
            self.analisar("--[[ comentário sem fechamento")


class TestArquivoDeSaida(unittest.TestCase):
    """Testa a integração da função main com arquivos temporários."""

    def test_main_cria_arquivo_de_tokens(self):
        with tempfile.TemporaryDirectory() as pasta:
            origem = Path(pasta) / "programa.lua"
            saida = Path(pasta) / "programa_tokens.txt"
            origem.write_text("local x = 7", encoding="utf-8")

            stdout = io.StringIO()
            with patch.object(sys, "argv", ["analisador_lexico_lua_estendido.py", str(origem)]):
                with contextlib.redirect_stdout(stdout):
                    codigo_saida = main()

            self.assertEqual(codigo_saida, 0)
            self.assertTrue(saida.exists())
            conteudo = saida.read_text(encoding="utf-8")
            self.assertIn("PALAVRA_RESERVADA_LOCAL", conteudo)
            self.assertIn("NUMERO_INTEIRO", conteudo)
            self.assertIn("Token(tipo=EOF", conteudo)
            self.assertIn("Arquivo de tokens criado", stdout.getvalue())

    def test_main_aceita_caminho_de_saida_personalizado(self):
        with tempfile.TemporaryDirectory() as pasta:
            origem = Path(pasta) / "programa.lua"
            saida = Path(pasta) / "resultado.txt"
            origem.write_text("print(1)", encoding="utf-8")

            with patch.object(
                sys,
                "argv",
                ["analisador_lexico_lua_estendido.py", str(origem), "-o", str(saida)],
            ):
                with contextlib.redirect_stdout(io.StringIO()):
                    codigo_saida = main()

            self.assertEqual(codigo_saida, 0)
            self.assertTrue(saida.exists())

    def test_main_nao_cria_saida_quando_ha_erro_lexico(self):
        with tempfile.TemporaryDirectory() as pasta:
            origem = Path(pasta) / "programa.lua"
            saida = Path(pasta) / "programa_tokens.txt"
            origem.write_text("local x = @", encoding="utf-8")

            stderr = io.StringIO()
            with patch.object(sys, "argv", ["analisador_lexico_lua_estendido.py", str(origem)]):
                with contextlib.redirect_stderr(stderr):
                    codigo_saida = main()

            self.assertEqual(codigo_saida, 1)
            self.assertFalse(saida.exists())
            self.assertIn("ERRO LÉXICO", stderr.getvalue())


if __name__ == "__main__":
    unittest.main(verbosity=2)
