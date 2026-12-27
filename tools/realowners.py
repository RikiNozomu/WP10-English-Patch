# translations/owners_real.tsv + jockeys_real.tsv -> unb_patches_real.json: real names, readings and racing silks (runs after ownfix.py).
# usage: realowners.py <folder with unb3/*.bin> <out.json> <list.tsv>...     realowners.py test
# Club names over 12 letters show up blank in Edit Mode (11 is fine, 12 not tried), so 11 is the limit here.
# Silk bytes: owner (72B) +3 sleeve colours, +4 body colours, bits 66-70 sleeve pattern, 71-75 body pattern
#             club (140B) +3 sleeve colours, +7 body colours, bits 207-211 sleeve pattern, 212-216 body pattern
#             colour byte = base | pattern colour<<4. Orders below are the ones in the exe.
import sys,re,json,struct,glob,os
from hk import enc_kana
COL='白 桃 赤 黄 緑 水色 青 薄紫 紫 海老 茶 鼠 黒'.split()
BP='なし 一本輪 二本輪 三本輪 菱山形 山形一本輪 山形二本輪 鋸歯形 襷 十字襷 帯 縦縞 格子 元禄 ダイヤモンド うろこ 星散 井桁 玉霰 蛇目 銭形'.split()
SL='なし 一本輪 二本輪 三本輪 菱山形 山形一本輪 山形二本輪 鋸歯形 鋸歯形一本輪 鋸歯形二本輪 縦縞 格子 元禄 ダイヤモンド うろこ 星散 井桁 玉霰 蛇目 銭形'.split()
LAY={72:(3,4,66,71),140:(3,7,207,212)}
CR='|'.join(sorted(COL,key=len,reverse=True))
def parse(t):
    """netkeiba 勝負服 text -> (body base, body colour, body pattern, sleeve base, sleeve colour, sleeve pattern)"""
    t=t.replace('一文字','一本輪').replace('型','形').replace('銭形散','銭形').replace('蛇目散','蛇目')
    P=t.split('，'); b=COL.index(P[0]); body=[b,b,0]; sl=[b,b,0]
    for i,x in enumerate(P[1:],1):
        m=re.fullmatch(rf'({CR})?袖(?:({CR})(.+))?',x)
        if m:
            if m[1]: sl[0]=sl[1]=COL.index(m[1])
            if m[2]: sl[1:]=COL.index(m[2]),SL.index(m[3])
            continue
        m=re.fullmatch(rf'({CR})(.+)',x); c,p=COL.index(m[1]),m[2]; body[1:]=c,BP.index(p)
        # a pattern covers the sleeves too unless a 袖 part follows it (checked on netkeiba's silk images); sashes never do
        if p in SL and not any('袖' in y for y in P[i+1:]):
            if not sl[2]: sl[1:]=c,SL.index(p)
            elif p=='鋸歯形' and sl[1]==c and sl[2] in (1,2): sl[2]+=7
            else: raise ValueError('two sleeve patterns: '+t)
    return (*body,*sl)
def get(r):
    s,b,ps,pb=LAY[len(r)]; v=int.from_bytes(r,'little')
    return r[b]&15,r[b]>>4,v>>pb&31,r[s]&15,r[s]>>4,v>>ps&31
def put(r,k):
    s,b,ps,pb=LAY[len(r)]; r=bytearray(r); r[b]=k[0]|k[1]<<4; r[s]=k[3]|k[4]<<4
    v=int.from_bytes(r,'little')&~(31<<pb)&~(31<<ps)|k[2]<<pb|k[5]<<ps
    return v.to_bytes(len(r),'little')
# table size -> id prefix, offset of the two name fields, of the two reading fields
TAB={(4501,72):('',(20,37),(54,63)),(49,140):('C',(48,65),(82,91)),(2047,56):('J',(4,21),(38,47)),(38,204):('F',16,29)}
def cut(e,split):  # two fields of 16 letters, second one starts with the space; split = surname and given name have their own box
    k=e.rfind(' ') if split else e.rfind(' ',0,17) if len(e)>16 else 16
    if k<0: k=16
    assert 0<k<=16 and len(e)-k<=16,e
    return e[:k],e[k:]
