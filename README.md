# Mini-Lua — BNF e analisador léxico

Projeto acadêmico de uma linguagem-fonte didática inspirada em Lua, com palavras-chave em português e blocos `do`/`end`.

## Escopo

- Declaração tipada: `inteiro`, `real`, `texto`.
- Atribuição de variáveis.
- Entrada e saída: `leia(...)` e `escreva(...)`.
- Operadores aritméticos: `+`, `-`, `*`, `/`.
- Operadores relacionais: `>`, `<`, `>=`, `<=`, `==`, `!=`.
- Operadores lógicos: `&&`, `||`, `!`.
- Condicional: `se ... do ... senao ... end`.
- Repetições: `enquanto ... do ... end` e `para ... do ... end` numérico.
- Comentários `-- linha` e `--[[ bloco ]]`.

Funções definidas pelo programador, arrays, matrizes, tabelas, classes, ponteiros e alocação dinâmica manual não fazem parte do escopo obrigatório. A concatenação de strings e outras extensões também foram deixadas de fora desta primeira versão.

## Arquivos

```text
mini_lua_project/
├── analisador_lexico.py
├── gramatica_mini_lua.bnf
├── README.md
├── examples/
│   ├── exemplo_valido.mlua
│   └── exemplo_invalido.mlua
└── tests/
    └── test_analisador_lexico.py
```

## Requisitos

- Python 3.10 ou superior.
- `pytest` para executar os testes.

Instale o pytest, se necessário:

```bash
python -m pip install pytest
```

## Executar o analisador

Na pasta do projeto:

```bash
python analisador_lexico.py examples/exemplo_valido.mlua
```

O analisador grava `exemplo_valido_tokens.txt` ao lado do arquivo-fonte.

Para escolher outro destino:

```bash
python analisador_lexico.py examples/exemplo_valido.mlua -o saida/tokens.txt
```

O arquivo de saída contém um token por linha, com tipo, lexema, linha e coluna. O token `EOF` marca o fim do arquivo.

## Executar os testes unitários

Na raiz do projeto:

```bash
python -m pytest -v
```

Os testes verificam palavras-chave, identificadores, números, strings, operadores, comentários, localização dos tokens, erros léxicos e criação do arquivo de saída.

## Limites desta entrega

Este pacote implementa a especificação BNF e o **analisador léxico**. Ele ainda não implementa analisador sintático, verificação semântica, tabela de símbolos nem geração de código. Portanto, o scanner identifica tokens, mas não garante que uma sequência completa de tokens obedeça à BNF. Essa validação será responsabilidade do parser.

A compatibilidade de tipos, variáveis declaradas, divisão por zero e a validade numérica dos limites/passos de `para` também pertencem a uma etapa semântica futura.
