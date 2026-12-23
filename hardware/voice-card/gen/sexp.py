"""Small s-expression reader and writer for KiCad files."""
import re

TOK = re.compile(r'"(?:[^"\\]|\\.)*"|[()]|[^\s()"]+')


def parse(text):
    stack = [[]]
    for t in TOK.findall(text):
        if t == "(":
            stack.append([])
        elif t == ")":
            x = stack.pop()
            stack[-1].append(x)
        else:
            stack[-1].append(t)
    return stack[0][0]


def dump(x, ind=0):
    if isinstance(x, str):
        return x
    if all(isinstance(i, str) for i in x):
        return "(" + " ".join(x) + ")"
    out, pad = "(", "\n" + "\t" * (ind + 1)
    for i, e in enumerate(x):
        if isinstance(e, str):
            out += (" " if i else "") + e
        else:
            out += pad + dump(e, ind + 1)
    return out + "\n" + "\t" * ind + ")"


def q(s):
    return '"' + str(s).replace("\\", "\\\\").replace('"', '\\"') + '"'


def kids(x, name):
    return [e for e in x if isinstance(e, list) and e and e[0] == name]
