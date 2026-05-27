"""
JackTokenizer.py
Converts a .jack source file into a stream of classified tokens and
writes <ClassName>T.xml.
"""

import re
import os

KEYWORDS = {
    'class','constructor','function','method','field','static',
    'var','int','char','boolean','void','true','false','null','this',
    'let','do','if','else','while','return'
}

SYMBOLS = set('{}()[].,;+-*/&|<>=~')

XML_ESCAPE = {
    '<': '&lt;',
    '>': '&gt;',
    '&': '&amp;',
    '"': '&quot;',
}

def escape(s):
    for ch, rep in XML_ESCAPE.items():
        s = s.replace(ch, rep)
    return s


class JackTokenizer:
    def __init__(self, filepath):
        self.filepath = filepath
        self.basename = os.path.splitext(os.path.basename(filepath))[0]
        self.tokens = []   # list of (type, value) tuples

    # ------------------------------------------------------------------
    # Public interface
    # ------------------------------------------------------------------
    def tokenize(self):
        """Return the token list and write <ClassNameT>.xml alongside input."""
        src = self._load_stripped()
        self._lex(src)
        xml_path = os.path.join(
            os.path.dirname(self.filepath),
            self.basename + 'T.xml'
        )
        self._write_xml(xml_path)
        return self.tokens

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------
    def _load_stripped(self):
        """
        Read the file and strip all comments and excess whitespace.

        Why a state machine (not a single-line regex)?
        A regex like r'/\\*.*?\\*/' with re.DOTALL handles simple cases,
        but the Jack spec allows /* ... */ to span many lines and even
        contain characters that could confuse single-pass regex patterns.
        A state machine processes one character at a time so it can
        correctly track whether we are inside a block comment, a line
        comment, or a string literal — without any backtracking issues.
        See Analysis Question 1 in the report for a concrete failure case.
        """
        with open(self.filepath, 'r') as f:
            raw = f.read()

        result = []
        i = 0
        n = len(raw)
        in_block = False   # inside /* ... */
        in_line  = False   # inside // ...
        in_str   = False   # inside "..."

        while i < n:
            ch = raw[i]

            if in_block:
                if ch == '*' and i + 1 < n and raw[i+1] == '/':
                    in_block = False
                    i += 2
                else:
                    i += 1
                continue

            if in_line:
                if ch == '\n':
                    in_line = False
                    result.append('\n')
                i += 1
                continue

            if in_str:
                result.append(ch)
                if ch == '"':
                    in_str = False
                i += 1
                continue

            # Not inside any comment/string
            if ch == '/' and i + 1 < n:
                nxt = raw[i+1]
                if nxt == '/':
                    in_line = True
                    i += 2
                    continue
                if nxt == '*':
                    in_block = True
                    i += 2
                    continue

            if ch == '"':
                in_str = True
                result.append(ch)
                i += 1
                continue

            result.append(ch)
            i += 1

        return ''.join(result)

    def _lex(self, src):
        """Tokenise the stripped source into self.tokens."""
        i = 0
        n = len(src)
        while i < n:
            ch = src[i]

            # Skip whitespace
            if ch in ' \t\r\n':
                i += 1
                continue

            # Symbol (single character)
            if ch in SYMBOLS:
                self.tokens.append(('symbol', ch))
                i += 1
                continue

            # String constant
            if ch == '"':
                j = i + 1
                while j < n and src[j] != '"':
                    j += 1
                self.tokens.append(('stringConstant', src[i+1:j]))
                i = j + 1
                continue

            # Integer constant
            if ch.isdigit():
                j = i
                while j < n and src[j].isdigit():
                    j += 1
                val = int(src[i:j])
                if val > 32767:
                    raise ValueError(f"Integer constant {val} out of range [0,32767]")
                self.tokens.append(('integerConstant', str(val)))
                i = j
                continue

            # Keyword or identifier
            if ch.isalpha() or ch == '_':
                j = i
                while j < n and (src[j].isalnum() or src[j] == '_'):
                    j += 1
                word = src[i:j]
                if word in KEYWORDS:
                    self.tokens.append(('keyword', word))
                else:
                    self.tokens.append(('identifier', word))
                i = j
                continue

            # Unknown character — skip (shouldn't happen in valid Jack)
            i += 1

    def _write_xml(self, path):
        lines = ['<tokens>']
        for ttype, tval in self.tokens:
            lines.append(f'  <{ttype}> {escape(tval)} </{ttype}>')
        lines.append('</tokens>')
        with open(path, 'w') as f:
            f.write('\n'.join(lines) + '\n')


# ------------------------------------------------------------------
# CLI entry point
# ------------------------------------------------------------------
if __name__ == '__main__':
    import sys
    if len(sys.argv) < 2:
        print("Usage: python JackTokenizer.py <file.jack>")
        sys.exit(1)
    tok = JackTokenizer(sys.argv[1])
    tokens = tok.tokenize()
    print(f"Tokenised {len(tokens)} tokens  ->  {tok.basename}T.xml")
