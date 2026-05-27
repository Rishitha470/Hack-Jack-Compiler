# Jack Compiler

A compiler frontend for the **Jack programming language** that produces
Hack VM bytecode. Built for the nand2tetris architecture.

## Pipeline

```
Conv.jack  ──►  JackTokenizer  ──►  ConvT.xml  (token stream)
                     │
                     ▼
           CompilationEngine  ──►  Conv.xml   (parse tree)
                     │
                     ▼
                 Conv.vm              (VM bytecode)
```

## How to run

Go into the `src/` folder and run:

```bash
python JackCompiler.py "<path to folder containing .jack files>"
```

For example:
```bash
cd src
python JackCompiler.py "../jack"
```

Output files are written into the same folder as the `.jack` files:
- `ConvT.xml` — tokenizer output (one token per line)
- `Conv.xml`  — parse tree (XML)
- `Conv.vm`   — VM bytecode

## File structure

```
src/
  JackCompiler.py       — entry point, accepts a .jack file or directory
  JackTokenizer.py      — lexical analyser, strips comments, classifies tokens
  CompilationEngine.py  — recursive-descent parser + VM code generator
  SymbolTable.py        — two-scope symbol table (class + subroutine)
  VMWriter.py           — writes VM commands to output file

jack/
  Conv.jack             — 2D convolution class
  Main.jack             — driver: runs 5x5 and 9x9 test cases

out/
  ConvT.xml, MainT.xml  — tokenizer output
  Conv.xml,  Main.xml   — parse trees
  Conv.vm,   Main.vm    — VM bytecode (ready for VM Translator)

demo/
  emulator_output.png   — screenshot of output on nand2tetris VM Emulator
```

## The Conv class

`Conv.jack` implements a 2D convolution with:
- Configurable stride (1 or 2)
- Any NxN input size
- Fixed 3x3 Laplacian edge-detection kernel:
  ```
   0  -1   0
  -1   4  -1
   0  -1   0
  ```
- Output dimension: `O = floor((N - 3) / S) + 1`

## Test cases

**5×5 input** (all 1s except centre = 9), stride = 1 → 3×3 output:
```
0  -8   0
-8  32  -8
0  -8   0
```

**9×9 checkerboard** (0s and 8s alternating), stride = 2 → 4×4 output:
```
-32  -32  -32  -32
-32  -32  -32  -32
-32  -32  -32  -32
-32  -32  -32  -32
```

## Running on the emulator

1. Go to https://nand2tetris.github.io/web-ide/vm
2. Upload `out/Conv.vm` and `out/Main.vm`
3. Set speed to Fast and click Run
4. The output appears in the Screen panel
