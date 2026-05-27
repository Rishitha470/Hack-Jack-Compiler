# Hack VM Translator & Jack Compiler

This repository contains two projects I built as part of DA2304 (Introduction to Computer Systems) at IIT Madras. Together they form a complete compilation pipeline that takes high-level Jack source code and translates it all the way down to binary that runs on the Hack CPU.

```
Jack source code  (.jack)
        |
        |   Jack Compiler  [Project 2 — this repo]
        v
   VM bytecode     (.vm)
        |
        |   VM Translator  [Project 1 — this repo]
        v
  Hack assembly   (.asm)
        |
        |   nand2tetris Assembler
        v
   Hack binary    (.hack)
        |
        |   Hack CPU Emulator
        v
  Output on screen
```

---

## Project 1 — Hack VM Translator

### What it is

The Hack architecture uses a two-level compilation model. Programs are first compiled to a stack-based **Virtual Machine (VM)** language (similar to Java bytecode), and then a VM Translator converts that to native Hack assembly. I built the VM Translator in Python.

### What it does

The translator reads `.vm` files and converts every command into the corresponding Hack assembly instructions. It handles:

- **Stack arithmetic** — `add`, `sub`, `neg`, `eq`, `gt`, `lt`, `and`, `or`, `not`. Each of these pops operands off the stack, does the operation, and pushes the result back. For comparisons like `eq`, it generates a conditional jump to produce either -1 (true) or 0 (false).

- **Memory access** — `push` and `pop` across all 8 memory segments: `local`, `argument`, `this`, `that`, `constant`, `static`, `temp`, `pointer`. Each segment maps differently to RAM. For example, `push local 2` reads from `RAM[LCL + 2]`, while `push static 0` reads from a label like `Filename.0`.

- **Program flow** — `label`, `goto`, `if-goto`. Labels are scoped to the current function using the format `FunctionName$label` so labels in different functions don't clash.

- **Function calls** — `function`, `call`, `return`. This is the most complex part. A `call` instruction saves the return address and all segment pointers (LCL, ARG, THIS, THAT) onto the stack, sets up the new frame, and jumps to the function. A `return` instruction reverses this: it restores the caller's frame and jumps back to the saved return address.

### How I built it

I split the translator into three files:

**`parser.py`** reads a `.vm` file line by line, strips comments, and classifies each command. It identifies the command type (`c_push`, `c_pop`, `c_arithmetic`, `c_function`, `c_call`, `c_return`, etc.) and extracts the arguments.

**`codewriter.py`** takes a parsed command and writes the corresponding Hack assembly to the output file. Each method handles one command type. The trickiest ones are `write_call` (which has to push 5 items onto the stack and reposition ARG and LCL) and `write_return` (which has to restore 4 segment registers from the saved frame before jumping back).

**`main.py`** wires them together. It accepts either a single `.vm` file or a directory. If given a directory, it translates all `.vm` files in that directory and combines them into one `.asm` file — this is necessary for programs that use multiple classes.

### How to run

```bash
# single file
python vm-translator/src/main.py path/to/file.vm

# whole directory (combines all .vm files into one .asm)
python vm-translator/src/main.py path/to/folder/
```

Output is written as `file.asm` or `folder/folder.asm`.

### Example programs I tested

**`SimpleAdd.vm`** — pushes two constants and adds them. Tests the most basic push/add flow.

**`StackTest.vm`** — tests all arithmetic and logical operations (`add`, `sub`, `neg`, `eq`, `gt`, `lt`, `and`, `or`, `not`) with known inputs and checks the results against expected values.

**`BasicTest.vm`** — tests all the memory segment push/pop operations. Pushes values to `local`, `argument`, `this`, `that`, `temp`, and `static` segments and pops them back, verifying the address calculations are correct.

**`MULT.vm`** — implements integer multiplication using repeated addition. Since the Hack CPU has no multiply instruction, `a * b` is computed by adding `a` to itself `b` times in a loop.

```
function MULT 0
  push constant 0
  pop local 0        // result = 0

  push argument 1
  pop local 1        // counter = b

label LOOP
  push local 1
  push constant 0
  eq
  if-goto END        // if counter == 0, done

  push local 0
  push argument 0
  add
  pop local 0        // result = result + a

  push local 1
  push constant 1
  sub
  pop local 1        // counter = counter - 1

  goto LOOP

label END
  push local 0
  return
```

**`MatMul.vm`** and **`RowXCol.vm`** — two approaches to matrix multiply. `MatMul` handles the entire matrix multiplication in one function call (Approach A). `RowXCol` breaks it into a dot-product subroutine that is called once per output cell (Approach B). I compared the two approaches in my analysis:

