#!/usr/bin/env python3
"""Structural validator for Android boot/recovery images (pure standard library, never executes the image).

Usage: validate-image.py <image> [--partition-bytes N] [--out report.md] [--json report.json]

What it checks (STRUCTURE ONLY):
  * file exists / non-empty / not truncated
  * 'ANDROID!' magic and header layout (v0-v2 fully, v3/v4 header fields; 'VNDRBOOT' recognised but not parsed)
  * section sizes are consistent with the file size and page alignment
  * kernel and ramdisk formats are identified by SIGNATURE, never assumed:
      gzip, xz, lzma-alone, bzip2, lz4-frame, lz4-legacy, zstd, raw arm64 'Image', FDT/DTB, ELF, unknown
  * appended DTB(s) after / inside the kernel blob are located and bounds-checked
  * the ramdisk is decompressed (stdlib, or the `lz4`/`zstd` CLI when present) and its newc-cpio listing is read
  * size is reported in bytes, MB (decimal) and MiB (binary)

What it does NOT prove: that the image boots, that the kernel matches the device, or that partition capacity is
sufficient on real hardware. Partition fit is reported UNVERIFIED unless --partition-bytes (from device evidence) is given.

Exit codes: 0 = structurally valid, 1 = structural failure (malformed/truncated/unrecognised), 2 = unreadable input,
3 = internal validator error (a partial report is still printed). Unsupported-but-recognised formats are reported as
INFO/WARN and never crash the validator; they do not by themselves fail the structure check.
"""
import argparse, bz2, gzip, hashlib, json, lzma, os, shutil, struct, subprocess, sys, zlib

MAX_DECOMP = 512 * 1024 * 1024        # decompression-bomb guard
FDT_MAGIC = b"\xd0\x0d\xfe\xed"

SIGNATURES = [  # (name, magic bytes, offset)
    ("gzip", b"\x1f\x8b\x08", 0),
    ("xz", b"\xfd7zXZ\x00", 0),
    ("bzip2", b"BZh", 0),
    ("lz4-frame", b"\x04\x22\x4d\x18", 0),
    ("lz4-legacy", b"\x02\x21\x4c\x18", 0),
    ("zstd", b"\x28\xb5\x2f\xfd", 0),
    ("fdt/dtb", FDT_MAGIC, 0),
    ("elf", b"\x7fELF", 0),
    ("arm64-Image", b"ARM\x64", 56),
    ("cpio-newc", b"070701", 0),
]


def page_up(n, p):
    return (n + p - 1) // p * p


def sniff(buf):
    """Identify a blob by signature. lzma-alone has a weak signature, so it is only used as a last resort."""
    for name, magic, off in SIGNATURES:
        if buf[off:off + len(magic)] == magic:
            return name
    if len(buf) > 13 and buf[0] == 0x5D and buf[1:3] == b"\x00\x00":
        return "lzma-alone?"
    return "unknown"


class Report:
    def __init__(self):
        self.lines, self.fails, self.warns, self.data = [], [], [], {}

    def ok(self, cond, msg):
        self.lines.append(f"- {'PASS' if cond else 'FAIL'}: {msg}")
        if not cond:
            self.fails.append(msg)
        return cond

    def info(self, msg):
        self.lines.append(f"- INFO: {msg}")

    def warn(self, msg):
        self.lines.append(f"- WARN: {msg}")
        self.warns.append(msg)


def decompress(buf, kind, limit=MAX_DECOMP):
    """Return (data|None, trailing_bytes, note). Never raises."""
    try:
        if kind == "gzip":
            d = zlib.decompressobj(wbits=31)
            out = d.decompress(buf, limit)
            if d.unconsumed_tail:
                return None, 0, f"output exceeds {limit} bytes (guard)"
            if not d.eof:
                return None, 0, "gzip stream is truncated or corrupt (no end-of-stream marker)"
            return out, len(d.unused_data), "stdlib zlib"
        if kind == "xz":
            d = lzma.LZMADecompressor(format=lzma.FORMAT_XZ)
            out = d.decompress(buf, max_length=limit)
            if not d.eof:
                return None, 0, "xz stream is truncated, corrupt or exceeds the size guard"
            return out, len(d.unused_data), "stdlib lzma"
        if kind == "lzma-alone?":
            d = lzma.LZMADecompressor(format=lzma.FORMAT_ALONE)
            out = d.decompress(buf, max_length=limit)
            return out, len(getattr(d, "unused_data", b"")), "stdlib lzma"
        if kind == "bzip2":
            d = bz2.BZ2Decompressor()
            out = d.decompress(buf, max_length=limit)
            if not d.eof:
                return None, 0, "bzip2 stream is truncated, corrupt or exceeds the size guard"
            return out, len(d.unused_data), "stdlib bz2"
        if kind in ("lz4-frame", "lz4-legacy", "zstd"):
            exe = shutil.which("lz4" if kind.startswith("lz4") else "zstd")
            if not exe:
                return None, 0, f"no `{'lz4' if kind.startswith('lz4') else 'zstd'}` CLI available; contents not listed"
            p = subprocess.run([exe, "-dc"], input=buf, capture_output=True, timeout=300)
            if p.returncode != 0 and not p.stdout:
                return None, 0, f"{exe} failed: {p.stderr.decode('utf-8', 'replace').strip()[:160]}"
            note = f"{exe} CLI" + (" (stderr: trailing data/warning ignored)" if p.returncode else "")
            return p.stdout[:limit], 0, note
    except Exception as e:  # truncated/corrupt streams land here
        return None, 0, f"{kind} decode error: {type(e).__name__}: {e}"
    return None, 0, "not a compressed format"


