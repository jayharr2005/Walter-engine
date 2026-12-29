#!/bin/bash
# build.sh   makes the program `walter`, without running the proofs (checks/prove.sh does). Rattle's library is built once and kept.
# RATTLE_HOME is the `rattle` folder of Rattle's source, RATTLE the compiler, OUT where everything that is made goes.
export LC_ALL=C; S=$(cd "$(dirname "$0")" && pwd); O=${OUT:-~/walter.rt}; mkdir -p $O/lib
H=${RATTLE_HOME:-~/rattle/rattle}; R=${RATTLE:-$H/build/rattle}
[ -x "$R" ] || { echo "Rattle's compiler isn't at $R: set RATTLE_HOME or RATTLE"; exit 1; }
cd "$H"; LIB=core,os,access,heap,global,alloc,std; order="core os access global heap alloc std"
make() { # crate, root, crates below...
  local c=$1 root=$2 i=() x=(); shift 2
  for d in "$@"; do i+=(--interface $O/lib/$d.rti --codegen-interface $O/lib/$d.rtc); x+=($O/lib/$d.rtg); done
  $R interface --library-crates $LIB --crate-name $c "${i[@]}" --output $O/lib/$c.rti --codegen-output $O/lib/$c.rtc $root &&
  $R bodies --library-crates $LIB --crate-name $c "${i[@]}" --output $O/lib/$c.rtb --export-output $O/lib/$c.rtg $root &&
  $R object -O3 --library-crates $LIB --crate-name $c --threads 6 --output $O/lib/$c.rts $O/lib/$c.rtb "${x[@]}"; }
below=()
for c in $order; do [ -f $O/lib/$c.rts ] || make $c library/$c/src/lib.rt "${below[@]}" || { echo "failed at $c"; exit 1; }; below+=($c); done
make walter $S/src/main.rt "${below[@]}" || exit 1
objects=(); for c in "${below[@]}" walter; do objects+=($O/lib/$c.rts); done
$R imports --library-crates $LIB --crate-name walter --output $O/imports.o "${objects[@]}" &&
gcc $O/imports.o -l:libvulkan.so.1 -o $O/image &&
$R link --unproved --library-crates $LIB --crate-name walter --foreign-stack 1048576 --output $O/walter --image $O/image "${objects[@]}" && ls -l $O/walter
