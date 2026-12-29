"""Do requests become the words that the model's own chat template gives? Asked of llama.cpp.   python3 check-chat.py WALTER MODEL LLAMA_SERVER"""
import json, os, re, subprocess as sp, sys, tempfile, time, urllib.request
W, M, LLAMA = sys.argv[1:4]
URL = "http://127.0.0.1:50101"
def ask(path, body): return json.load(urllib.request.urlopen(urllib.request.Request(URL + path, json.dumps(body).encode(), {"Content-Type": "application/json"}), timeout=60))
weather = {"type": "function", "function": {"name": "get_weather", "description": "The weather \"now\" in a place – even <here>.\nAsk nicely.", "parameters": {
    "type": "object", "properties": {"city": {"type": "string", "description": "Where"}, "days": {"type": "integer", "default": 1.0}, "parts": {"type": "array", "items": {"type": "string"}}}, "required": ["city"]}}}
closed = {"type": "function", "function": {"name": "stop", "description": "Stops", "parameters": {"type": "object", "properties": {"now": {"type": "boolean"}}, "additionalProperties": False}}}
def call(id, name, arguments): return {"id": id, "type": "function", "function": {"name": name, "arguments": json.dumps(arguments, ensure_ascii=False)}}
used = [{"role": "system", "content": "Be brief."}, {"role": "user", "content": "Weather in Zürich & Bern?"},
    {"role": "assistant", "content": "I'll look.", "tool_calls": [call("a1", "get_weather", {"city": "Zürich", "days": 2, "parts": ["am", "pm"]}), call("a2", "get_weather", {"city": "Bern <old>", "days": None})]},
    {"role": "tool", "tool_call_id": "a1", "content": "{\"sky\": \"clear\"}"}, {"role": "tool", "tool_call_id": "a2", "content": "rain\n"},
    {"role": "assistant", "content": "Clear, and rain."}, {"role": "user", "content": "Thanks\n\n  <|eot|> 😀"}]
CASES = {
    "one question": {"messages": [{"role": "user", "content": "Hi"}]},
    "instructions": {"messages": [{"role": "system", "content": "Reasoning effort is yours.\nBe brief. "}, {"role": "user", "content": "Hi"}]},
    "instructions in two parts": {"messages": [{"role": "system", "content": "Be brief."}, {"role": "system", "content": "It is Monday."}, {"role": "user", "content": "Hi"}], "tools": [weather]},
    "own strength": {"messages": [{"role": "system", "content": "Reasoning effort: 100"}, {"role": "user", "content": "Hi"}]},
    "in parts": {"messages": [{"role": "user", "content": [{"type": "text", "text": "One. "}, {"type": "text", "text": "Two."}]}]},
    "a tool": {"messages": [{"role": "user", "content": "Weather?"}], "tools": [weather]},
    "two tools, used": {"messages": used, "tools": [weather, closed]},
    "a call alone": {"messages": used[:2] + [{"role": "assistant", "content": None, "tool_calls": [call("a1", "stop", {"now": True})]}, {"role": "tool", "tool_call_id": "a1", "content": "ok"}], "tools": [closed]},
    "a thought": {"messages": [{"role": "user", "content": "2+2"}, {"role": "assistant", "reasoning_content": "Easy.", "content": "4"}, {"role": "user", "content": "+1"}]},
}
server = sp.Popen([LLAMA, "-m", M, "--host", "127.0.0.1", "--port", "50101", "-c", "512", "-np", "1", "-ngl", "0", "--jinja", "--no-webui", "--no-warmup"], stdout=sp.DEVNULL, stderr=sp.DEVNULL)
try:
    for _ in range(100):
        try: urllib.request.urlopen(URL + "/health", timeout=2); break
        except OSError: time.sleep(1)
    good = 0
    for name, case in CASES.items():
        case = {"reasoning_effort": "low", **case}
        text = ask("/apply-template", {**case, "chat_template_kwargs": {"reasoning_effort": "low"}})["prompt"]
        # We leave out the date, which would make the saved reading of the instructions useless every midnight.
        text = re.sub(r"Current date: \S+\.\n\n", "", text, count=1)
        right = ask("/tokenize", {"content": text, "parse_special": True, "add_special": True})["tokens"]
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f: json.dump(case, f, ensure_ascii=name != "a tool")
        out = sp.run([W, "render", M, "low", f.name], capture_output=True, text=True).stdout; os.unlink(f.name)
        try: ours = [int(n) for n in out.split()]
        except ValueError: ours = []
        good += ours == right
        if ours != right:
            i = next((i for i, (a, b) in enumerate(zip(ours, right)) if a != b), min(len(ours), len(right)))
            show = lambda words: repr(ask("/detokenize", {"tokens": words[max(0, i - 12):i + 12]})["content"])
            print("DIFFERENT:", name, len(ours), len(right), "at", i, "\n  ours ", show(ours) if ours else out[:200], "\n  right", show(right))
    print(good, "of", len(CASES), "the same")
finally: server.kill()
