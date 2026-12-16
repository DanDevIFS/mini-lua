import pytest

from analisador_lexico import AnalisadorLexico, ErroLexico, main


def tokens(codigo):
    return AnalisadorLexico(codigo).analisar()


def tokens_sem_eof(codigo):
    return tokens(codigo)[:-1]


def pares(codigo):
    return [(token.tipo, token.lexema) for token in tokens_sem_eof(codigo)]


def test_codigo_vazio_retorna_so_eof():
    resultado = tokens("")
    assert [(t.tipo, t.lexema, t.linha, t.coluna) for t in resultado] == [
        ("EOF", "", 1, 1)
    ]


def test_reconhece_tipos_da_mini_lua():
    assert pares("inteiro real texto") == [
        ("KW_INTEIRO", "inteiro"),
        ("KW_REAL", "real"),
        ("KW_TEXTO", "texto"),
    ]


def test_reconhece_palavras_reservadas_de_controle():
    assert [t.tipo for t in tokens_sem_eof("se senao enquanto para do end")] == [
        "KW_SE", "KW_SENAO", "KW_ENQUANTO", "KW_PARA", "KW_DO", "KW_END"
    ]


def test_reconhece_comandos_de_entrada_e_saida():
    assert pares("leia escreva") == [
        ("KW_LEIA", "leia"),
        ("KW_ESCREVA", "escreva"),
    ]


def test_identificadores_nao_sao_confundidos_com_palavras_reservadas():
    assert pares("inteiro inteiro1 meu_texto textoValor") == [
        ("KW_INTEIRO", "inteiro"),
        ("IDENTIFICADOR", "inteiro1"),
        ("IDENTIFICADOR", "meu_texto"),
        ("IDENTIFICADOR", "textoValor"),
    ]


def test_reconhece_identificador_com_underscore_inicial():
    assert pares("_privado variavel_2") == [
        ("IDENTIFICADOR", "_privado"),
        ("IDENTIFICADOR", "variavel_2"),
    ]


def test_numero_seguido_de_letras_sao_tokens_separados():
    # O lexer classifica os caracteres; cabe ao parser rejeitar sequencias
    # que nao formem uma expressao ou comando valido na BNF.
    assert pares("2variavel") == [
        ("NUMERO_INTEIRO", "2"),
        ("IDENTIFICADOR", "variavel"),
    ]


def test_reconhece_inteiros_e_reais():
    assert pares("0 42 3.14 .75") == [
        ("NUMERO_INTEIRO", "0"),
        ("NUMERO_INTEIRO", "42"),
        ("NUMERO_REAL", "3.14"),
        ("NUMERO_REAL", ".75"),
    ]


@pytest.mark.parametrize("fonte, esperado", [
    ('"texto"', '"texto"'),
    ("'texto'", "'texto'"),
    (r'"linha\n2"', r'"linha\n2"'),
    ('"Olá, mundo!"', '"Olá, mundo!"'),
])
def test_reconhece_strings(fonte, esperado):
    assert pares(fonte) == [("STRING", esperado)]


def test_reconhece_operadores_de_dois_caracteres():
    assert pares(">= <= == != && ||") == [
        ("OP_MAIOR_IGUAL", ">="),
        ("OP_MENOR_IGUAL", "<="),
        ("OP_IGUAL", "=="),
        ("OP_DIFERENTE", "!="),
        ("OP_E", "&&"),
        ("OP_OU", "||"),
    ]


def test_reconhece_operadores_e_pontuacao_simples():
    assert [t.tipo for t in tokens_sem_eof("= + - * / > < ! ( ) , ;")] == [
        "OP_ATRIBUICAO", "OP_SOMA", "OP_SUBTRACAO", "OP_MULTIPLICACAO",
        "OP_DIVISAO", "OP_MAIOR", "OP_MENOR", "OP_NAO",
        "PARENTESE_ESQUERDO", "PARENTESE_DIREITO", "VIRGULA",
        "PONTO_E_VIRGULA",
    ]


def test_prioriza_operador_composto_sobre_operador_simples():
    assert pares("a>=b a!=b a&&b") == [
        ("IDENTIFICADOR", "a"), ("OP_MAIOR_IGUAL", ">="), ("IDENTIFICADOR", "b"),
        ("IDENTIFICADOR", "a"), ("OP_DIFERENTE", "!="), ("IDENTIFICADOR", "b"),
        ("IDENTIFICADOR", "a"), ("OP_E", "&&"), ("IDENTIFICADOR", "b"),
    ]


