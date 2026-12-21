"""Bounded, allowlisted expression parsing and exact symbolic solving.
No eval(), sympify(string), or untrusted parse_expr().
"""
import re
import signal

def group(text, start):
    if start >= len(text) or text[start] != "{":
        raise ValueError("Expected a braced math argument.")
    depth = 1
    for end in range(start+1, len(text)):
        if text[end] == "{": depth += 1
        if text[end] == "}": depth -= 1
        if not depth: return text[start+1:end], end+1
    raise ValueError("Missing closing brace.")

def latex_to_text(text):
    text = text.replace("\\left","").replace("\\right","").replace("\\,","").replace("\\!","")
    text = re.sub(r"\s+", "", text)
    text = text.replace("\\cdot","*").replace("\\times","*").replace("\\div","/")
    text = text.replace("\\pi","pi").replace("\\infty","oo")
    text = text.replace("\\sin","sin").replace("\\cos","cos").replace("\\tan","tan").replace("\\ln","log").replace("\\log","log").replace("\\exp","exp")
    # A derivative operator followed by an expression, not an ordinary fraction.
    derivative = re.fullmatch(r"\\frac\{d\}\{d([xyzta])\}(.+)", text)
    if derivative:
        var, expr = derivative.groups()
        return "diff("+latex_to_text(expr)+","+var+")"
    if text.startswith("\\int"):
        tail = text[4:]
        bounds = []
        if tail.startswith("_"):
            low, end = group(tail,1)
            if tail[end:end+1] != "^":raise ValueError("Integral needs both bounds.")
            high, end = group(tail,end+1)
            bounds=[latex_to_text(low),latex_to_text(high)];tail=tail[end:]
        match = re.fullmatch(r"(.+)d([xyzta])",tail)
        if not match:raise ValueError("Write a differential, e.g. dx.")
        expr,var=match.groups()
        return "integrate("+",".join([latex_to_text(expr),var]+bounds)+")"
    if text.startswith("\\lim_"):
        bound,end=group(text,5)
        match=re.fullmatch(r"([xyzta])\\to(.+)",bound)
        if not match:raise ValueError("Write a limit such as x to 0.")
        return "limit("+latex_to_text(text[end:])+","+match.group(1)+","+latex_to_text(match.group(2))+")"
    result=[];i=0
    while i<len(text):
        if text.startswith("\\frac",i):
            a,end=group(text,i+5);b,i=group(text,end)
            result.append("(("+latex_to_text(a)+")/("+latex_to_text(b)+"))")
        elif text.startswith("\\sqrt",i):
            a,i=group(text,i+5);result.append("sqrt("+latex_to_text(a)+")")
        elif text[i]=="{":
            a,i=group(text,i);result.append("("+latex_to_text(a)+")")
        else:
            result.append(text[i]);i+=1
    result="".join(result)
    # Common LaTeX function notation without parentheses, e.g. sin x.
    result=re.sub(r"\b(sin|cos|tan|log|exp)([xyzta])\b",r"\1(\2)",result)
    if "\\" in result:raise ValueError("Unsupported notation; edit the recognized equation.")
    return result

