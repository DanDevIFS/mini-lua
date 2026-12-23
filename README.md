# Mini-Lua — compilador acadêmico (etapas léxica, sintática e semântica)

Projeto acadêmico de uma linguagem-fonte didática inspirada em Lua, com palavras-chave em português e blocos delimitados por `do`/`end`. O projeto contempla a gramática BNF, o analisador léxico, o parser com construção de AST e verificações semânticas básicas.

## Escopo da linguagem

- Tipos: `inteiro`, `real` e `texto`.
- Declaração tipada e atribuição de variáveis.
- Entrada e saída: `leia(identificador);` e `escreva(expressao, ...);`.
- Operadores aritméticos: `+`, `-`, `*`, `/`.
- Operadores relacionais: `>`, `<`, `>=`, `<=`, `==`, `!=`.
- Operadores lógicos: `&&`, `||`, `!`.
- Condicional: `se ... do ... senao ... end`.
- Repetições: `enquanto ... do ... end` e `para ... do ... end` numérico.
- Comentários de linha `-- ...` e de bloco `--[[ ... ]]`.

Funções definidas pelo programador, arrays, matrizes, tabelas, classes, ponteiros, alocação dinâmica manual, `break`, `repeat-until` e `para` genérico não fazem parte do escopo.

## Estrutura

```text
mini_lua_project/
├── analisador_lexico.py
├── analisador_sintatico.py
├── gramatica_mini_lua.bnf
├── README.md
├── README_PARSER.md
├── examples/
│   ├── exemplo_valido.mlua
│   ├── exemplo_invalido.mlua
│   └── exemplo_semantico_invalido.mlua
└── tests/
    ├── test_analisador_lexico.py
    └── test_analisador_sintatico.py
```

## Requisitos

- Python 3.10 ou superior.
- `pytest` para executar os testes.

Instale o pytest: 

```bash
python -m pip install pytest
```

## Executar somente a análise léxica

```bash
python analisador_lexico.py examples/exemplo_valido.mlua
```

Por padrão, o scanner grava `exemplo_valido_tokens.txt` ao lado do código-fonte. Também aceita um destino personalizado com `-o`.

## Executar parser e análise semântica

```bash
python analisador_sintatico.py examples/exemplo_valido.mlua
```

O parser chama o analisador léxico automaticamente, valida a sequência de tokens conforme a BNF e constrói uma AST. Por padrão, a árvore é salva em `examples/exemplo_valido_ast.json`. Para escolher o destino: 

```bash
python analisador_sintatico.py examples/exemplo_valido.mlua -o saida/minha_ast.json
```

O processo apresenta erros léxicos, sintáticos ou semânticos com linha e coluna. A análise sintática interrompe no primeiro erro sintático; a análise semântica reúne os erros que conseguir detectar na AST.

## O que a análise semântica verifica

- Uso de variáveis não declaradas.
- Redeclaração no mesmo bloco.
- Escopo de variáveis em blocos internos e no laço `para`.
- Compatibilidade de tipos em inicializações e atribuições.
- Operações aritméticas com operandos numéricos.
- Operadores lógicos com operandos lógicos.
- Condições de `se` e `enquanto` com resultado lógico.
- Valores inicial, limite e passo numéricos no `para`.

A conversão implícita de `inteiro` para `real` é permitida; a conversão inversa não é. A divisão produz `real`. Operadores relacionais de ordem (`<`, `>`, `<=`, `>=`) exigem números; igualdade e diferença aceitam tipos iguais ou dois tipos numéricos.

## Executar testes

Na raiz do projeto: 

```bash
python -m pytest -v
```

Os testes cobrem o lexer, o parser, a construção da AST, erros sintáticos, tabela de símbolos, escopos e compatibilidade de tipos.

