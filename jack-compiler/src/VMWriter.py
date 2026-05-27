"""
VMWriter.py
Thin wrapper that writes VM commands to a .vm output file.
"""


class VMWriter:
    def __init__(self, filepath):
        self._f = open(filepath, 'w')

    # Arithmetic / logical
    ARITHMETIC = {
        '+': 'add', '-': 'sub', '*': None, '/': None,
        '&': 'and', '|': 'or',
        '<': 'lt',  '>': 'gt', '=': 'eq',
        '~': 'not', 'neg': 'neg',
    }

    def write_push(self, segment, index):
        self._f.write(f'push {segment} {index}\n')

    def write_pop(self, segment, index):
        self._f.write(f'pop {segment} {index}\n')

    def write_arithmetic(self, command):
        """command is the VM op string e.g. 'add', 'sub', 'neg' …"""
        self._f.write(f'{command}\n')

    def write_label(self, label):
        self._f.write(f'label {label}\n')

    def write_goto(self, label):
        self._f.write(f'goto {label}\n')

    def write_if(self, label):
        self._f.write(f'if-goto {label}\n')

    def write_call(self, name, n_args):
        self._f.write(f'call {name} {n_args}\n')

    def write_function(self, name, n_locals):
        self._f.write(f'function {name} {n_locals}\n')

    def write_return(self):
        self._f.write('return\n')

    def close(self):
        self._f.close()
