import re
class Sym(str): pass
def parse(text):
    tok=re.compile(r'\s*(\(|\)|"(?:[^"\\]|\\.)*"|[^\s()"]+)', re.S)
    pos=0; stack=[[]]
    for m in tok.finditer(text):
        t=m.group(1)
        if t=='(':
            stack.append([])
        elif t==')':
            l=stack.pop(); stack[-1].append(l)
        elif t.startswith('"'):
            stack[-1].append(t[1:-1].replace('\\"','"').replace('\\\\','\\'))
        else:
            stack[-1].append(Sym(t))
    return stack[0]
def q(s):
    return '"'+str(s).replace('\\','\\\\').replace('"','\\"').replace('\n','\\n')+'"'
def dump(x, ind=0):
    if isinstance(x,list):
        if not x: return '()'
        simple=all(not isinstance(e,list) for e in x)
        if simple: return '('+' '.join(dump(e) for e in x)+')'
        out='('+' '.join(dump(e) for e in x if not isinstance(e,list))
        for e in x:
            if isinstance(e,list): out+='\n'+'\t'*(ind+1)+dump(e,ind+1)
        return out+'\n'+'\t'*ind+')'
    if isinstance(x,Sym): return str(x)
    if isinstance(x,bool): return 'yes' if x else 'no'
    if isinstance(x,(int,float)):
        if isinstance(x,float):
            s=('%.4f'%x).rstrip('0').rstrip('.'); return s if s not in ('-0','') else '0'
        return str(x)
    return q(x)
def find(l,key):
    return [e for e in l if isinstance(e,list) and e and e[0]==key]
def find1(l,key):
    r=find(l,key); return r[0] if r else None
