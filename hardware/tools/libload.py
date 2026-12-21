import os, copy
from sexp import *
LIBDIR='/usr/share/kicad/symbols'
_cache={}
def load_lib(path):
    if path not in _cache:
        _cache[path]=parse(open(path).read())[0]
    return _cache[path]
def get_symbol(libpath, name):
    lib=load_lib(libpath)
    for s in find(lib,'symbol'):
        if s[1]==name:
            s=copy.deepcopy(s)
            ext=find1(s,'extends')
            if ext:
                parent=get_symbol(libpath, ext[1])
                # child props override; take parent's unit subsymbols & other attrs
                newsym=[Sym('symbol'),name]
                childprops={p[1]:p for p in find(s,'property')}
                for e in parent[2:]:
                    if isinstance(e,list) and e[0]=='property' and e[1] in childprops:
                        newsym.append(childprops.pop(e[1]))
                    elif isinstance(e,list) and e[0]=='symbol':
                        e=copy.deepcopy(e); e[1]=e[1].replace(ext[1],name,1); newsym.append(e)
                    else: newsym.append(copy.deepcopy(e))
                # insert remaining child props before first subsymbol
                idx=next(i for i,e in enumerate(newsym) if isinstance(e,list) and e[0]=='symbol')
                for p in childprops.values(): newsym.insert(idx,p); idx+=1
                return newsym
            return s
    raise KeyError(name)
def pins(sym):
    out=[]
    for sub in find(sym,'symbol'):
        unit=int(sub[1].rsplit('_',2)[-2])
        for p in find(sub,'pin'):
            at=find1(p,'at'); ln=find1(p,'length')
            nm=find1(p,'name'); nu=find1(p,'number')
            hidden = any(e==Sym('hide') for e in p) or (find1(p,'hide') is not None and find1(p,'hide')[1]=='yes')
            out.append(dict(unit=unit,type=str(p[1]),name=nm[1],num=nu[1],x=float(at[1]),y=float(at[2]),a=float(at[3]),len=float(ln[1]),hidden=hidden))
    return out
def prop(sym,name):
    for p in find(sym,'property'):
        if p[1]==name: return p[2]
