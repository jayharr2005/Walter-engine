#!/bin/bash
# compare.sh MODEL LAYERS COUNT WORD...   the same words on the processor and on the graphics chip. The scores should agree.
W=${WALTER:-~/walter.rt/walter}; M=$1; L=$2; N=$3; shift 3
$W next $M processor $L $N "$@" > /tmp/on-processor.txt; $W next $M graphics $L $N "$@" > /tmp/on-graphics.txt
grep -vE "^  " /tmp/on-graphics.txt | head -12; paste <(grep "^  " /tmp/on-processor.txt) <(grep "^  " /tmp/on-graphics.txt) | head -${ROWS:-15}
