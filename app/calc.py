"""A tiny safe calculator: numbers, + - * / **, brackets and the usual functions. Nothing is ever run as code: only the pieces listed here are understood."""
import ast, math

NAMES = {"pi": math.pi, "e": math.e}
FN = dict(sqrt=math.sqrt, sin=math.sin, cos=math.cos, tan=math.tan, asin=math.asin, acos=math.acos, atan=math.atan, exp=math.exp, ln=math.log, log=math.log10, abs=abs, cbrt=lambda x: math.copysign(abs(x) ** (1 / 3), x),
          sind=lambda x: math.sin(math.radians(x)), cosd=lambda x: math.cos(math.radians(x)), tand=lambda x: math.tan(math.radians(x)), factorial=lambda n: math.factorial(int(n)) if n == int(n) and 0 <= n <= 170 else math.nan)


def compile_expr(text, var=None):
    """-> a function of the variable (or of nothing). Raises ValueError for anything that is not plain maths."""
    if len(text) > 400: raise ValueError("too long")
    try: tree = ast.parse(text.strip(), mode="eval").body
    except (SyntaxError, RecursionError): raise ValueError("not maths")
    def b(n, d=0):
        if d > 50: raise ValueError("too deep")
        if isinstance(n, ast.Constant) and type(n.value) in (int, float): v = n.value; return lambda x: v
        if isinstance(n, ast.Name):
            if n.id == var: return lambda x: x
            if n.id in NAMES: v = NAMES[n.id]; return lambda x: v
        if isinstance(n, ast.UnaryOp) and isinstance(n.op, (ast.USub, ast.UAdd)): f = b(n.operand, d + 1); return (lambda x: -f(x)) if isinstance(n.op, ast.USub) else f
        if isinstance(n, ast.BinOp):
            f, g = b(n.left, d + 1), b(n.right, d + 1); o = type(n.op)
            if o is ast.Add: return lambda x: f(x) + g(x)
            if o is ast.Sub: return lambda x: f(x) - g(x)
            if o is ast.Mult: return lambda x: f(x) * g(x)
            if o is ast.Div: return lambda x: f(x) / g(x)
            if o is ast.Pow: return lambda x: power(f(x), g(x))
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in FN and len(n.args) == 1 and not n.keywords: f, g = FN[n.func.id], b(n.args[0], d + 1); return lambda x: f(g(x))
        raise ValueError("not plain maths")
    return b(tree)


def power(a, p):
    if abs(p) > 400: raise ValueError("power too large")
    if a < 0 and p != int(p):                                              # cube roots of negative numbers are real
        q = round(1 / p) if p else 0
        if q % 2 and abs(p - 1 / q) < 1e-12: return -((-a) ** p)
        raise ValueError("not real")
    return a ** p


def value(text): return float(compile_expr(text)(None))
