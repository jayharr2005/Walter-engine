#!/bin/bash
# LLAMA=.../llama-server yardstick.sh MODEL TEXT COUNT   what llama.cpp says comes next, with its scores, to check walter.rt against. Needs nothing from it otherwise.
M=$1; shift
"${LLAMA:-llama-server}" -m "$M" --host 127.0.0.1 --port 50100 -t 6 -c 4096 -np 1 --no-webui -ngl 0 > /tmp/yardstick.log 2>&1 & P=$!; trap "kill $P" EXIT
for i in $(seq 90); do curl -sf 127.0.0.1:50100/health > /dev/null && break; kill -0 $P || { tail -5 /tmp/yardstick.log; exit 1; }; sleep 1; done
python3 - "$1" "${2:-4}" <<'P'
import json, sys, urllib.request
def ask(path, **body): return json.load(urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:50100" + path, json.dumps(body).encode(), {"Content-Type": "application/json"}), timeout=600))
words = ask("/tokenize", content=sys.argv[1], add_special=True, parse_special=True)["tokens"]
print("words", *words)
d = ask("/completion", prompt=words, n_predict=int(sys.argv[2]), temperature=0, n_probs=5, cache_prompt=False, post_sampling_probs=False)
for c in d["completion_probabilities"]: print(repr(c["token"]), " ".join("%d:%.4f" % (t["id"], t["logprob"]) for t in c["top_logprobs"]))
print(json.dumps(d["timings"]))
P
