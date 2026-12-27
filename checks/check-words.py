"""walter.rt's word splitting against llama.cpp's, on awkward text and on our own source.   python3 check-words.py WALTER MODEL LLAMA_SERVER"""
import glob, json, os, subprocess as sp, sys, time, urllib.request
W, M, LLAMA = sys.argv[1:4]
T = ["The capital of France is", "I'm sure we'll see they've gone; DON'T WE'LL O'Brien's", "def top_users(totals, count):\n    ranked = sorted(totals.items(), key=lambda item: (-item[1], item[0]))\n\n\n    return ranked[:count]\n",
     "It cost $1,234,567.89 on 2026-12-27 at 11:54PM!!!", "naïve café über straße São Paulo ÉCOLE", "привет мир, 你好世界 こんにちは 한국어 العربية हिन्दी", "emoji 😀👍🏽 done", "  leading\n\n \t tabs\t\tand   spaces   ", "HTTPServer getHTTPResponseCode iPhone XMLHttpRequest2",
     "a/b//c\r\n\r\n--- ... \"quoted\" <tag attr='x'/>", "x", " ", "\n", "½ ² Ⅷ ٣٤٥٦", "ǅ ʰ ª"]
for f in glob.glob(os.path.dirname(os.path.abspath(__file__)) + "/../src/*.rt"): T.append(open(f, encoding="utf-8").read()[:6000])
p = sp.Popen([LLAMA, "-m", M, "--port", "50100", "-c", "256", "-np", "1", "--no-webui", "-ngl", "0", "--no-warmup"], stdout=sp.DEVNULL, stderr=sp.DEVNULL)
try:
    for _ in range(80):
        try: urllib.request.urlopen("http://127.0.0.1:50100/health", timeout=2); break
        except Exception: time.sleep(0.5)
    bad = 0
    for t in T:
        right = json.load(urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:50100/tokenize", json.dumps(dict(content=t, add_special=False)).encode(), {"Content-Type": "application/json"})))["tokens"]
        ours = list(map(int, sp.run([W, "words", M, t], capture_output=True, text=True).stdout.split()))
        if ours != right: bad += 1; print("DIFFERENT", repr(t[:60]), "\n  llama.cpp", right[:40], "\n  walter.rt", ours[:40])
    print(len(T) - bad, "of", len(T), "the same")
finally: p.terminate(); p.wait()
