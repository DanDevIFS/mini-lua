# Parser e análise semântica — Mini-Lua

Este módulo complementa `analisador_lexico.py`. Ele recebe a lista de tokens,
valida a estrutura conforme a BNF Mini-Lua, constrói uma Árvore Sintática
Abstrata (AST) e executa verificações semânticas básicas.

## Execução

Na pasta raiz do projeto:

```bash
python analisador_sintatico.py examples/exemplo_valido.mlua
```

Por padrão, a AST é gravada em `examples/exemplo_valido_ast.json`.
Para escolher outro destino:

```bash
python analisador_sintatico.py examples/exemplo_valido.mlua -o saida/minha_ast.json
```

O comando utiliza o analisador léxico internamente. Não é necessário executar
o scanner separadamente.

## Verificações sintáticas

- Declarações tipadas (`inteiro`, `real`, `texto`) e atribuições.
- `leia(identificador);` e `escreva(expressao, ...);`.
- `se ... do ... senao ... end`.
- `enquanto ... do ... end`.
- `para identificador = inicio, limite[, passo] do ... end`.
- Precedência de `||`, `&&`, relacionais, aditivos, multiplicativos e unários.
- Ponto e vírgula obrigatório após comandos simples.
- Parênteses, vírgulas e fechamento de blocos.

Os erros sintáticos incluem linha e coluna do token inesperado. O parser
interrompe no primeiro erro sintático encontrado.

## AST

A AST utiliza nós como `Declaracao`, `Atribuicao`, `Entrada`, `Saida`,
`Condicional`, `Enquanto`, `Para`, `Binaria`, `Unaria`, `Literal` e `Variavel`.
A árvore é serializada em JSON com `no`, atributos e localização de origem.

## Verificações semânticas

- Uso de variável não declarada.
- Redeclaração no mesmo bloco.
- Escopo de blocos: blocos internos podem acessar variáveis externas; variáveis
  declaradas dentro de um bloco não escapam dele.
- Compatibilidade de tipos em inicializações e atribuições.
- Operações aritméticas com operandos numéricos.
- Operadores lógicos com operandos lógicos.
- Condições de `se` e `enquanto` com resultado lógico.
- Limites e passo numéricos no `para`.
- Variável de controle do `para` disponível somente no laço.

A conversão de `inteiro` para `real` é permitida. A conversão inversa não é
permitida implicitamente. Divisão produz tipo `real`. Comparações relacionais
`<`, `>`, `<=`, `>=` aceitam operandos numéricos; igualdade e diferença aceitam
tipos iguais ou dois tipos numéricos.

## Testes

Instale pytest (se necessário):

```bash
python -m pip install pytest
```

Execute a suíte completa:

```bash
python -m pytest -v
```

Os testes do parser e da semântica ficam em `tests/test_analisador_sintatico.py`.
Os testes léxicos anteriores permanecem em `tests/test_analisador_lexico.py`.

## Limites desta implementação

- Não implementa funções definidas pelo programador, arrays, matrizes, tabelas,
  classes, ponteiros, `break`, `repeat-until` ou `for` genérico.
- Não há coerção implícita de `real` para `inteiro`.
- A análise semântica verifica declaração e tipos, mas não faz análise de
  inicialização em todos os caminhos de controle (definite assignment).
- Os erros sintáticos são reportados um por vez; a recuperação após erro ainda
  não está implementada.
- Não há geração de código ou execução do programa nesta etapa.

## Interface de integração

```python
from analisador_lexico import AnalisadorLexico
from analisador_sintatico import Parser, AnalisadorSemantico

tokens = AnalisadorLexico(codigo_fonte).analisar()
 ast = Parser(tokens).parse()
 erros_semanticos = AnalisadorSemantico().analisar(ast)
```
