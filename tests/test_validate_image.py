"""Unit tests for scripts/validate-image.py using synthetic boot images (no real firmware is stored in the repo).
Run: python3 -I -m unittest discover -s tests -v
"""
import bz2, gzip, importlib.util, lzma, os, shutil, struct, subprocess, sys, tempfile, unittest, zlib

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "..", "scripts", "validate-image.py")
spec = importlib.util.spec_from_file_location("validate_image", SCRIPT)
V = importlib.util.module_from_spec(spec); spec.loader.exec_module(V)

PAGE = 2048
DTB = b"\xd0\x0d\xfe\xed" + struct.pack(">I", 64) + struct.pack(">I", 40) + struct.pack(">I", 56) + struct.pack(">I", 0) + struct.pack(">I", 17) + struct.pack(">I", 16) + b"\0" * 24 + b"D" * 0
DTB = DTB.ljust(64, b"\0")   # minimal syntactically bounded FDT header: totalsize=64, version=17, last_comp=16


def cpio(files):
    out = b""
    for i, (n, c) in enumerate(list(files) + [("TRAILER!!!", b"")]):
        nb = n.encode() + b"\0"
        hdr = b"070701" + b"".join(b"%08X" % v for v in [i + 1, 0o100755, 0, 0, 1, 0, len(c), 0, 0, 0, 0, len(nb), 0])
        out += hdr + nb; out += b"\0" * ((4 - len(out) % 4) % 4); out += c; out += b"\0" * ((4 - len(out) % 4) % 4)
    return out


RD_FILES = [("init", b"x" * 100)] + [("f%d" % i, b"a" * 50) for i in range(12)] + [("system/bin/recovery", b"r" * 5000)]
ARM64 = b"\0" * 8 + struct.pack("<QQQ", 0x80000, 4096, 0xA) + b"\0" * 24 + b"ARM\x64" + b"\0" * 4 + b"K" * 4000


def pad(b, p=PAGE):
    return b + b"\0" * ((-len(b)) % p)


def bootimg(kernel, ramdisk, hv=0, page=PAGE, cmdline=b"androidboot.test=1"):
    hdr = b"ANDROID!" + struct.pack("<10I", len(kernel), 0x80008000, len(ramdisk), 0x81000000, 0, 0, 0x100, page, hv, 0)
    hdr += b"MUXTEST".ljust(16, b"\0") + cmdline.ljust(512, b"\0") + b"\0" * 32 + b"\0" * 1024
    hdr = hdr.ljust(1660, b"\0")
    return pad(hdr, page) + pad(kernel, page) + pad(ramdisk, page)


def run(img_bytes, name="t.img"):
    with tempfile.TemporaryDirectory() as t:
        p = os.path.join(t, name)
        with open(p, "wb") as fh:
            fh.write(img_bytes)
        proc = subprocess.run([sys.executable, "-I", SCRIPT, p], capture_output=True, text=True)
        return proc.returncode, proc.stdout, proc.stderr


