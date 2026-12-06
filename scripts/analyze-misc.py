#!/usr/bin/env python3
"""Describe the contents of a 'misc' partition image against the AOSP misc layout. Read-only, stdlib only.

AOSP layout (bootable/recovery/bootloader_message/bootloader_message.h):
  0 - 2K    struct bootloader_message {command[32], status[32], recovery[768], stage[32], reserved[1184]}
  2K - 16K  vendor bootloader space
  16K - 32K wipe_package (uncrypt/recovery, A/B)
  32K - 64K system space (misc AOSP features)
Usage: analyze-misc.py <misc.img>
"""
import sys, hashlib
d = open(sys.argv[1], 'rb').read()
s = lambda b: b.split(b'\0')[0].decode('ascii', 'replace')
print(f"file: {sys.argv[1]}\nsize: {len(d)} bytes ({len(d)/1048576:.3f} MiB)\nsha256: {hashlib.sha256(d).hexdigest()}\n")
print("bootloader_message @0:")
for name, off, n in [("command", 0, 32), ("status", 32, 32), ("recovery", 64, 768), ("stage", 832, 32)]:
    print(f"  {name:9s} = {s(d[off:off+n])!r}  (non-zero bytes: {sum(1 for b in d[off:off+n] if b)})")
print(f"  reserved  non-zero bytes: {sum(1 for b in d[864:2048] if b)}")
regions = [("bootloader_message", 0, 2048), ("vendor space", 2048, 16384), ("wipe_package", 16384, 32768), ("system space", 32768, 65536), (">64K", 65536, len(d))]
print("\nnon-zero bytes per AOSP region:")
for n, a, b in regions: print(f"  {n:20s} [{a:#07x}-{b:#07x})  {sum(1 for x in d[a:b] if x):5d}")
nz = [i for i, b in enumerate(d) if b]; runs = []; st = prev = None
for i in nz:
    if st is None: st = i
    elif i - prev > 64: runs.append((st, prev)); st = i
    prev = i
if st is not None: runs.append((st, prev))
print("\nnon-zero runs (gaps >64 B merged):")
for a, b in runs: print(f"  {a:#07x}-{b:#07x} ({b-a+1} B): {d[a:b+1][:96]!r}")
