#!/usr/bin/env python3
"""Build the MUX-specific installer zip. Usage: make-installer-zip.py <recovery.img> <out.zip>
The zip carries only: META-INF/ (installer), recovery.img, sha256sum.txt. Never wraps an OrangeFox zip."""
import sys, zipfile, hashlib, pathlib
img, out = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
root = pathlib.Path(__file__).resolve().parent.parent / "installer"
sha = hashlib.sha256(img.read_bytes()).hexdigest()
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
    for f in sorted(root.rglob("*")):
        if f.is_file():
            zi = zipfile.ZipInfo(str(f.relative_to(root))); zi.external_attr = 0o755 << 16; zi.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(zi, f.read_bytes())
    z.write(img, "recovery.img")
    z.writestr("sha256sum.txt", f"{sha}  recovery.img\n")
print(f"wrote {out} ({out.stat().st_size} bytes); recovery.img sha256 {sha}")
