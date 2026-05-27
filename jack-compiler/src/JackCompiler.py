"""
JackCompiler.py
Top-level driver.  Accepts a single .jack file or a directory of .jack files.

Pipeline per file:
  Conv.jack  -->  ConvT.xml  (tokenizer)
             -->  Conv.xml   (parse tree)
             -->  Conv.vm    (VM code)

Usage:
  python JackCompiler.py <file.jack>
  python JackCompiler.py <directory/>
"""

import sys
import os

# Allow running from the src/ directory or from the project root
sys.path.insert(0, os.path.dirname(__file__))

from JackTokenizer    import JackTokenizer
from CompilationEngine import CompilationEngine


def compile_file(jack_path):
    print(f"Compiling: {jack_path}")
    tok    = JackTokenizer(jack_path)
    tokens = tok.tokenize()
    print(f"  Tokens : {len(tokens)}  ->  {tok.basename}T.xml")

    engine = CompilationEngine(tokens, jack_path)
    engine.compile_class()
    base = os.path.splitext(jack_path)[0]
    print(f"  Parse  : {base}.xml")
    print(f"  VM     : {base}.vm")


def main():
    if len(sys.argv) < 2:
        print("Usage: python JackCompiler.py <file.jack | directory>")
        sys.exit(1)

    target = sys.argv[1]

    if os.path.isdir(target):
        jack_files = [os.path.join(target, f)
                      for f in os.listdir(target) if f.endswith('.jack')]
        if not jack_files:
            print(f"No .jack files found in {target}")
            sys.exit(1)
        for jf in sorted(jack_files):
            compile_file(jf)
    elif os.path.isfile(target) and target.endswith('.jack'):
        compile_file(target)
    else:
        print(f"'{target}' is not a .jack file or directory.")
        sys.exit(1)


if __name__ == '__main__':
    main()