import os as _os; _os.chdir(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)),'data'))
import json, sys
from rpc import *
P='0xbc6426cdbce142dfbff33303dc0923509f61eedc'; PT='0x'+'0'*24+P[2:]
TOK={'NVDA':('0xd0601ce157db5bdc3162bbac2a2c8af5320d9eec',1e18),'USDG':('0x5fc5360d0400a0fd4f2af552add042d716f1d168',1e6)}
T='0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef'
lo,hi=int(sys.argv[1]),int(sys.argv[2]); rows=[]
for sym,(a,dec) in TOK.items():
    for b in range(lo,hi,200000):
        e=min(hi,b+200000)-1
        for side,tp in (('in',[T,None,PT]),('out',[T,PT])):
            for l in rpc('eth_getLogs',[{'address':a,'topics':tp,'fromBlock':hex(b),'toBlock':hex(e)}]):
                rows.append(dict(tok=sym,side=side,blk=int(l['blockNumber'],16),li=int(l['logIndex'],16),tx=l['transactionHash'],
                    other='0x'+(l['topics'][1] if side=='in' else l['topics'][2])[-40:],amt=int(l['data'],16)/dec))
bal={s:int(rpc('eth_call',[{'to':a,'data':'0x70a08231'+PT[2:]},hex(hi-1)]),16)/d for s,(a,d) in TOK.items()}
json.dump(dict(rows=rows,bal_at_end=bal,end_block=hi-1),open('transfers.json','w')); print(len(rows),bal)