def test_ignora_espacos_e_comentarios_de_linha_e_bloco():
    fonte = (
        "inteiro x = 1; -- comentario de linha\n"
        "--[[ comentario de bloco\nsegunda linha ]]\n"
        "escreva(x);"
    )
    assert [t.tipo for t in tokens(fonte)] == [
        "KW_INTEIRO", "IDENTIFICADOR", "OP_ATRIBUICAO", "NUMERO_INTEIRO",
        "PONTO_E_VIRGULA", "KW_ESCREVA", "PARENTESE_ESQUERDO",
        "IDENTIFICADOR", "PARENTESE_DIREITO", "PONTO_E_VIRGULA", "EOF",
    ]


def test_registra_linha_e_coluna():
    resultado = tokens("inteiro x = 10;\nescreva(x);")
    assert [(t.lexema, t.linha, t.coluna) for t in resultado[:5]] == [
        ("inteiro", 1, 1), ("x", 1, 9), ("=", 1, 11),
        ("10", 1, 13), (";", 1, 15),
    ]
    assert (resultado[5].lexema, resultado[5].linha, resultado[5].coluna) == (
        "escreva", 2, 1
    )


def test_adiciona_eof_no_fim():
    resultado = tokens("escreva(1);")
    assert resultado[-1].tipo == "EOF"
    assert resultado[-1].lexema == ""


@pytest.mark.parametrize("fonte", ["@", "#", "%", "&", "|"])
def test_caractere_nao_reconhecido_gera_erro(fonte):
    with pytest.raises(ErroLexico, match="Caractere inesperado"):
        tokens(fonte)


def test_string_nao_terminada_gera_erro():
    with pytest.raises(ErroLexico, match="String nao terminada"):
        tokens('texto nome = "Maria')


def test_quebra_de_linha_dentro_de_string_gera_erro():
    with pytest.raises(ErroLexico, match="Quebra de linha dentro de string"):
        tokens('"primeira linha\nsegunda linha"')


def test_escape_invalido_gera_erro():
    with pytest.raises(ErroLexico, match="Sequencia de escape invalida"):
        tokens(r'"texto\q"')


def test_comentario_de_bloco_nao_terminado_gera_erro():
    with pytest.raises(ErroLexico, match="Comentario de bloco nao terminado"):
        tokens("--[[ comentario sem fechamento")


def test_lexa_programa_completo_valido():
    fonte = '''
    -- Programa de exemplo Mini-Lua
    inteiro idade = 20;
    real altura = 1.75;
    texto nome = "Maria";
    escreva("Digite a idade:");
    leia(idade);
    se idade >= 18 && idade < 65 do
        escreva("Adulto: ", nome);
    senao
        escreva("Fora da faixa");
    end
    enquanto idade < 21 do
        idade = idade + 1;
    end
    para contador = 1, 3, 1 do
        escreva(contador);
    end
    '''
    resultado = tokens(fonte)
    assert resultado[-1].tipo == "EOF"
    assert any(t.tipo == "KW_PARA" for t in resultado)
    assert any(t.tipo == "KW_ENQUANTO" for t in resultado)
    assert any(t.tipo == "OP_E" for t in resultado)


def test_main_cria_arquivo_de_tokens(tmp_path, capsys):
    origem = tmp_path / "programa.mlua"
    saida = tmp_path / "programa_tokens.txt"
    origem.write_text("inteiro x = 5; escreva(x);", encoding="utf-8")

    codigo_saida = main([str(origem)])

    assert codigo_saida == 0
    assert saida.exists()
    conteudo = saida.read_text(encoding="utf-8")
    assert "KW_INTEIRO" in conteudo
    assert "NUMERO_INTEIRO" in conteudo
    assert "Token(tipo=EOF" in conteudo
    assert "Arquivo de tokens" in capsys.readouterr().out


def test_main_aceita_caminho_de_saida_personalizado(tmp_path):
    origem = tmp_path / "programa.mlua"
    saida = tmp_path / "meus_tokens.txt"
    origem.write_text("escreva(1);", encoding="utf-8")

    assert main([str(origem), "-o", str(saida)]) == 0
    assert saida.exists()


def test_main_nao_gera_saida_quando_encontra_erro_lexico(tmp_path):
    origem = tmp_path / "programa.mlua"
    saida = tmp_path / "programa_tokens.txt"
    origem.write_text("inteiro x = @;", encoding="utf-8")

    assert main([str(origem)]) == 1
    assert not saida.exists()


def test_main_impede_sobrescrever_o_fonte(tmp_path, capsys):
    origem = tmp_path / "programa.mlua"
    origem.write_text("escreva(1);", encoding="utf-8")

    assert main([str(origem), "-o", str(origem)]) == 1
    assert "nao pode sobrescrever" in capsys.readouterr().err