- Approach A (MATMUL) has lower function-call overhead since it only calls MULT internally. But it uses more local variables and the stack stays deep for the duration of the outer loops.
- Approach B (ROWXCOL) calls a subroutine for every single output cell, so for a 3x3 matrix that's 9 function calls. Each call saves and restores 5 registers on the stack (return address + LCL, ARG, THIS, THAT), which adds up. But the subroutine is small and reusable.

Both approaches compute `Y = W·X + B` where W and X are matrices and B is a bias. My test used 2x4 + 3x5 + 1 bias = 20 as one example MAC value.

---

## Project 2 — Jack Compiler

### What it is

Jack is a simple object-oriented language (similar to Java but much simpler). I built a compiler frontend in Python that translates Jack source code into VM bytecode. This compiler is then used together with the VM Translator above to run Jack programs on the Hack CPU.

### What it does

The compiler has four stages:

#### Stage 1 — Tokenizer (`JackTokenizer.py`)

The tokenizer reads a `.jack` file character by character and breaks it into a stream of tokens. Each token is classified as one of:

- `keyword` — reserved words like `class`, `method`, `let`, `while`, `return`, etc.
- `symbol` — single characters like `{`, `}`, `(`, `)`, `[`, `]`, `.`, `;`, `+`, `-`, etc.
- `integerConstant` — a number in the range 0–32767
- `stringConstant` — text between double quotes
- `identifier` — variable names, class names, method names

Before tokenising, it strips all comments. I used a **state machine** (not a regex) for this. The reason is that block comments `/* ... */` can span multiple lines. A line-by-line regex would not know it is still inside a comment when it moves to the next line. The state machine uses three flags (`in_block`, `in_line`, `in_str`) that persist across characters and correctly handles all cases including `/*` inside a string literal.

The tokenizer writes a `<ClassName>T.xml` file showing every token and its type. For example:

```xml
<tokens>
  <keyword> class </keyword>
  <identifier> Conv </identifier>
  <symbol> { </symbol>
  <keyword> static </keyword>
  ...
</tokens>
```

#### Stage 2 — Parser and VM Code Generator (`CompilationEngine.py`)

The parser implements the full Jack grammar using **recursive descent**. Every grammar rule has its own method. For example `_compile_class()` calls `_compile_class_var_dec()` and `_compile_subroutine_dec()`, which call `_compile_statements()`, which calls `_compile_let()` or `_compile_while()` etc.

The parser does two things simultaneously in one pass:

1. **Writes an XML parse tree** (`<ClassName>.xml`) — this shows the grammatical structure of the program, for example wrapping a while statement's body in `<whileStatement>` tags.

2. **Emits VM bytecode** (`<ClassName>.vm`) — for each statement, expression, or subroutine call it encounters, it writes the corresponding VM instructions.

The trickiest part was array writes (`let A[i] = expr`). The problem is that computing the target address (`base + i`) puts a value on the stack, but evaluating the right-hand side expression might also use the THAT register internally (if the RHS contains an array read). The solution is: evaluate the RHS first, save it to `temp 0`, then set `pointer 1` (the THAT register) to the target address, then push `temp 0` back and do `pop that 0`. This is called the pointer 1 / that 0 idiom.

#### Stage 3 — Symbol Table (`SymbolTable.py`)

The symbol table tracks every variable declaration. It has two scopes:

- **Class scope** — `static` and `field` variables. These persist for the life of the object.
- **Subroutine scope** — `argument` and `local` variables. These are reset at the start of each function/method.

When the compiler sees a variable name in an expression, it looks it up in the subroutine scope first. If not found, it checks the class scope. The scope tells it which VM memory segment and index to use. For example a `field` variable maps to the `this` segment, a `local` variable maps to `local`, etc.

#### Stage 4 — VM Writer (`VMWriter.py`)

A simple wrapper around the output file. One method per VM command (`write_push`, `write_pop`, `write_arithmetic`, `write_call`, `write_function`, `write_return`, etc.). The compilation engine calls these methods instead of writing raw strings, which keeps the code cleaner.

### How to run

```bash
cd jack-compiler/src
python JackCompiler.py "../jack"
```

This compiles every `.jack` file in the `jack/` folder and writes the output (XML files and `.vm` files) into the same folder. You will see:

```
Compiling: ../jack/Conv.jack
  Tokens : 624  ->  ConvT.xml
  Parse  : ../jack/Conv.xml
  VM     : ../jack/Conv.vm

Compiling: ../jack/Main.jack
  Tokens : 484  ->  MainT.xml
  Parse  : ../jack/Main.xml
  VM     : ../jack/Main.vm
```

---

## The Jack Program — 2D Convolution

### What it does

I wrote a 2D convolution program in Jack to test the compiler. 2D convolution is the core operation in image processing and deep learning — it slides a small filter over a larger input image and at each position computes a dot product between the filter and the overlapping patch of the image.

