class Codewriter():
    def __init__(self,out):
        self.f=open(out,"w")
        self.file_name=""
        self.label_count=0
        self.current_function=""

    def w(self,x):self.f.write(x+"\n")

    def write_init(self):
        self.w("@256")
        self.w("D=A")
        self.w("@SP")
        self.w("M=D")
        self.write_call("Sys.init",0)

    def write_arithmetic(self,cmd):
        if cmd in ["add","sub","and","or"]:
            self.w("@SP");self.w("AM=M-1");self.w("D=M");self.w("A=A-1")
            if cmd=="add":self.w("M=M+D")
            if cmd=="sub":self.w("M=M-D")
            if cmd=="and":self.w("M=M&D")
            if cmd=="or":self.w("M=M|D")
        elif cmd in ["neg","not"]:
            self.w("@SP");self.w("A=M-1")
            if cmd=="neg":self.w("M=-M")
            if cmd=="not":self.w("M=!M")
        else:
            t=f"TRUE{self.label_count}"
            e=f"END{self.label_count}"
            self.label_count+=1
            self.w("@SP");self.w("AM=M-1");self.w("D=M");self.w("A=A-1");self.w("D=M-D")
            self.w(f"@{t}")
            if cmd=="eq":self.w("D;JEQ")
            if cmd=="gt":self.w("D;JGT")
            if cmd=="lt":self.w("D;JLT")
            self.w("@SP");self.w("A=M-1");self.w("M=0")
            self.w(f"@{e}");self.w("0;JMP")
            self.w(f"({t})");self.w("@SP");self.w("A=M-1");self.w("M=-1")
            self.w(f"({e})")

    def write_push_pop(self,cmd,seg,i):
        base={"local":"LCL","argument":"ARG","this":"THIS","that":"THAT"}

        if cmd=="c_push":
            if seg=="constant":
                self.w(f"@{i}");self.w("D=A")
            elif seg in base:
                self.w(f"@{base[seg]}");self.w("D=M");self.w(f"@{i}");self.w("A=D+A");self.w("D=M")
            elif seg=="temp":
                self.w(f"@{5+i}");self.w("D=M")
            elif seg=="pointer":
                self.w("@THIS" if i==0 else "@THAT");self.w("D=M")
            elif seg=="static":
                self.w(f"@{self.file_name}.{i}");self.w("D=M")

            self.w("@SP");self.w("A=M");self.w("M=D");self.w("@SP");self.w("M=M+1")

        else:
            if seg in base:
                self.w(f"@{base[seg]}");self.w("D=M");self.w(f"@{i}");self.w("D=D+A")
            elif seg=="temp":
                self.w(f"@{5+i}");self.w("D=A")
            elif seg=="pointer":
                self.w("@THIS" if i==0 else "@THAT");self.w("D=A")
            elif seg=="static":
                self.w(f"@{self.file_name}.{i}");self.w("D=A")

            self.w("@R13");self.w("M=D")
            self.w("@SP");self.w("AM=M-1");self.w("D=M")
            self.w("@R13");self.w("A=M");self.w("M=D")

    def write_label(self,l):
        self.w(f"({self.current_function}${l})")

    def write_goto(self,l):
        self.w(f"@{self.current_function}${l}");self.w("0;JMP")

    def write_if(self,l):
        self.w("@SP");self.w("AM=M-1");self.w("D=M")
        self.w(f"@{self.current_function}${l}");self.w("D;JNE")

    def write_function(self,name,n):
        self.current_function=name
        self.w(f"({name})")
        for _ in range(n):
            self.w("@0");self.w("D=A")
            self.w("@SP");self.w("A=M");self.w("M=D")
            self.w("@SP");self.w("M=M+1")

    def write_call(self,name,n):
        ret=f"RET{self.label_count}"
        self.label_count+=1

        self.w(f"@{ret}");self.w("D=A")
        self.w("@SP");self.w("A=M");self.w("M=D");self.w("@SP");self.w("M=M+1")

        for seg in ["LCL","ARG","THIS","THAT"]:
            self.w(f"@{seg}");self.w("D=M")
            self.w("@SP");self.w("A=M");self.w("M=D");self.w("@SP");self.w("M=M+1")

        self.w("@SP");self.w("D=M")
        self.w(f"@{n+5}");self.w("D=D-A")
        self.w("@ARG");self.w("M=D")

        self.w("@SP");self.w("D=M")
        self.w("@LCL");self.w("M=D")

        self.w(f"@{name}");self.w("0;JMP")
        self.w(f"({ret})")

    def write_return(self):
        self.w("@LCL");self.w("D=M");self.w("@R13");self.w("M=D")
        self.w("@5");self.w("A=D-A");self.w("D=M");self.w("@R14");self.w("M=D")

        self.w("@SP");self.w("AM=M-1");self.w("D=M")
        self.w("@ARG");self.w("A=M");self.w("M=D")

        self.w("@ARG");self.w("D=M+1");self.w("@SP");self.w("M=D")

        for seg in ["THAT","THIS","ARG","LCL"]:
            self.w("@R13");self.w("AM=M-1");self.w("D=M")
            self.w(f"@{seg}");self.w("M=D")

        self.w("@R14");self.w("A=M");self.w("0;JMP")

    def close(self):self.f.close()