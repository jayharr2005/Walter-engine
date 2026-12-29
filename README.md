# Walter-engine

A local AI inference engine, `walter.rt` for short: it runs a large language model on your own computer. It is written entirely in [Rattle](https://github.com/anthropics/rattle). It does the math on the graphics chip through Vulkan, and it writes the graphics programs itself.

It runs one model so far: Muse Glimmer 1.5 30B, as a 4-bit (Q4_K) GGUF file, with Meta's helper model for guessing ahead. It doesn't download models.

**This is an experiment.** It has been tried on one AMD integrated graphics chip. Rattle's proofs cover memory safety for about 94% of the code; the parts that talk to the graphics driver and map the model file are not proven. See [Proofs](#proofs).

## What you need to run it

- Linux on x86-64
- A graphics chip with a Vulkan driver that offers 16-bit math (`shaderFloat16`), and `libvulkan.so.1`
- About 17 GB of memory that the graphics chip can use, for the model and the helper
- The model's GGUF file, and the helper's if you want guessing

## What you need to program in Rattle

Rattle looks a lot like Rust, so knowing some Rust helps. There is no ready-made download: you build the compiler from its source.

| | To build the Rattle compiler, once | To build walter.rt after that |
|---|---|---|
| System | x86-64 Linux with AVX2 (on Windows, WSL 2 with Ubuntu 24.04 works) | the same |
| Memory | 32 GB | 16 GB is enough |
| Disk | about 10 GB | very little |
| Tools | gcc, [rustup](https://rustup.rs), Bash 4.4 or later, GNU command line tools | gcc, Bash, `libvulkan1` |
| Time | four to six hours on 12 cores | seconds, after Rattle's library is built the first time |

1. Get Rattle. This project was built with commit `3237c1496`:
   ```sh
   git clone https://github.com/anthropics/rattle.git ~/rattle
   ```
2. Build its compiler. It can be silent for an hour, which is normal:
   ```sh
   cd ~/rattle/antt && rustup target add x86_64-unknown-linux-musl
   cd ~/rattle/rattle && ./bootstrap.sh
   ```
3. Read [Rattle's guide](https://github.com/anthropics/rattle/blob/main/rattle/docs/GUIDE.md). [Bazelisk](https://bazel.build/install/bazelisk) is needed only for Rattle's own tests, not for walter.rt.

## Build

```sh
./build.sh
```

This makes `~/walter.rt/walter`. Set `RATTLE_HOME` if Rattle's `rattle` folder isn't at `~/rattle/rattle`, and `OUT` to put the result somewhere else.

## Use

```sh
walter places                      # the graphics chips it can use
walter info MODEL                  # what is in a model file
walter ask MODEL HELPER INSTRUCTIONS EFFORT AHEAD LEVEL MOST QUESTION
walter serve MODEL HELPER ADDRESS EFFORT AHEAD LEVEL ROOM FOLDER
```

For example:

```sh
walter ask glimmer.gguf helper.gguf - low 7 0.3 400 "Why is the sky blue?"
```

- `QUESTION`: a question, or `-` to stay running and answer each line you type. `/new` starts a new talk.
- `HELPER`: the helper's file, or `-` for none.
- `INSTRUCTIONS`: a text file that the model should always know, or `-`. What it took in is saved beside that file as `.mind`, so later questions start right away. A `.mind` file holds your instructions, so treat it as private.
- `EFFORT`: `low`, `medium`, `high` or `xhigh`.
- `AHEAD`: how many words to guess at most, 0 to 15.
- `LEVEL`: stop guessing once the chance that the guesses are right falls below this.
- `MOST`: the longest answer, in words.

### As a server

`walter serve` stays running and answers requests in the common "chat completions" form (`/v1/chat/completions` and `/v1/models`), so programs that can use such a server can use this one. It streams, shows the model's thinking as `reasoning_content`, and calls tools.

```sh
mkdir -m 700 saved
walter serve glimmer.gguf helper.gguf 127.0.0.1:8080 low 7 0.3 65536 saved
```

- `ROOM`: the most words in one talk, instructions included.
- `FOLDER`: where it keeps what it took in from the last four long instructions, about 150 MB for each 1,000 words. Treat it as private.
- It answers one request at a time; others wait their turn.
- With `WALTER_PAUSE=10`, a streamed answer to a request with tools doesn't end when it reaches its `max_tokens`. It waits up to 10 minutes, and `reasoning_content` gets a line like `[[paused 3 4096]]`: the pause's number and how many words were written so far. Post `{"pause": 3}` to `/v1/pause` to let it go on from the same word with as many again, or `{"pause": 3, "answer_now": true}` to have it stop thinking and answer.
- Without a key it only accepts callers on the same computer. To let others in, put a long random key in a file and name the file in `WALTER_KEY_FILE`. Callers send it as a bearer token. The connection isn't encrypted, so keep it on a network you trust.

## Checks

In `checks/`:

- `compare.sh`: the simple version on the processor against the graphics chip. The scores should agree to about two decimals.
- `check-words.py`, `check-chat.py` and `yardstick.sh`: word splitting, the layout of a talk with tools, and next words against llama.cpp. These need `llama-server`.
- `check-tables.py` and `make-test-model.py`: the file reader and one table's math.

## Proofs

```sh
checks/prove.sh
```

This has Rattle prove that the engine can't misuse memory. It takes the same settings as `build.sh`. The first run takes about three minutes on 12 threads, 3 GB of memory and 2 GB of disk; later runs are quicker.

- **Not proven:** 18 functions that use `unsafe`, in `graphics.rt` and `model.rt`, and the declarations of outside functions. The proof assumes that these behave. The script lists them.
- **Not shown:** that answers are right, or that the program never stops with an error or runs forever. The checks above are for the answers.
- It relies on what Rattle's library promises. The script checks those promises, but doesn't run the library's own proofs again.
- At the end it plants a bug in a copy, to see that the proof refuses it.

`build.sh` doesn't run the proofs, so run this after changing the code.

## Speed

Words per second (model tokens), single runs on an AMD integrated graphics chip with shared memory:

| | Read | Write new code | Edit code |
|---|---|---|---|
| No guessing, 32-bit math | 12 | 2.97 | 2.96 |
| Helper, up to 7 ahead, level 0.3 | 21 | 7.75 | 9.68 |

Guessing doesn't change the answer: a guess is kept only when the model would have picked the same word.

## The ideas behind it

Walter-engine is by Jay Harrison, co-authored by Claude Opus 5.6. These choices shaped it:

- **Group the words.** Every word uses all of the model's numbers, so several words share one trip through memory.
- **Drop what scores too low.** Guessing stops as soon as the guesses are unlikely to be right, instead of always going the full length.
- **Read once, keep it.** What the model took in from long instructions is saved, and later questions start from there.
- **Write all of it in Rattle**, and let the work be pointed at whichever chip should do it.

Other engines have their own forms of guessing ahead and of saving what was read. This is how it is done here, measured on one computer.

## Not there yet

- `ask` always picks the likeliest word. The server varies its words as the model's makers suggest, unless a request says otherwise.
- It reads only text, no pictures.
- The server ignores `stop` and the penalty settings.

## License and credit

[MIT](LICENSE): free to use, change and share, with no warranty. Rattle and the models have their own licenses.

No [llama.cpp](https://github.com/ggml-org/llama.cpp) code is used here. Its source was a reference for how the model works, and it was used to check the answers.
