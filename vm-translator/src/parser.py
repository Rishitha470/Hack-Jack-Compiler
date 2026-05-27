class Parser:
    def __init__(self,file):
        self.lines=[l.split("//")[0].strip() for l in open(file) if l.strip() and not l.strip().startswith("//")]
        self.index=-1

    def has_more_commands(self):
        return self.index+1<len(self.lines)
    
    def advance(self):
        self.index+=1
        self.current=self.lines[self.index].split()

    def command_type(self):
        c=self.current[0]
        if c=="push":return "c_push"
        if c=="pop":return "c_pop"
        if c=="label":return "c_label"
        if c=="goto":return "c_goto"
        if c=="if-goto":return "c_if"
        if c=="function":return "c_function"
        if c=="call":return "c_call"
        if c=="return":return "c_return"
        return "c_arithmetic"
    
    def arg1(self):
        if self.command_type()=='c_arithmetic':return self.current[0]
        return self.current[1]

    def arg2(self):
        return int(self.current[2])
        