def cpio_list(data, max_entries=500000):
    """Parse newc cpio. Returns (entries, error|None)."""
    off, out = 0, []
    try:
        while off + 110 <= len(data) and len(out) < max_entries:
            if data[off:off + 6] not in (b"070701", b"070702"):
                return out, f"bad cpio magic at offset {off}" if not out else None
            f = [int(data[off + 6 + 8 * i: off + 14 + 8 * i], 16) for i in range(13)]
            fsize, nsize = f[6], f[11]
            name = data[off + 110: off + 110 + nsize - 1].decode("utf-8", "replace")
            off = page_up(off + 110 + nsize, 4)
            out.append((name, fsize, f[1]))
            off = page_up(off + fsize, 4)
            if name == "TRAILER!!!":
                return out, None
        return out, None if out else "no cpio entries"
    except Exception as e:
        return out, f"cpio parse error: {e}"


def find_all(buf, magic, limit=64):
    res, i = [], 0
    while len(res) < limit:
        i = buf.find(magic, i)
        if i < 0:
            break
        res.append(i)
        i += 1
    return res


def fdt_info(buf, off):
    """Bounds-check a flattened device tree header at buf[off:]. Returns (totalsize, ok, note)."""
    if off + 40 > len(buf):
        return 0, False, "header truncated"
    magic, total, off_struct, off_strings = struct.unpack_from(">IIII", buf, off)
    ver, last = struct.unpack_from(">II", buf, off + 20)
    ok = magic == 0xD00DFEED and 40 <= total <= len(buf) - off and off_struct < total and off_strings < total and 1 <= last <= ver
    return total, ok, (f"totalsize={total}, version={ver}" if ok else f"inconsistent FDT header (totalsize={total}, version={ver}, available={len(buf) - off})")


def analyse_kernel(R, kbuf):
    kind = sniff(kbuf)
    R.data["kernel_format"] = kind
    R.info(f"kernel section: {len(kbuf)} bytes, format by signature = **{kind}**, first bytes `{kbuf[:8].hex(' ')}`")
    if kind == "unknown":
        R.warn("kernel signature not recognised; structure of the kernel blob is not validated (this is not proof it is invalid)")
    if kind == "arm64-Image":
        try:
            text_off, img_size, flags = struct.unpack_from("<QQQ", kbuf, 8)
            R.info(f"raw arm64 Image header: text_offset={text_off:#x}, image_size={img_size}, flags={flags:#x}")
            R.ok(img_size <= len(kbuf) + (1 << 20), "arm64 Image header image_size is consistent with the section size")
        except Exception as e:
            R.warn(f"arm64 Image header unreadable: {e}")
    if kind in ("gzip", "xz", "lzma-alone?", "bzip2", "lz4-frame", "lz4-legacy", "zstd"):
        out, trailing, note = decompress(kbuf, kind)
        if out is None:
            R.warn(f"kernel ({kind}) not decompressed: {note}")
        else:
            inner = sniff(out)
            R.info(f"kernel decompresses ({note}) to {len(out)} bytes, inner format = {inner}; {trailing} byte(s) after the compressed stream")
            R.data["kernel_inner"] = inner
            R.ok(inner in ("arm64-Image", "elf", "unknown", "fdt/dtb"), f"decompressed kernel looks like a kernel blob ({inner})")
            if trailing:
                tail = kbuf[len(kbuf) - trailing:]
                R.info(f"data after the compressed kernel stream: {trailing} bytes, signature = {sniff(tail)} (typical for appended DTBs, e.g. Image.gz-dtb)")
    # appended / embedded DTBs (diagnostic scan only, bounded to the first 32 MiB)
    scan = kbuf[: 32 * 1024 * 1024]
    offs = find_all(scan, FDT_MAGIC)
    good = 0
    for o in offs:
        total, ok, note = fdt_info(kbuf, o)
        if ok:
            good += 1
        R.lines.append(f"  - FDT magic at kernel+{o:#x}: {note}{'' if ok else ' (probably not a real DTB; ignored)'}")
    R.data["dtb_valid_count"] = good
    R.info(f"valid DTB headers inside the kernel section: {good}")
    if kind == "fdt/dtb" and good:
        total, _, _ = fdt_info(kbuf, 0)
        R.info(f"kernel section STARTS with a DTB of {total} bytes; the remaining {len(kbuf) - total} bytes are what follows it (sniffed: {sniff(kbuf[total:total + 64]) if total < len(kbuf) else 'nothing'})")


