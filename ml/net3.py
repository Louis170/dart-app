from net import *
class Net3(Net):
    def __init__(s,ch,nout=3):
        super().__init__(ch);s.o=nn.Conv2d(ch[0],nout,1);nn.init.constant_(s.o.bias,-4)
