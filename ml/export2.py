import torch,sys
from net import *
for k,c,n,o in(('A2',(24,40,64,96,96),256,'coarse'),('B2',(24,48,72,96),96,'fine')):
    m=Net(c);m.load_state_dict(torch.load(k+'.pt'));m.eval();torch.onnx.export(m,torch.rand(1,6,n,n),f'../app/src/main/assets/{o}.onnx',input_names=['x'],output_names=['y'],opset_version=17,dynamo=False)