def analyse_ramdisk(R, rbuf):
    kind = sniff(rbuf)
    R.data["ramdisk_format"] = kind
    R.info(f"ramdisk section: {len(rbuf)} bytes, format by signature = **{kind}**")
    if kind == "unknown":
        R.warn("ramdisk signature not recognised; contents not listed")
        return
    data = rbuf
    if kind != "cpio-newc":
        data, trailing, note = decompress(rbuf, kind)
        if data is None:
            R.warn(f"ramdisk ({kind}) not decompressed: {note}")
            return
        R.info(f"ramdisk decompresses ({note}) to {len(data)} bytes")
    ents, err = cpio_list(data)
    if err:
        R.warn(f"cpio listing incomplete: {err}")
    if not R.ok(len(ents) > 10, f"ramdisk is a readable newc cpio with {len(ents)} entries"):
        return
    names = [e[0].lstrip("./") for e in ents]
    R.ok(any(n in ("init", "system/bin/init", "sbin/init") or n.endswith("/init") for n in names), "ramdisk contains an init")
    rec = [n for n in names if n.endswith("/recovery") or n in ("sbin/recovery", "recovery")]
    R.ok(bool(rec), f"recovery binary present in ramdisk: {rec[:3]}")
    big = sorted(ents, key=lambda e: -e[1])[:12]
    R.data["ramdisk_uncompressed_bytes"] = len(data)
    R.data["ramdisk_largest"] = [(n, s) for n, s, _ in big]
    R.lines += ["", "### Largest ramdisk files (uncompressed)", "", "| bytes | path |", "|---|---|"] + [f"| {s} | `{n}` |" for n, s, _ in big]


