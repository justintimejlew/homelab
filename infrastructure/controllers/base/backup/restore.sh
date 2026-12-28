#!/bin/sh
# Restores the latest backup into the app volumes on this node.
# Scale the apps to 0 first. Current contents are moved aside, not deleted.
set -eu
for v in $VOLUMES; do
  set -- /volumes/pvc-*_"$v"
  if [ "$#" -ne 1 ] || [ ! -d "$1" ]; then
    echo "$v: expected 1 folder on this node, nothing was changed" >&2
    exit 1
  fi
done

restic restore latest --host homelab --tag apps --target /scratch

for v in $VOLUMES; do
  set -- /scratch/volumes/pvc-*_"$v"
  if [ "$#" -ne 1 ] || [ ! -d "$1" ]; then
    echo "$v: not in the backup, nothing was changed" >&2
    exit 1
  fi
done

stamp=$(date +%Y%m%d%H%M%S)
for v in $VOLUMES; do
  set -- /volumes/pvc-*_"$v"
  dst=$1
  set -- /scratch/volumes/pvc-*_"$v"
  src=$1
  old=/volumes/pre-restore-$stamp/$v
  mkdir -p "$old"
  find "$dst" -mindepth 1 -maxdepth 1 -exec mv {} "$old/" \;
  cp -a "$src/." "$dst/"
  if [ -d "/scratch/staging/databases/$v" ]; then
    cp -a "/scratch/staging/databases/$v/." "$dst/"
  fi
  echo "restored $v"
done