class Parser:
    TOKEN=re.compile(r"\d+(?:\.\d+)?|\.\d+|integrate|diff|limit|sqrt|sin|cos|tan|log|exp|abs|pi|oo|[a-zA-Z]|[+*/^(),=-]")
    def __init__(self, text, sp):
        self.sp=sp
        text=re.sub(r"\s+","",text).replace("**","^").replace("×","*").replace("÷","/").replace("−","-")
        self.tokens=self.TOKEN.findall(text)
        if "".join(self.tokens)!=text or not self.tokens or len(self.tokens)>150:
            raise ValueError("Use arithmetic, variables, parentheses, or supported math functions.")
        self.i=0
        self.functions={"sqrt":sp.sqrt,"sin":sp.sin,"cos":sp.cos,"tan":sp.tan,
                        "log":sp.log,"exp":sp.exp,"abs":sp.Abs}
        self.calculus={"diff","integrate","limit"}
    def peek(self):
        return self.tokens[self.i] if self.i<len(self.tokens) else ""
    def take(self, expected=None):
        token=self.peek()
        if not token or expected is not None and token!=expected:
            raise ValueError("Incomplete expression; check brackets and operators.")
        self.i+=1;return token
    def expr(self, minimum=0):
        token=self.take()
        if token in ("+","-"):
            value=self.expr(25)
            if token=="-":value=-value
        elif token=="(":
            value=self.expr();self.take(")")
        elif token[0].isdigit() or token[0]==".":
            if len(token)>24:raise ValueError("Number too long.")
            value=self.sp.Rational(token)
        elif token in self.functions or token in self.calculus:
            self.take("(");args=[self.expr()]
            while self.peek()==",":
                self.take(",");args.append(self.expr())
                if len(args)>4:raise ValueError("Too many arguments.")
            self.take(")")
            if token in self.functions:
                if len(args)!=1:raise ValueError("Function expects one argument.")
                value=self.functions[token](args[0])
            else:
                if len(args)<2 or not isinstance(args[1],self.sp.Symbol):
                    raise ValueError("Specify the calculus variable, e.g. diff(x^2,x).")
                if token=="diff" and len(args) in (2,3):
                    if len(args)==3 and (not args[2].is_Integer or not 0<=args[2]<=8):raise ValueError("Derivative order must be 0–8.")
                    value=self.sp.diff(*args)
                elif token=="integrate" and len(args) in (2,4):
                    value=self.sp.integrate(args[0], args[1] if len(args)==2 else tuple(args[1:]))
                elif token=="limit" and len(args)==3:
                    value=self.sp.limit(*args)
                else:raise ValueError("Incorrect calculus arguments.")
        elif token in ("pi","oo","e"):
            value={"pi":self.sp.pi,"oo":self.sp.oo,"e":self.sp.E}[token]
        elif token.isalpha() and len(token)==1:
            value=self.sp.Symbol(token,real=True)
        else:raise ValueError("Unexpected mathematical token.")
        while True:
            op=self.peek();implicit=False
            if op in ("+","-"): precedence=10
            elif op in ("*","/"):precedence=20
            elif op=="^":precedence=30
            elif op and (op[0].isalnum() or op[0]=="." or op=="("):
                precedence=20;op="*";implicit=True
            else:break
            if precedence<minimum:break
            if not implicit:self.take()
            right=self.expr(precedence if op=="^" else precedence+1)
            if op=="^":
                if right.is_number and right.is_real and abs(right)>1000:raise ValueError("Exponent too large.")
                value=value**right
            elif op=="+":value+=right
            elif op=="-":value-=right
            elif op=="*":value*=right
            else:value/=right
        return value
    def parse(self):
        left=self.expr()
        if self.peek()=="=":
            self.take();right=self.expr();equation=(left,right)
        else:equation=None
        if self.peek():raise ValueError("Unexpected additional input.")
        return left,equation

def solve(text):
    import sympy as sp
    if not text.strip() or len(text)>500:raise ValueError("Enter one equation of at most 500 characters.")
    def timed_out(*_):raise TimeoutError("Calculation exceeded 25 seconds; simplify the expression.")
    old=signal.signal(signal.SIGALRM,timed_out);signal.alarm(25)
    try:
        normalized=latex_to_text(text) if "\\" in text or "{" in text else text
        value,eq=Parser(normalized,sp).parse()
        if eq:
            left,right=eq;difference=left-right
            variables=sorted(difference.free_symbols,key=str)
            if not variables:return f"{left} = {right}\n"+("True" if difference==0 else "False")
            if len(variables)!=1:raise ValueError("Enter one unknown per equation.")
            x=variables[0];solutions=sp.solveset(difference,x,domain=sp.S.Reals)
            return f"Equation: {left} = {right}\n{x} in {solutions}"
        simplified=sp.simplify(value)
        result=f"Result: {simplified}"
        if simplified.is_number and simplified.is_real and not simplified.is_Integer:
            result+=f"\nApprox: {sp.N(simplified,10)}"
        return result
    finally:
        signal.alarm(0);signal.signal(signal.SIGALRM,old)
