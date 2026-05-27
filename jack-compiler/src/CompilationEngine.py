"""
CompilationEngine.py
Recursive-descent parser for the Jack language.
  Stage 1: emits an XML parse tree  (<ClassName>.xml)
  Stage 2: emits VM code            (<ClassName>.vm)

Grammar: Fig 10.5, The Elements of Computing Systems (Nisan & Schocken, 2nd ed.)
"""

import os
from SymbolTable import SymbolTable
from VMWriter    import VMWriter

XML_ESCAPE = {'<': '&lt;', '>': '&gt;', '&': '&amp;', '"': '&quot;'}

def escape(s):
    for ch, rep in XML_ESCAPE.items():
        s = s.replace(ch, rep)
    return s

OP_MAP = {
    '+': 'add', '-': 'sub',
    '&': 'and', '|': 'or',
    '<': 'lt',  '>': 'gt', '=': 'eq',
}


class CompilationEngine:
    def __init__(self, tokens, src_path):
        """
        tokens   : list of (type, value) from JackTokenizer
        src_path : path to the original .jack file (used to derive output paths)
        """
        self._tokens  = tokens
        self._pos     = 0
        self._indent  = 0
        self._xml     = []         # parse-tree XML lines

        base     = os.path.splitext(src_path)[0]
        self._class_name = os.path.basename(base)

        self._xml_path = base + '.xml'
        self._vm_path  = base + '.vm'

        self._sym  = SymbolTable()
        self._vm   = VMWriter(self._vm_path)
        self._label_count = 0

    # ==================================================================
    # Public entry point
    # ==================================================================
    def compile_class(self):
        self._compile_class()
        self._vm.close()
        self._write_xml()

    # ==================================================================
    # XML helpers
    # ==================================================================
    def _xml_open(self, tag):
        self._xml.append('  ' * self._indent + f'<{tag}>')
        self._indent += 1

    def _xml_close(self, tag):
        self._indent -= 1
        self._xml.append('  ' * self._indent + f'</{tag}>')

    def _xml_token(self, ttype, tval):
        self._xml.append('  ' * self._indent +
                         f'<{ttype}> {escape(tval)} </{ttype}>')

    def _write_xml(self):
        with open(self._xml_path, 'w') as f:
            f.write('\n'.join(self._xml) + '\n')

    # ==================================================================
    # Token navigation
    # ==================================================================
    def _peek(self):
        if self._pos < len(self._tokens):
            return self._tokens[self._pos]
        return (None, None)

    def _advance(self):
        tok = self._tokens[self._pos]
        self._pos += 1
        return tok

    def _eat(self, expected_val=None, expected_type=None):
        ttype, tval = self._advance()
        if expected_val  is not None and tval  != expected_val:
            raise SyntaxError(f"Expected '{expected_val}', got '{tval}'")
        if expected_type is not None and ttype != expected_type:
            raise SyntaxError(f"Expected type '{expected_type}', got '{ttype}'")
        self._xml_token(ttype, tval)
        return ttype, tval

    def _new_label(self, prefix='L'):
        lbl = f'{self._class_name}_{prefix}_{self._label_count}'
        self._label_count += 1
        return lbl

    # ==================================================================
    # Grammar rules
    # ==================================================================

    # class: 'class' className '{' classVarDec* subroutineDec* '}'
    def _compile_class(self):
        self._xml_open('class')
        self._eat('class')
        _, self._class_name = self._eat(expected_type='identifier')
        self._eat('{')

        while self._peek()[1] in ('static', 'field'):
            self._compile_class_var_dec()

        while self._peek()[1] in ('constructor', 'function', 'method'):
            self._compile_subroutine_dec()

        self._eat('}')
        self._xml_close('class')

    # classVarDec: ('static'|'field') type varName (',' varName)* ';'
    def _compile_class_var_dec(self):
        self._xml_open('classVarDec')
        _, kind = self._eat()                      # 'static' or 'field'
        typ     = self._compile_type()
        _, name = self._eat(expected_type='identifier')
        self._sym.define(name, typ, kind)

        while self._peek()[1] == ',':
            self._eat(',')
            _, name = self._eat(expected_type='identifier')
            self._sym.define(name, typ, kind)

        self._eat(';')
        self._xml_close('classVarDec')

    # type: 'int'|'char'|'boolean'|className
    def _compile_type(self):
        ttype, tval = self._advance()
        self._xml_token(ttype, tval)
        return tval

    # subroutineDec: ('constructor'|'function'|'method')
    #                ('void'|type) subroutineName '(' parameterList ')' subroutineBody
    def _compile_subroutine_dec(self):
        self._xml_open('subroutineDec')
        self._sym.start_subroutine()

        _, sub_kind = self._eat()                   # constructor/function/method
        self._compile_type()                        # return type
        _, sub_name = self._eat(expected_type='identifier')

        # 'method' receives 'this' as argument 0
        if sub_kind == 'method':
            self._sym.define('this', self._class_name, 'argument')

        self._eat('(')
        self._compile_parameter_list()
        self._eat(')')
        self._compile_subroutine_body(sub_name, sub_kind)
        self._xml_close('subroutineDec')

    # parameterList: ((type varName) (',' type varName)*)?
    def _compile_parameter_list(self):
        self._xml_open('parameterList')
        if self._peek()[1] != ')':
            typ  = self._compile_type()
            _, name = self._eat(expected_type='identifier')
            self._sym.define(name, typ, 'argument')
            while self._peek()[1] == ',':
                self._eat(',')
                typ  = self._compile_type()
                _, name = self._eat(expected_type='identifier')
                self._sym.define(name, typ, 'argument')
        self._xml_close('parameterList')

    # subroutineBody: '{' varDec* statements '}'
    def _compile_subroutine_body(self, sub_name, sub_kind):
        self._xml_open('subroutineBody')
        self._eat('{')

        while self._peek()[1] == 'var':
            self._compile_var_dec()

        n_locals = self._sym.var_count('local')
        full_name = f'{self._class_name}.{sub_name}'
        self._vm.write_function(full_name, n_locals)

        if sub_kind == 'constructor':
            n_fields = self._sym.var_count('field')
            self._vm.write_push('constant', n_fields)
            self._vm.write_call('Memory.alloc', 1)
            self._vm.write_pop('pointer', 0)
        elif sub_kind == 'method':
            self._vm.write_push('argument', 0)
            self._vm.write_pop('pointer', 0)

        self._compile_statements()
        self._eat('}')
        self._xml_close('subroutineBody')

    # varDec: 'var' type varName (',' varName)* ';'
    def _compile_var_dec(self):
        self._xml_open('varDec')
        self._eat('var')
        typ = self._compile_type()
        _, name = self._eat(expected_type='identifier')
        self._sym.define(name, typ, 'local')
        while self._peek()[1] == ',':
            self._eat(',')
            _, name = self._eat(expected_type='identifier')
            self._sym.define(name, typ, 'local')
        self._eat(';')
        self._xml_close('varDec')

    # statements: statement*
    def _compile_statements(self):
        self._xml_open('statements')
        while self._peek()[1] in ('let', 'if', 'while', 'do', 'return'):
            v = self._peek()[1]
            if   v == 'let':    self._compile_let()
            elif v == 'if':     self._compile_if()
            elif v == 'while':  self._compile_while()
            elif v == 'do':     self._compile_do()
            elif v == 'return': self._compile_return()
        self._xml_close('statements')

    # letStatement: 'let' varName ('[' expression ']')? '=' expression ';'
    def _compile_let(self):
        self._xml_open('letStatement')
        self._eat('let')
        _, name = self._eat(expected_type='identifier')

        is_array = self._peek()[1] == '['
        if is_array:
            # Push base address of array
            self._vm.write_push(self._sym.kind_of(name),
                                self._sym.index_of(name))
            self._eat('[')
            self._compile_expression()   # index
            self._eat(']')
            self._vm.write_arithmetic('add')   # base + index -> on stack

        self._eat('=')
        self._compile_expression()       # RHS value
        self._eat(';')

        if is_array:
            # pointer 1 / that 0 idiom:
            # Stack: ... [base+index, value]
            # Pop value to temp, set pointer 1, push value, pop that 0
            self._vm.write_pop('temp', 0)          # save RHS
            self._vm.write_pop('pointer', 1)       # THAT = base+index
            self._vm.write_push('temp', 0)         # restore RHS
            self._vm.write_pop('that', 0)          # RAM[THAT+0] = value
        else:
            self._vm.write_pop(self._sym.kind_of(name),
                               self._sym.index_of(name))

        self._xml_close('letStatement')

    # ifStatement: 'if' '(' expression ')' '{' statements '}'
    #              ('else' '{' statements '}')?
    def _compile_if(self):
        self._xml_open('ifStatement')
        lbl_false = self._new_label('IF_FALSE')
        lbl_end   = self._new_label('IF_END')

        self._eat('if')
        self._eat('(')
        self._compile_expression()
        self._eat(')')
        self._vm.write_arithmetic('not')
        self._vm.write_if(lbl_false)

        self._eat('{')
        self._compile_statements()
        self._eat('}')
        self._vm.write_goto(lbl_end)

        self._vm.write_label(lbl_false)
        if self._peek()[1] == 'else':
            self._eat('else')
            self._eat('{')
            self._compile_statements()
            self._eat('}')

        self._vm.write_label(lbl_end)
        self._xml_close('ifStatement')

    # whileStatement: 'while' '(' expression ')' '{' statements '}'
    def _compile_while(self):
        self._xml_open('whileStatement')
        lbl_top  = self._new_label('WHILE_TOP')
        lbl_exit = self._new_label('WHILE_EXIT')

        self._vm.write_label(lbl_top)
        self._eat('while')
        self._eat('(')
        self._compile_expression()
        self._eat(')')
        self._vm.write_arithmetic('not')
        self._vm.write_if(lbl_exit)

        self._eat('{')
        self._compile_statements()
        self._eat('}')
        self._vm.write_goto(lbl_top)
        self._vm.write_label(lbl_exit)
        self._xml_close('whileStatement')

    # doStatement: 'do' subroutineCall ';'
    def _compile_do(self):
        self._xml_open('doStatement')
        self._eat('do')
        self._compile_subroutine_call()
        self._eat(';')
        self._vm.write_pop('temp', 0)   # discard void return value
        self._xml_close('doStatement')

    # returnStatement: 'return' expression? ';'
    def _compile_return(self):
        self._xml_open('returnStatement')
        self._eat('return')
        if self._peek()[1] != ';':
            self._compile_expression()
        else:
            self._vm.write_push('constant', 0)   # void return
        self._eat(';')
        self._vm.write_return()
        self._xml_close('returnStatement')

    # expression: term (op term)*
    def _compile_expression(self):
        self._xml_open('expression')
        self._compile_term()
        while self._peek()[1] in ('+','-','*','/','&','|','<','>','='):
            _, op = self._eat()
            self._compile_term()
            if   op == '+': self._vm.write_arithmetic('add')
            elif op == '-': self._vm.write_arithmetic('sub')
            elif op == '*': self._vm.write_call('Math.multiply', 2)
            elif op == '/': self._vm.write_call('Math.divide', 2)
            elif op == '&': self._vm.write_arithmetic('and')
            elif op == '|': self._vm.write_arithmetic('or')
            elif op == '<': self._vm.write_arithmetic('lt')
            elif op == '>': self._vm.write_arithmetic('gt')
            elif op == '=': self._vm.write_arithmetic('eq')
        self._xml_close('expression')

    # term: integerConstant | stringConstant | keywordConstant |
    #       varName | varName '[' expression ']' |
    #       subroutineCall | '(' expression ')' | unaryOp term
    def _compile_term(self):
        self._xml_open('term')
        ttype, tval = self._peek()

        if ttype == 'integerConstant':
            self._eat()
            self._vm.write_push('constant', int(tval))

        elif ttype == 'stringConstant':
            self._eat()
            # Allocate string, append each character
            self._vm.write_push('constant', len(tval))
            self._vm.write_call('String.new', 1)
            for ch in tval:
                self._vm.write_push('constant', ord(ch))
                self._vm.write_call('String.appendChar', 2)

        elif tval in ('true', 'false', 'null', 'this'):
            self._eat()
            if tval == 'true':
                self._vm.write_push('constant', 0)
                self._vm.write_arithmetic('not')
            elif tval in ('false', 'null'):
                self._vm.write_push('constant', 0)
            else:  # this
                self._vm.write_push('pointer', 0)

        elif tval == '(':
            self._eat('(')
            self._compile_expression()
            self._eat(')')

        elif tval in ('-', '~'):
            _, op = self._eat()
            self._compile_term()
            if op == '-':
                self._vm.write_arithmetic('neg')
            else:
                self._vm.write_arithmetic('not')

        elif ttype == 'identifier':
            # Look ahead to distinguish varName, array access, subroutine call
            nxt = self._tokens[self._pos + 1][1] if self._pos + 1 < len(self._tokens) else ''

            if nxt == '[':
                # Array access: varName '[' expression ']'
                _, name = self._eat(expected_type='identifier')
                self._vm.write_push(self._sym.kind_of(name),
                                    self._sym.index_of(name))
                self._eat('[')
                self._compile_expression()
                self._eat(']')
                self._vm.write_arithmetic('add')
                self._vm.write_pop('pointer', 1)
                self._vm.write_push('that', 0)

            elif nxt in ('(', '.'):
                # Subroutine call
                self._compile_subroutine_call()

            else:
                # Plain variable
                _, name = self._eat(expected_type='identifier')
                self._vm.write_push(self._sym.kind_of(name),
                                    self._sym.index_of(name))

        self._xml_close('term')

    # subroutineCall: subroutineName '(' expressionList ')' |
    #                 (className|varName) '.' subroutineName '(' expressionList ')'
    def _compile_subroutine_call(self, first_name=None):
        if first_name is None:
            _, first_name = self._eat(expected_type='identifier')

        n_args = 0

        if self._peek()[1] == '.':
            self._eat('.')
            _, sub_name = self._eat(expected_type='identifier')

            if self._sym.contains(first_name):
                # Method call on an object variable
                obj_type = self._sym.type_of(first_name)
                self._vm.write_push(self._sym.kind_of(first_name),
                                    self._sym.index_of(first_name))
                full_name = f'{obj_type}.{sub_name}'
                n_args = 1
            else:
                # Function/constructor call on a class
                full_name = f'{first_name}.{sub_name}'
        else:
            # Implicit method call on 'this'
            self._eat('(')
            self._vm.write_push('pointer', 0)
            n_args = 1 + self._compile_expression_list()
            self._eat(')')
            self._vm.write_call(f'{self._class_name}.{first_name}', n_args)
            return

        self._eat('(')
        n_args += self._compile_expression_list()
        self._eat(')')
        self._vm.write_call(full_name, n_args)

    # expressionList: (expression (',' expression)*)?
    def _compile_expression_list(self):
        self._xml_open('expressionList')
        count = 0
        if self._peek()[1] != ')':
            self._compile_expression()
            count = 1
            while self._peek()[1] == ',':
                self._eat(',')
                self._compile_expression()
                count += 1
        self._xml_close('expressionList')
        return count