def validate(path, partition_bytes=None):
    R = Report()
    R.ok(os.path.isfile(path), "image file exists")
    if not os.path.isfile(path):
        return R, None
    d = open(path, "rb").read()
    n = len(d)
    sha = hashlib.sha256(d).hexdigest()
    R.data.update(file=os.path.basename(path), bytes=n, sha256=sha)
    if not R.ok(n > 0, f"image is non-empty ({n} bytes)"):
        return R, sha
    if d[:8] == b"VNDRBOOT":
        R.info("magic VNDRBOOT: this is a vendor_boot image, not a recovery/boot image")
        R.ok(False, "expected an Android boot image ('ANDROID!'); vendor_boot images are recognised but not valid for recovery.img")
        return R, sha
    if not R.ok(d[:8] == b"ANDROID!", f"boot magic 'ANDROID!' at offset 0 (found {d[:8]!r})") or not R.ok(n >= 1648, "file is large enough to hold a boot header"):
        return R, sha
    hv = struct.unpack_from("<I", d, 40)[0]
    R.data["header_version"] = hv
    if hv <= 2:
        ksz, kaddr, rsz, raddr, s2sz, s2addr, tags, page, hv2, osv = struct.unpack_from("<10I", d, 8)
        name = d[48:64].split(b"\0")[0].decode("ascii", "replace")
        cmd = (d[64:576].split(b"\0")[0] + d[608:1632].split(b"\0")[0]).decode("ascii", "replace")
        R.info(f"header v{hv}, page_size={page}, board name `{name}`, cmdline `{cmd}`")
        R.info(f"kernel {ksz} B @ {kaddr:#x}; ramdisk {rsz} B @ {raddr:#x}; second {s2sz} B; tags {tags:#x}; os_version {osv:#x}")
        R.ok(page in (2048, 4096, 8192, 16384), f"page_size={page} is a standard value")
        if page not in (2048, 4096, 8192, 16384) or page == 0:
            return R, sha
        R.ok(ksz > 0 and rsz > 0, "kernel and ramdisk sizes are non-zero")
        kpos = page
        rpos = kpos + page_up(ksz, page)
        s2pos = rpos + page_up(rsz, page)
        end = s2pos + page_up(s2sz, page)
        if hv >= 1:
            dtbo = struct.unpack_from("<I", d, 1632)[0]
            end += page_up(dtbo, page)
        if hv == 2:
            dtb = struct.unpack_from("<I", d, 1648)[0]
            end += page_up(dtb, page)
            R.info(f"header v2 dtb section: {dtb} bytes")
        R.ok(end <= n + page, f"declared sections end at {end}; file is {n} bytes (trailing signature/padding allowed up to one page)")
        if rpos + rsz > n or kpos + ksz > n:
            R.ok(False, "image is truncated: a declared section extends past the end of the file")
            return R, sha
        R.data.update(page_size=page, kernel_bytes=ksz, ramdisk_bytes=rsz, header_cmdline=cmd, board=name)
        if n > end:
            R.info(f"{n - end} byte(s) after the declared sections (signature/footer, e.g. AVB or SEAndroid); sniffed `{sniff(d[end:end + 64])}`")
        analyse_kernel(R, d[kpos:kpos + ksz])
        analyse_ramdisk(R, d[rpos:rpos + rsz])
    elif hv in (3, 4):
        ksz, rsz, osv, hsz = struct.unpack_from("<4I", d, 8)
        R.info(f"header v{hv} (GKI-style) kernel {ksz} B, ramdisk {rsz} B, header_size {hsz}; page 4096 fixed")
        R.warn("v3/v4 boot images are recognised but not expected for this device's A-only, kernel-in-recovery layout; deeper analysis not implemented")
        R.ok(4096 + page_up(ksz, 4096) + page_up(rsz, 4096) <= n + 4096, "declared sections fit in the file")
    else:
        R.ok(False, f"unrecognised boot header_version {hv}")
    R.data["mb"], R.data["mib"] = round(n / 1e6, 2), round(n / 1048576, 2)
    return R, sha


def render(R, path, partition_bytes):
    n = R.data.get("bytes", 0)
    out = ["# Image validation (structure only)", "", f"- file: `{os.path.basename(path)}`", f"- sha256: `{R.data.get('sha256', '-')}`", "", "### Checks", ""] + R.lines
    if n:
        out += ["", "### Size", "", f"- bytes: **{n}**", f"- MB (decimal): **{n / 1e6:.2f}**", f"- MiB (binary): **{n / 1048576:.2f}**",
                f"- project optimisation target 65 MB = 65,000,000 B -> {'within' if n <= 65_000_000 else 'OVER'} target (target only, not a partition limit)"]
        if partition_bytes:
            out.append(f"- verified partition size {partition_bytes} B -> {'fits' if n <= partition_bytes else 'DOES NOT FIT'}")
        else:
            out.append("- recovery partition capacity: **UNVERIFIED** (no device evidence supplied; the device-tree declaration is not proof)")
    verdict = "STRUCTURE FAILED" if R.fails else ("STRUCTURE OK (with warnings)" if R.warns else "STRUCTURE OK")
    out += ["", f"### Result: {verdict}", "",
            "> Structural validation only. It does **not** prove the image boots, that the kernel matches the hardware, or that the "
            "recovery partition can hold it. Bootability is UNVERIFIED until tested on a real TB-X505X."]
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("image")
    ap.add_argument("--partition-bytes", type=int)
    ap.add_argument("--out")
    ap.add_argument("--json")
    a = ap.parse_args()
    R = Report()
    sha = None
    code = 0
    try:
        R, sha = validate(a.image, a.partition_bytes)
        code = 1 if R.fails else 0
    except FileNotFoundError:
        R.fails.append("cannot read input"); code = 2
    except Exception as e:  # defensive: report, do not traceback
        R.lines.append(f"- FAIL: internal validator error: {type(e).__name__}: {e}")
        R.fails.append(str(e)); code = 3
    rep = render(R, a.image, a.partition_bytes)
    print(rep)
    if a.out:
        open(a.out, "w").write(rep + "\n")
    if a.json:
        json.dump({"fails": R.fails, "warnings": R.warns, **R.data}, open(a.json, "w"), indent=2, default=str)
    sys.exit(code)


if __name__ == "__main__":
    main()
