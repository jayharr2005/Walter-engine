"""leave-out.py FROM TO: copies the source, but any function whose body has `unsafe` only stops there. Prints which."""
import pathlib
import re
import sys

source, target = map(pathlib.Path, sys.argv[1:])
target.mkdir(parents=True, exist_ok=True)


def closing(text, at):
    """The place of the brace that closes the one at `at`, skipping comments, strings and characters."""
    depth = 0
    while True:
        if text.startswith("//", at):
            at = text.index("\n", at)
        elif text[at] == '"':
            at += 1
            while text[at] != '"':
                at += 2 if text[at] == "\\" else 1
        elif text[at] == "'" and (m := re.match(r"'(\\.[^']*|[^'\\])'", text[at:])):
            at += m.end() - 1
        elif text[at] == "{":
            depth += 1
        elif text[at] == "}":
            depth -= 1
            if depth == 0:
                return at
        at += 1


lines = left = 0
for file in sorted(source.glob("*.rt")):
    text = file.read_text(encoding="utf-8")
    lines += text.count("\n")
    at, out = 0, []
    while m := re.compile(r"\bfn (\w+)").search(text, at):
        start, end = text.find("{", m.end()), text.find(";", m.end())
        # a declaration has no body; an array type in a signature may hold a `;`
        if start < 0 or (0 <= end < start and "[" not in text[m.end():end]):
            at = m.end()
            continue
        stop = closing(text, start)
        body = text[start:stop + 1]
        at = start + 1
        if "unsafe" in body:
            text = text[:start] + '{ panic!("left out") }' + text[stop + 1:]
            out.append(m[1])
            left += body.count("\n") + 1
    if out:
        print(f"not proven in {file.name}: {', '.join(out)}")
    (target / ("lib.rt" if file.name == "main.rt" else file.name)).write_text(text, encoding="utf-8", newline="\n")
print(f"not proven: {left} of {lines} lines, and the declarations of outside functions")
