#!/bin/bash
# prove.sh   has Rattle prove that the engine is memory-safe, except the functions that leave-out.py names.
# It then plants a bug in a copy, which has to be refused. Takes RATTLE_HOME, RATTLE and OUT as build.sh does, and THREADS.
# The proof reads the promises (contracts) of Rattle's library. They are made once and kept; the library's own proofs aren't run.
set -o pipefail; export LC_ALL=C; C=$(cd "$(dirname "$0")" && pwd); O=${OUT:-~/walter.rt}/proof; mkdir -p "$O"; O=$(cd "$O" && pwd); J=${THREADS:-$(nproc)}
H=${RATTLE_HOME:-~/rattle/rattle}; R=${RATTLE:-$H/build/rattle}
[ -x "$R" ] || { echo "Rattle's compiler isn't at $R: set RATTLE_HOME or RATTLE"; exit 1; }
cd "$H" || exit 1

# Rattle's logic: its folders, as Rattle's own build lists them
logic=(); folders=$(sed -En '/name = "((compiler|stated)_)?logic",/,/^\)/ s|.*"//(.*)": "(.*)",|\1 \2|p' bazel/BUILD.bazel |
  sed 's|^antt:std|antt/lib|; s|^antt:native|antt/lib/native|; s|^antt:reals|antt/lib/reals|; s|^antt:text|antt/lib/native-text|; s|^antt:|antt/port/|; s|^logic/linux/table|build/call-table|')
while read -r folder name; do logic+=(--logic "$name=$folder/src"); done <<< "$folders"
if [ ! -f "$O/logic.done" ]; then
  echo "Rattle's logic, once"; rm -rf "$O/logic" "$O/hashes"; mkdir "$O/logic"
  while read -r folder name; do
    bash bazel/hash_library.sh "$name" "$folder/src" $(find -L "$folder/src" -name '*.antt' -printf '%P\n' | sort) >> "$O/hashes" || exit 1
  done <<< "$folders"
  $R logic --crate-name logic --output "$O/logic" --threads $J --logic-hashes "$O/hashes" "${logic[@]}" > "$O/log" 2>&1 || { tail -20 "$O/log"; exit 1; }
  touch "$O/logic.done"
fi
checked=(--threads $J --logic-hashes "$O/hashes" "${logic[@]}" --checked-logic "$O/logic")

# the library's promises
below=(); names=
promises() { # crate, how deep its types nest
  local c=$1 d=$O/$1 antt=() f; names=$names${names:+,}$c
  if [ ! -f "$d/done" ]; then
    echo "the promises of $c, once"; rm -rf "$d"; mkdir "$d"
    while read -r f; do case $f in
      specs/*) antt+=(--antt "${f#specs/}=library/$c/$f");; lemmas/*) antt+=(--antt "Lemmas/${f#lemmas/}=library/$c/$f");; *) antt+=(--antt "../$f=library/$c/$f");;
    esac; done < <(cd library/$c && find -L specs lemmas proofs/Impls.antt proofs/Impls -name '*.antt' 2>/dev/null | sort)
    local crate=(--library-crates $names --crate-name $c) root=library/$c/src/lib.rt
    { $R interface "${crate[@]}" "${below[@]}" --output "$d/interface" $root &&
      $R codegen-interface "${crate[@]}" "${below[@]}" --output "$d/codegen" $root &&
      $R contracts "${crate[@]}" "${below[@]}" "${used[@]}" "${checked[@]}" --max-type-depth $2 --output "$d/contracts" "${antt[@]}" --untracked $root; } > "$O/log" 2>&1 ||
      { tail -20 "$O/log"; exit 1; }
    touch "$d/done"
  fi
  below+=(--interface "$d/interface" --codegen-interface "$d/codegen"); used+=(--contracts "$d/contracts"); }
used=(); promises core 2; promises os 1; promises access 0; promises heap 4; promises global 2; promises alloc 6; promises std 9

prove() { # folder
  $R theorem --crate-name walter "${below[@]}" "${used[@]}" "${checked[@]}" --max-type-depth 9 --output "$1/theorem" --untracked "$1/src/lib.rt" > "$1/log" 2>&1; }

rm -rf "$O/engine" "$O/planted"
python3 "$C/leave-out.py" "$C/../src" "$O/engine/src" || exit 1
prove "$O/engine" && [ -s "$O/engine/theorem" ] || { grep -A8 "^error" "$O/engine/log" | head -60; echo "NOT proven: see $O/engine/log"; exit 1; }
echo "proven: everything else is memory-safe"

# a read one past the end of a buffer
mkdir "$O/planted"; cp -r "$O/engine/src" "$O/planted/src"
sed -i 's/Ok(self.buffer\[self.at - 1\])/Ok(unsafe { *self.buffer.get_unchecked(self.at) })/' "$O/planted/src/model.rt"
grep -q get_unchecked "$O/planted/src/model.rt" || { echo "the bug wasn't planted: model.rt has changed"; exit 1; }
if prove "$O/planted"; then echo "WRONG: a planted bug was proven safe"; exit 1; fi
grep -q "^error.*" "$O/planted/log" && grep -q "model.rt" "$O/planted/log" || { tail -5 "$O/planted/log"; echo "the planted copy failed for another reason"; exit 1; }
echo "a planted bug was refused, as it should be"
