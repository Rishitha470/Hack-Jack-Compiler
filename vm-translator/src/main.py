import sys,os
from parser import Parser
from codewriter import Codewriter

path=sys.argv[1]

if os.path.isdir(path):
    files=[os.path.join(path,f) for f in os.listdir(path) if f.endswith(".vm")]
    out=os.path.join(path,os.path.basename(path)+".asm")
else:
    files=[path]
    out=path.replace(".vm",".asm")

cw=Codewriter(out)
#cw.write_init()

for file in files:
    cw.file_name=os.path.basename(file).replace(".vm","")
    p=Parser(file)

    while p.has_more_commands():
        p.advance()
        t=p.command_type()

        if t=="c_arithmetic":cw.write_arithmetic(p.arg1())
        elif t in ["c_push","c_pop"]:cw.write_push_pop(t,p.arg1(),p.arg2())
        elif t=="c_label":cw.write_label(p.arg1())
        elif t=="c_goto":cw.write_goto(p.arg1())
        elif t=="c_if":cw.write_if(p.arg1())
        elif t=="c_function":cw.write_function(p.arg1(),p.arg2())
        elif t=="c_call":cw.write_call(p.arg1(),p.arg2())
        elif t=="c_return":cw.write_return()

cw.close()