def test():
    f=lambda t:(lambda k:(COL[k[0]],COL[k[1]],BP[k[2]],COL[k[3]],COL[k[4]],SL[k[5]]))(parse(t))
    assert f('白，緑一本輪，袖緑縦縞')==('白','緑','一本輪','白','緑','縦縞')           # Mejiro
    assert f('黄，赤袖，水色二本輪')==('黄','水色','二本輪','赤','水色','二本輪')         # Agnes
    assert f('黒，青袖，黄鋸歯形')==('黒','黄','鋸歯形','青','黄','鋸歯形')              # Kaneko
    assert f('白，青二本輪')==('白','青','二本輪','白','青','二本輪')                   # Hishi
    assert f('緑，白襷')==('緑','白','襷','緑','緑','なし')                            # Wada
    assert f('赤，袖黄一本輪，黄鋸歯形')==('赤','黄','鋸歯形','赤','黄','鋸歯形一本輪')   # Sekiguchi
    assert f('赤，緑袖赤一本輪')==('赤','赤','なし','緑','赤','一本輪')                 # Ruffian
    r=bytes(range(140)); k=parse('黄，赤袖，水色二本輪')
    for n in (72,140): assert get(put(r[:n],k))==k and put(put(r[:n],k),get(r[:n]))==r[:n]
    assert cut('Yasuda Takayuki','J')==('Yasuda',' Takayuki') and cut('Kaneko Makoto Holdings','C')==('Kaneko Makoto',' Holdings')
    assert cut('Big','C')==('Big','') and cut('Oshiro Keizo','')==('Oshiro Keizo','')
    print('ok')
def main(src,out,*tsv):
    L=[l.rstrip('\n').split('\t') for f in tsv for l in open(f,encoding='utf-8') if l.strip() and l[0]!='#']; P=[]
    z=lambda b:b.split(b'\0')[0].decode('cp932')
    F=lambda s,n:(s.encode('ascii')+b'\0'*(n-len(s))).hex()
    for p in sorted(glob.glob(src+'/unb3/*.bin')):
        d=open(p,'rb').read(); i=int(os.path.basename(p)[:4])
        size=struct.unpack_from('<II',d,4) if d[:4]==b'8MAG' else 0
        if size not in TAB: continue
        pre,nm,rd=TAB[size]
        for id_,old,real,en,read,silk,*_ in L:
            if re.match('[A-Z]?',id_)[0]!=pre: continue
            a=12+size[1]*int(id_.lstrip('CJF')); r=d[a:a+size[1]]; co=z(r[100:114]) if pre=='C' else ''
            if pre=='F':  # farm: one 12-byte name, one 15-byte reading
                k=enc_kana(read); assert old==z(r[nm:nm+12]) and len(en)<12 and len(k)<16,(i,id_,old)
                P+=[[i,a+nm,F(en,12)],[i,a+rd,(k+b'\0'*(15-len(k))).hex()]]; continue
            n1,n2=nm
            assert old==(co or z(r[n1:n1+17])+z(r[n2:n2+17])),(i,id_,old)
            en,_,boss=en.partition('|')  # representative of a club
            if boss: assert co; P+=[[i,a+k,F(x,17)] for k,x in zip((n1,n2),cut(boss,'J'))]
            if en!='-':
                if co: assert len(en)<12,en; P.append([i,a+100,F(en,30)])
                else: x,y=cut(en,pre); P+=[[i,a+n1,F(x,17)],[i,a+n2,F(y,17)]]
            if read!='-':
                for k,x in zip(rd,(read+'|').split('|')):
                    assert len(x)<9,read; P.append([i,a+k,(enc_kana(x)+b'\0'*(9-len(x))).hex()])
            if silk!='-':
                q=put(r,parse(silk)); s,b,ps,pb=LAY[size[1]]
                P+=[[i,a+k,q[k:k+1].hex()] for k in sorted({s,b,*range(ps//8,(pb+4)//8+1)})]
    json.dump(P,open(out,'w')); print(len(L),'people',len(P),'patches')
if __name__=='__main__': test() if sys.argv[1:]==['test'] else main(*sys.argv[1:])
