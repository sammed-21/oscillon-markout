import os as _os; _os.chdir(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)),'data'))
import sys, json
from rpc import *
A='0xbc6426cdbce142dfbff33303dc0923509f61eedc'
SW='0x9734819749a91fc3be03ea83205f924ee08479bd3f0da48efc91d94d050cac1e'
def i128(h):
    v=int(h,16); return v-(1<<128) if v>=1<<127 else v
lo,hi,out=int(sys.argv[1]),int(sys.argv[2]),sys.argv[3]
rows=[]; blocks=set()
for b in range(lo,hi,50000):
    for l in rpc('eth_getLogs',[{'address':A,'topics':[SW],'fromBlock':hex(b),'toBlock':hex(min(hi-1,b+49999))}]):
        d=l['data'][2:]
        rows.append(dict(blk=int(l['blockNumber'],16),li=int(l['logIndex'],16),tx=l['transactionHash'],
            sender='0x'+l['topics'][1][-40:],recipient='0x'+l['topics'][2][-40:],
            p=int(d[0:64],16),dnvda=i128(d[64:96])/1e18,dusdg=i128(d[96:128])/1e6,x=i128(d[128:160]),y=i128(d[160:192])))
json.dump(rows,open(out,'w'))
print(len(rows))
