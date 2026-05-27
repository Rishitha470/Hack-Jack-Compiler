"""
SymbolTable.py
Two-scope symbol table for the Jack compiler.
  Class scope  : static, field
  Subroutine scope : argument, local (var)
"""


class SymbolTable:
    def __init__(self):
        self._class_table      = {}   # name -> (type, kind, index)
        self._subroutine_table = {}
        self._counts = {'static': 0, 'field': 0, 'argument': 0, 'local': 0}

    # ------------------------------------------------------------------
    # Reset subroutine scope (called at the start of every subroutine)
    # ------------------------------------------------------------------
    def start_subroutine(self):
        self._subroutine_table = {}
        self._counts['argument'] = 0
        self._counts['local']    = 0

    # ------------------------------------------------------------------
    # Define a new identifier
    # ------------------------------------------------------------------
    def define(self, name, typ, kind):
        """
        kind in {'static','field','argument','local'}
        """
        idx = self._counts[kind]
        self._counts[kind] += 1
        if kind in ('static', 'field'):
            self._class_table[name] = (typ, kind, idx)
        else:
            self._subroutine_table[name] = (typ, kind, idx)

    # ------------------------------------------------------------------
    # Look-up helpers (subroutine scope shadows class scope)
    # ------------------------------------------------------------------
    def _entry(self, name):
        if name in self._subroutine_table:
            return self._subroutine_table[name]
        if name in self._class_table:
            return self._class_table[name]
        return None

    def type_of(self, name):
        e = self._entry(name)
        return e[0] if e else None

    def kind_of(self, name):
        """Returns VM segment name: static/this/argument/local, or None."""
        e = self._entry(name)
        if not e:
            return None
        kind = e[1]
        return 'this' if kind == 'field' else kind

    def index_of(self, name):
        e = self._entry(name)
        return e[2] if e else None

    def var_count(self, kind):
        return self._counts[kind]

    def contains(self, name):
        return self._entry(name) is not None

    # ------------------------------------------------------------------
    # Debug dump (used for Analysis Question 2)
    # ------------------------------------------------------------------
    def dump(self):
        print("  -- Class scope --")
        for name, (t, k, i) in sorted(self._class_table.items(),
                                       key=lambda x: (x[1][1], x[1][2])):
            print(f"    {name:20s} type={t:10s} kind={k:10s} index={i}")
        print("  -- Subroutine scope --")
        for name, (t, k, i) in sorted(self._subroutine_table.items(),
                                        key=lambda x: (x[1][1], x[1][2])):
            print(f"    {name:20s} type={t:10s} kind={k:10s} index={i}")