The output size is: `O = floor((N - 3) / S) + 1` where N is the input size, 3 is the filter size, and S is the stride.

### The filter I used

I used the **Laplacian edge-detection kernel**:

```
 0  -1   0
-1   4  -1
 0  -1   0
```

This kernel detects edges by computing the second derivative of the image. On a flat uniform region it gives zero. On a sharp intensity change it gives a large positive or negative value. I chose this because it produces a clear, easy-to-verify output.

### Test case 1 — 5×5 input, stride 1

Input: all 1s except the centre cell (row 2, col 2) which is 9.

```
1  1  1  1  1
1  1  1  1  1
1  1  9  1  1
1  1  1  1  1
1  1  1  1  1
```

Expected output (3×3):
- Centre (1,1): the window is centred on the 9. `4×9 + (-1)×1×4 = 36 - 4 = 32`
- Edge positions like (0,1): the 9 falls at filter position (2,1) which has weight -1. `4×1 + (-1)×1 + (-1)×1 + (-1)×1 + (-1)×9 = -8`
- Corner positions: the 9 is outside the window, all inputs are 1. `4×1 - 4×1 = 0`

```
 0  -8   0
-8  32  -8
 0  -8   0
```

### Test case 2 — 9×9 input, stride 2 (extra credit)

Input: checkerboard — even-index cells = 0, odd-index cells = 8.

Output size: `floor((9-3)/2) + 1 = 4`, so 4×4 output.

With stride 2, every window is centred on an even-index cell (value 0). Its four direct neighbours have value 8. Applying the kernel: `4×0 + (-1)×8×4 = -32`. Every output cell is -32.

```
-32  -32  -32  -32
-32  -32  -32  -32
-32  -32  -32  -32
-32  -32  -32  -32
```

### Actual output on the emulator

I ran `Conv.vm` and `Main.vm` on the nand2tetris online VM Emulator. Both outputs matched the expected values exactly:

![Emulator output](jack-compiler/demo/emulator_output.png)

---

## Full End-to-End Pipeline

To verify everything works together, I also ran the Jack-compiled VM files through my Assignment 2 VM Translator:

1. Put `Conv.vm` and `Main.vm` into a folder alongside the 8 Jack OS `.vm` files (Array, Math, Memory, Output, Screen, Keyboard, String, Sys)
2. Ran the VM Translator on the whole folder:
   ```bash
   python vm-translator/src/main.py ConvRun/
   ```
3. This produced `ConvRun.asm` (310 KB) — a single Hack assembly file containing the translated code for all 10 VM files combined
4. Loaded the `.asm` into the nand2tetris CPU Emulator and verified the same correct output appeared on screen

---

## Repository Structure

```
.
├── vm-translator/
│   ├── src/
│   │   ├── main.py          entry point — handles file or directory input
│   │   ├── parser.py        reads .vm file, classifies commands
│   │   └── codewriter.py    converts each command to Hack assembly
│   ├── examples/
│   │   ├── SimpleAdd.vm     basic push + add
│   │   ├── StackTest.vm     all arithmetic/logic operations
│   │   ├── BasicTest.vm     all memory segment push/pop
│   │   ├── MULT.vm          multiplication via repeated addition
│   │   ├── MatMul.vm        matrix multiply — single function call approach
│   │   └── RowXCol.vm       matrix multiply — dot product subroutine approach
│   └── README.md
│
├── jack-compiler/
│   ├── src/
│   │   ├── JackCompiler.py       entry point
│   │   ├── JackTokenizer.py      lexical analyser — character-by-character, state machine
│   │   ├── CompilationEngine.py  recursive-descent parser + VM code generator
│   │   ├── SymbolTable.py        two-scope symbol table
│   │   └── VMWriter.py           writes VM instructions to output file
│   ├── jack/
│   │   ├── Conv.jack             2D convolution class (7 methods)
│   │   └── Main.jack             driver — runs 5x5 and 9x9 test cases
│   ├── out/
│   │   ├── ConvT.xml             tokenizer output for Conv.jack (624 tokens)
│   │   ├── MainT.xml             tokenizer output for Main.jack (484 tokens)
│   │   ├── Conv.xml              parse tree for Conv.jack
│   │   ├── Main.xml              parse tree for Main.jack
│   │   ├── Conv.vm               compiled VM code for Conv.jack
│   │   └── Main.vm               compiled VM code for Main.jack
│   ├── demo/
│   │   └── emulator_output.png   screenshot of output on nand2tetris VM Emulator
│   └── README.md
│
└── README.md
```

---

## Tech

- Python 3 (no external libraries, standard library only)
- nand2tetris Hack architecture
- Jack programming language
- Hack assembly language
