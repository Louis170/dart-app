import torch,sys
from net3 import *
o=sys.argv[1] if len(sys.argv)>1 else '../app/src/main/assets'
import os
for f,c,n,k,name in(('M3.pt',(32,56,80,112),128,3,'mid'),('F3.pt',(24,48,72,96),96,2,'fine')):
    if not os.path.exists(f):continue
    m=Net3(c,k);m.load_state_dict(torch.load(f));m.eval();torch.onnx.export(m,torch.rand(1,6,n,n),f'{o}/{name}.onnx',input_names=['x'],output_names=['y'],opset_version=17,dynamo=False)
