# Hack VM Translator

Translates **stack-based VM bytecode** (`.vm` files) into **Hack assembly** (`.asm`).
Built for the nand2tetris architecture.

## What it supports

- All stack arithmetic commands: `add`, `sub`, `neg`, `eq`, `gt`, `lt`, `and`, `or`, `not`
- Memory access across all 8 segments: `local`, `argument`, `this`, `that`, `constant`, `static`, `temp`, `pointer`
- Program flow: `label`, `goto`, `if-goto`
- Function calls: `function`, `call`, `return`
- Translating a whole directory of `.vm` files into one `.asm` file

## How to run

**Single file:**
```bash
python src/main.py path/to/file.vm
```

**Whole directory** (combines all `.vm` files):
```bash
python src/main.py path/to/folder/
```

Output is written next to the input as `<name>.asm` or `<folder>/<folder>.asm`.

## File structure

```
src/
  main.py        — entry point, wires parser and codewriter together
  parser.py      — reads .vm file, classifies each command and its arguments
  codewriter.py  — converts each VM command into Hack assembly instructions
examples/
  SimpleAdd.vm   — basic push/add test
  StackTest.vm   — arithmetic and logic
  BasicTest.vm   — memory segments
  MatMul.vm      — matrix multiply (MAC operation)
  RowXCol.vm     — dot product subroutine
  MULT.vm        — multiplication via repeated addition
```

## Example

Input (`SimpleAdd.vm`):
```
push constant 7
push constant 8
add
```

Output (part of `SimpleAdd.asm`):
```asm
@7
D=A
@SP
A=M
M=D
@SP
M=M+1
@8
D=A
@SP
A=M
M=D
@SP
M=M+1
@SP
AM=M-1
D=M
A=A-1
M=M+D
```