class Fixtures(unittest.TestCase):
    rd_gz = gzip.compress(cpio(RD_FILES))

    def test_gzip_kernel_ok(self):
        c, out, err = run(bootimg(gzip.compress(ARM64), self.rd_gz))
        self.assertEqual(c, 0, out); self.assertIn("kernel section", out); self.assertIn("gzip", out); self.assertEqual(err, "")

    def test_gzip_kernel_with_appended_dtb(self):  # Image.gz-dtb layout: gzip stream followed by a DTB
        c, out, _ = run(bootimg(gzip.compress(ARM64) + DTB, self.rd_gz))
        self.assertEqual(c, 0, out); self.assertIn("valid DTB headers inside the kernel section: 1", out)

    def test_kernel_starting_with_dtb_does_not_crash(self):  # the real baseline image failure mode (kernel starts d0 0d)
        c, out, err = run(bootimg(DTB + gzip.compress(ARM64), self.rd_gz))
        self.assertEqual(c, 0, out); self.assertNotIn("Traceback", out + err); self.assertIn("STARTS with a DTB", out)

    def test_raw_arm64_image(self):
        c, out, _ = run(bootimg(ARM64, self.rd_gz)); self.assertEqual(c, 0, out); self.assertIn("arm64-Image", out)

    def test_xz_and_bz2_and_lzma_kernels(self):
        for comp in (lzma.compress(ARM64), bz2.compress(ARM64), lzma.compress(ARM64, format=lzma.FORMAT_ALONE)):
            c, out, err = run(bootimg(comp, self.rd_gz)); self.assertEqual(c, 0, out); self.assertNotIn("Traceback", out + err)

    def test_lz4_magic_without_decoder_is_info_not_crash(self):
        k = b"\x02\x21\x4c\x18" + os.urandom(300)
        c, out, err = run(bootimg(k, self.rd_gz)); self.assertNotIn("Traceback", out + err); self.assertEqual(c, 0, out)

    @unittest.skipUnless(shutil.which("lz4"), "lz4 CLI not installed")
    def test_lz4_legacy_ramdisk_listing(self):
        rd = subprocess.run(["lz4", "-l", "-c"], input=cpio(RD_FILES), capture_output=True).stdout
        c, out, _ = run(bootimg(gzip.compress(ARM64), rd)); self.assertEqual(c, 0, out); self.assertIn("recovery binary present", out)

    def test_unknown_kernel_format_warns_but_passes_structure(self):
        c, out, _ = run(bootimg(os.urandom(2000), self.rd_gz)); self.assertEqual(c, 0, out); self.assertIn("WARN", out)

    def test_unknown_ramdisk_warns(self):
        c, out, _ = run(bootimg(gzip.compress(ARM64), os.urandom(2000))); self.assertEqual(c, 0, out); self.assertIn("ramdisk signature not recognised", out)

    def test_corrupt_gzip_kernel_is_reported_not_crashed(self):
        bad = gzip.compress(ARM64)[:-20] + b"\xff" * 20
        c, out, err = run(bootimg(bad, self.rd_gz)); self.assertNotIn("Traceback", out + err); self.assertIn("not decompressed", out)

    def test_truncated_image_fails_safely(self):
        img = bootimg(gzip.compress(ARM64 * 50), self.rd_gz)
        for cut in (len(img) // 2, 4096, 1700, 100, 8):
            c, out, err = run(img[:cut]); self.assertNotEqual(c, 0, f"cut={cut}"); self.assertNotIn("Traceback", out + err)

    def test_empty_file_fails(self):
        c, out, err = run(b""); self.assertEqual(c, 1); self.assertIn("non-empty", out)

    def test_bad_magic_fails(self):
        c, out, _ = run(b"NOTBOOT!" + b"\0" * 4000); self.assertEqual(c, 1); self.assertIn("ANDROID!", out)

    def test_vendor_boot_rejected_clearly(self):
        c, out, _ = run(b"VNDRBOOT" + b"\0" * 4000); self.assertEqual(c, 1); self.assertIn("vendor_boot", out)

    def test_bad_page_size_fails(self):
        img = bytearray(bootimg(gzip.compress(ARM64), self.rd_gz)); struct.pack_into("<I", img, 36, 12345)
        c, out, err = run(bytes(img)); self.assertEqual(c, 1); self.assertNotIn("Traceback", out + err)

    def test_missing_recovery_binary_fails(self):
        rd = gzip.compress(cpio([("init", b"x")] + [("f%d" % i, b"a") for i in range(15)]))
        c, out, _ = run(bootimg(gzip.compress(ARM64), rd)); self.assertEqual(c, 1); self.assertIn("recovery binary present", out)

    def test_missing_file_exit_code(self):
        proc = subprocess.run([sys.executable, "-I", SCRIPT, "/nonexistent.img"], capture_output=True, text=True)
        self.assertEqual(proc.returncode, 1); self.assertNotIn("Traceback", proc.stderr)

    def test_report_states_limits(self):
        c, out, _ = run(bootimg(gzip.compress(ARM64), self.rd_gz))
        self.assertIn("UNVERIFIED", out); self.assertIn("does **not** prove", out)

    def test_sniff_table(self):
        for blob, name in [(b"\x1f\x8b\x08\0", "gzip"), (b"\xfd7zXZ\0\0", "xz"), (b"BZh9", "bzip2"), (b"\x04\x22\x4d\x18", "lz4-frame"),
                           (b"\x02\x21\x4c\x18", "lz4-legacy"), (b"\x28\xb5\x2f\xfd", "zstd"), (b"\xd0\x0d\xfe\xed", "fdt/dtb"), (b"\x7fELF", "elf"), (b"zzzz", "unknown")]:
            self.assertEqual(V.sniff(blob + b"\0" * 64), name)


if __name__ == "__main__":
    unittest.main()
