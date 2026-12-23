import pytest

from analisador_lexico import AnalisadorLexico
from analisador_sintatico import (
    Atribuicao,
    AnalisadorSemantico,
    Binaria,
    Condicional,
    Declaracao,
    ErroSintatico,
    Entrada,
    Enquanto,
    Literal,
    Parser,
    Para,
    Programa,
    Saida,
    Unaria,
    Variavel,
    main,
)


def analisar_sintaxe(fonte):
    tokens = AnalisadorLexico(fonte).analisar()
    return Parser(tokens).parse()


def analisar_semantica(fonte):
    arvore = analisar_sintaxe(fonte)
    return AnalisadorSemantico().analisar(arvore)


def test_programa_vazio_e_aceito():
    arvore = analisar_sintaxe("")
    assert isinstance(arvore, Programa)
    assert arvore.comandos == []


def test_declara_variaveis_dos_tres_tipos():
    arvore = analisar_sintaxe('inteiro idade = 20; real altura = 1.7; texto nome = "Ana";')
    assert [type(no) for no in arvore.comandos] == [Declaracao, Declaracao, Declaracao]
    assert [no.tipo for no in arvore.comandos] == ["inteiro", "real", "texto"]


def test_declaracao_sem_inicializador_e_aceita():
    arvore = analisar_sintaxe("inteiro quantidade;")
    assert arvore.comandos[0].inicializador is None


def test_analisa_atribuicao_entrada_e_saida():
    arvore = analisar_sintaxe('inteiro x = 1; x = 2; leia(x); escreva("x", x);')
    assert isinstance(arvore.comandos[1], Atribuicao)
    assert isinstance(arvore.comandos[2], Entrada)
    assert isinstance(arvore.comandos[3], Saida)
    assert len(arvore.comandos[3].argumentos) == 2


def test_condicional_com_senao():
    arvore = analisar_sintaxe('inteiro x = 1; se x > 0 do escreva(x); senao escreva(0); end')
    no = arvore.comandos[1]
    assert isinstance(no, Condicional)
    assert no.bloco_senao is not None


def test_condicional_sem_senao():
    arvore = analisar_sintaxe('inteiro x = 1; se x > 0 do escreva(x); end')
    assert arvore.comandos[1].bloco_senao is None


def test_enquanto():
    arvore = analisar_sintaxe('inteiro x = 0; enquanto x < 3 do x = x + 1; end')
    assert isinstance(arvore.comandos[1], Enquanto)


def test_para_com_e_sem_passo():
    arvore = analisar_sintaxe('para i = 1, 5 do escreva(i); end para j = 5, 1, -1 do escreva(j); end')
    assert isinstance(arvore.comandos[0], Para)
    assert arvore.comandos[0].passo is None
    assert arvore.comandos[1].passo is not None


def test_precedencia_multiplicacao_antes_de_adicao():
    arvore = analisar_sintaxe("inteiro x = 2 + 3 * 4;")
    expressao = arvore.comandos[0].inicializador
    assert isinstance(expressao, Binaria) and expressao.operador == "+"
    assert isinstance(expressao.direita, Binaria)
    assert expressao.direita.operador == "*"


def test_operadores_binarios_associam_a_esquerda():
    arvore = analisar_sintaxe("inteiro x = 10 - 4 - 2;")
    expressao = arvore.comandos[0].inicializador
    assert expressao.operador == "-"
    assert isinstance(expressao.esquerda, Binaria)
    assert expressao.esquerda.operador == "-"


def test_operadores_unarios():
    arvore = analisar_sintaxe("inteiro x = -2; inteiro y = ! (x == 2);")
    assert isinstance(arvore.comandos[0].inicializador, Unaria)
    assert isinstance(arvore.comandos[1].inicializador, Unaria)


@pytest.mark.parametrize(
    "fonte, trecho_erro",
    [
        ("inteiro x = 1", "';' apos a declaracao"),
        ("escreva(1;", "apos os argumentos de escreva"),
        ("se 1 > 0 escreva(1); end", "apos a condicao de se"),
        ("enquanto 1 < 2 do escreva(1);", "para fechar enquanto"),
        ("para i = 1 do escreva(i); end", "entre inicio e limite"),
        ("inteiro x = ;", "Esperado numero"),
        ("se 1 < 2 < 3 do end", "Comparacoes encadeadas"),
    ],
)
def test_erros_sintaticos_com_localizacao(fonte, trecho_erro):
    with pytest.raises(ErroSintatico) as erro:
        analisar_sintaxe(fonte)
    assert trecho_erro in str(erro.value)
    assert "linha" in str(erro.value)
    assert "coluna" in str(erro.value)


def test_ast_tem_linha_e_coluna():
    arvore = analisar_sintaxe("\ninteiro idade = 20;")
    declaracao = arvore.comandos[0]
    assert (declaracao.linha, declaracao.coluna) == (2, 1)
    assert (declaracao.inicializador.linha, declaracao.inicializador.coluna) == (2, 17)


