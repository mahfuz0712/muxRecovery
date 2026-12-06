#!/usr/bin/env python3
"""Validate an Android boot/recovery image WITHOUT any Android tooling (pure stdlib).

Usage: validate-image.py <image> [--partition-bytes N] [--out report.md]

Checks: exists, non-empty, 'ANDROID!' magic, header version 0-2 field sanity, section sizes vs file size,
page alignment, kernel/ramdisk compression, ramdisk cpio listing (newc), presence of a recovery binary.
Prints a markdown report; exit code 1 on any hard failure.

Honesty rule: this proves the FILE is a well-formed boot image. It does NOT prove it boots on a device.
--partition-bytes must come from verified device evidence; if omitted the fit check is reported UNVERIFIED.
"""
import sys, struct, gzip, lzma, hashlib, os, argparse, io

def page_up(n, p): return (n + p - 1) // p * p

def decomp(buf):
    if buf[:2] == b'\x1f\x8b':   return 'gzip', gzip.decompress(buf)
    if buf[:6] == b'\xfd7zXZ\x00': return 'xz', lzma.decompress(buf)
    if buf[:3] == b'BZh':        import bz2; return 'bzip2', bz2.decompress(buf)
    if buf[:4] == b'\x04\x22\x4d\x18': return 'lz4-frame', None
    if buf[:2] == b']\x00':      return 'lzma-alone', lzma.decompress(buf, format=lzma.FORMAT_ALONE)
    return 'none/unknown', buf

def cpio_list(data):
    off, out = 0, []
    while off + 110 <= len(data) and data[off:off+6] in (b'070701', b'070702'):
        f = [int(data[off+6+8*i:off+14+8*i], 16) for i in range(13)]
        fsize, nsize = f[6], f[11]
        name = data[off+110:off+110+nsize-1].decode('utf-8', 'replace')
        off = page_up(off + 110 + nsize, 4)
        out.append((name, fsize, f[1])); off = page_up(off + fsize, 4)
        if name == 'TRAILER!!!': break
    return out

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('image'); ap.add_argument('--partition-bytes', type=int)
    ap.add_argument('--out'); a = ap.parse_args()
    L, fail = [], []
    def ok(c, m):
        L.append(f"- {'PASS' if c else 'FAIL'}: {m}")
        if not c: fail.append(m)
    p = a.image
    ok(os.path.isfile(p), 'image file exists')
    if not os.path.isfile(p): print('\n'.join(L)); sys.exit(1)
    d = open(p, 'rb').read(); n = len(d)
    ok(n > 0, f'image is non-empty ({n} bytes)')
    ok(d[:8] == b'ANDROID!', 'boot magic ANDROID! at offset 0')
    if d[:8] != b'ANDROID!': print('\n'.join(L)); sys.exit(1)
    ksz, kaddr, rsz, raddr, s2sz, s2addr, tags, page, hv, osv = struct.unpack_from('<10I', d, 8)
    name = d[48:64].split(b'\0')[0].decode('ascii', 'replace'); cmd = d[64:576].split(b'\0')[0].decode('ascii', 'replace')
    extra = d[608:1632].split(b'\0')[0].decode('ascii', 'replace')
    sha = hashlib.sha256(d).hexdigest()
    ok(hv in (0, 1, 2), f'header_version={hv} (v0-v2 expected for this device; v3+ would not fit the A-only msm8937 layout)')
    ok(page in (2048, 4096, 16384), f'page_size={page}')
    hdr = page
    kpos = hdr; rpos = kpos + page_up(ksz, page); s2pos = rpos + page_up(rsz, page)
    end = s2pos + page_up(s2sz, page)
    if hv == 1: rec_dtbo_size = struct.unpack_from('<I', d, 1632)[0]; end += page_up(rec_dtbo_size, page)
    if hv == 2:
        rec_dtbo_size = struct.unpack_from('<I', d, 1632)[0]; dtb_size = struct.unpack_from('<I', d, 1648)[0]
        end += page_up(rec_dtbo_size, page) + page_up(dtb_size, page)
    ok(ksz > 0 and rsz > 0, f'kernel_size={ksz}, ramdisk_size={rsz}')
    ok(end <= n, f'declared sections end at {end}, file is {n} bytes')
    kc, kdata = decomp(d[kpos:kpos+ksz]) if d[kpos:kpos+2] == b'\x1f\x8b' else ('raw/gzip-appended-dtb? ', None)
    rc, rdata = decomp(d[rpos:rpos+rsz])
    L2 = []
    if rdata:
        ents = cpio_list(rdata); names = [e[0] for e in ents]
        ok(len(ents) > 10, f'ramdisk is a readable newc cpio ({rc}) with {len(ents)} entries')
        ok('init' in names or 'system/bin/init' in names or 'sbin/init' in names or 'system/etc/init' in ' '.join(names), 'ramdisk contains init')
        rec = [x for x in names if x.endswith('/recovery') or x == 'sbin/recovery' or x.endswith('bin/recovery')]
        ok(bool(rec), f'recovery binary present in ramdisk: {rec[:3]}')
        big = sorted(ents, key=lambda e: -e[1])[:12]
        L2 = ['', '### Largest ramdisk files (uncompressed)', '', '| bytes | path |', '|---|---|'] + [f'| {s} | `{nm}` |' for nm, s, _ in big]
        ok(True, f'ramdisk uncompressed size: {len(rdata)} bytes')
    else:
        ok(rc != 'none/unknown', f'ramdisk compression {rc} (could not list contents here)')
    mb, mib = n / 1e6, n / 1048576
    L3 = ['', '### Size', '', f'- bytes: **{n}**', f'- MB (decimal): **{mb:.2f}**', f'- MiB (binary): **{mib:.2f}**',
          f'- project optimisation target 65 MB = 65,000,000 B -> {"within" if n <= 65_000_000 else "OVER"} target (target only, not a partition limit)']
    if a.partition_bytes: L3.append(f'- verified partition size {a.partition_bytes} B -> {"fits" if n <= a.partition_bytes else "DOES NOT FIT"}')
    else: L3.append('- recovery partition capacity: **UNVERIFIED** (no device evidence supplied); device-tree declaration (0x04000000 = 67,108,864 B) is not proof')
    head = ['# Image validation', '', f'- file: `{os.path.basename(p)}`', f'- sha256: `{sha}`', f'- header_version: {hv}, page_size: {page}, board name: `{name}`',
            f'- kernel: {ksz} B ({kc}), load {kaddr:#x}; ramdisk: {rsz} B ({rc}), load {raddr:#x}; second: {s2sz} B; tags {tags:#x}',
            f'- cmdline: `{cmd}{extra}`', '', '### Checks', '']
    rep = '\n'.join(head + L + L2 + L3 + ['', '> File-format validation only. This does **not** prove the image boots on a TB-X505X.'])
    print(rep)
    if a.out: open(a.out, 'w').write(rep + '\n')
    sys.exit(1 if fail else 0)
main()