def test_programa_completo_do_exemplo_do_projeto():
    fonte = '''
    inteiro idade = 20;
    real altura = 1.75;
    texto nome = "Maria";
    escreva("Digite sua idade:");
    leia(idade);
    se idade >= 18 && idade < 65 do
        escreva("Adulto: ", nome);
    senao
        escreva("Fora da faixa adulta");
    end
    enquanto idade < 21 do
        idade = idade + 1;
    end
    para contador = 1, 3, 1 do
        escreva("Contagem: ", contador);
    end
    '''
    arvore = analisar_sintaxe(fonte)
    assert len(arvore.comandos) == 8
    assert analisar_semantica(fonte) == []


# Testes semanticos ---------------------------------------------------------

def test_semantica_aceita_atribuicao_inteiro_e_promocao_para_real():
    fonte = "inteiro a = 2; real b = a; b = 3;"
    assert analisar_semantica(fonte) == []


def test_semantica_rejeita_variavel_nao_declarada():
    erros = analisar_semantica("escreva(x);")
    assert any("x" in erro.mensagem and "antes de ser declarada" in erro.mensagem for erro in erros)


def test_semantica_rejeita_atribuicao_a_variavel_nao_declarada():
    erros = analisar_semantica("x = 10;")
    assert any("Variavel 'x'" in erro.mensagem for erro in erros)


def test_semantica_rejeita_tipo_incompativel_na_inicializacao():
    erros = analisar_semantica('inteiro idade = "vinte";')
    assert any("Tipos incompativeis" in erro.mensagem for erro in erros)


def test_semantica_rejeita_tipo_incompativel_na_atribuicao():
    erros = analisar_semantica('texto nome = "Ana"; nome = 10;')
    assert any("Tipos incompativeis na atribuicao" in erro.mensagem for erro in erros)


def test_semantica_rejeita_soma_de_numero_com_texto():
    erros = analisar_semantica('texto nome = "Ana"; inteiro x = nome + 1;')
    assert any("exige operandos numericos" in erro.mensagem for erro in erros)


def test_semantica_rejeita_operador_logico_com_inteiros():
    erros = analisar_semantica("inteiro a = 1; se a && a do end")
    assert any("exige operandos logicos" in erro.mensagem for erro in erros)


def test_semantica_rejeita_condicao_nao_logica():
    erros = analisar_semantica("inteiro a = 1; se a do end")
    assert any("condicao de 'se' deve ser logica" in erro.mensagem for erro in erros)


def test_semantica_rejeita_leitura_de_variavel_nao_declarada():
    erros = analisar_semantica("leia(idade);")
    assert any("idade" in erro.mensagem for erro in erros)


def test_semantica_rejeita_redeclaracao_no_mesmo_bloco():
    erros = analisar_semantica("inteiro x = 1; real x = 2.0;")
    assert any("ja foi declarada neste bloco" in erro.mensagem for erro in erros)


def test_semantica_aceita_sombreamento_em_bloco_interno():
    fonte = "inteiro x = 1; se x > 0 do real x = 2.0; escreva(x); end escreva(x);"
    assert analisar_semantica(fonte) == []


def test_semantica_variavel_de_bloco_interno_nao_escapa():
    fonte = "se 1 > 0 do inteiro local_x = 1; end escreva(local_x);"
    erros = analisar_semantica(fonte)
    assert any("local_x" in erro.mensagem for erro in erros)


def test_semantica_rejeita_limite_textual_no_para():
    erros = analisar_semantica('para i = 1, "dez" do escreva(i); end')
    assert any("devem ser numericos" in erro.mensagem for erro in erros)


def test_variavel_de_controle_do_para_tem_escopo_do_laco():
    fonte = "para i = 1, 3 do escreva(i); end escreva(i);"
    erros = analisar_semantica(fonte)
    assert any("Variavel 'i'" in erro.mensagem for erro in erros)


def test_main_gera_ast_json_para_programa_valido(tmp_path, capsys):
    origem = tmp_path / "valido.mlua"
    ast_saida = tmp_path / "valido_ast.json"
    origem.write_text("inteiro x = 2; escreva(x);", encoding="utf-8")

    assert main([str(origem)]) == 0
    assert ast_saida.exists()
    conteudo = ast_saida.read_text(encoding="utf-8")
    assert '"no": "Programa"' in conteudo
    assert "Analise semantica concluida sem erros" in capsys.readouterr().out


def test_main_retorna_erro_semantico_mas_preserva_ast(tmp_path, capsys):
    origem = tmp_path / "semantico.mlua"
    ast_saida = tmp_path / "semantico_ast.json"
    origem.write_text('inteiro x = "texto";', encoding="utf-8")

    assert main([str(origem)]) == 1
    assert ast_saida.exists()
    assert "Tipos incompativeis" in capsys.readouterr().err


def test_main_nao_gera_ast_quando_existe_erro_sintatico(tmp_path, capsys):
    origem = tmp_path / "sintatico.mlua"
    ast_saida = tmp_path / "sintatico_ast.json"
    origem.write_text("inteiro x = 2", encoding="utf-8")

    assert main([str(origem)]) == 1
    assert not ast_saida.exists()
    assert "ERRO SINTATICO" in capsys.readouterr().err
