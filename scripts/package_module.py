#!/usr/bin/env python3
"""Package COMICFLY ZRAM LZ4KDS + SDDC zram.ko into a flashable Magisk/KernelSU zip."""

import argparse
import hashlib
import os
import re
import shutil
import tempfile
import zipfile


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def md5_file(path: str) -> str:
    h = hashlib.md5()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def extract_vermagic(ko_path: str) -> str:
    data = open(ko_path, "rb").read()
    m = re.search(rb"vermagic=([^\x00]+)", data)
    return m.group(1).decode("utf-8", errors="replace") if m else ""


def main() -> None:
    ap = argparse.ArgumentParser(description="Package COMICFLY ZRAM LZ4KDS module")
    ap.add_argument("--ko", required=True, help="Path to compiled zram.ko")
    ap.add_argument("--template-dir", default="module", help="Path to module template directory")
    ap.add_argument("--out-dir", default="out", help="Output directory")
    ap.add_argument("--kernel-ver", default="", help="Target kernel release (e.g. 6.1.157-Wild)")
    ap.add_argument("--version", default="v1.0.0", help="Module version string")
    ap.add_argument("--version-code", type=int, default=100, help="Numeric versionCode")
    args = ap.parse_args()

    os.makedirs(args.out_dir, exist_ok=True)
    ko_path = os.path.abspath(args.ko)
    if not os.path.isfile(ko_path):
        raise SystemExit(f"ERROR: zram.ko not found: {ko_path}")

    vermagic = extract_vermagic(ko_path)
    kver = args.kernel_ver.strip() or (vermagic.split()[0] if vermagic else "6.1")
    safe_kver = re.sub(r"[^A-Za-z0-9._-]+", "_", kver)
    ko_md5 = md5_file(ko_path)

    with tempfile.TemporaryDirectory(prefix="comicfly_zram_pkg_") as stage:
        pkg_dir = os.path.join(stage, "mod")
        shutil.copytree(args.template_dir, pkg_dir)

        # Copy zram.ko and write .ko_md5
        shutil.copy2(ko_path, os.path.join(pkg_dir, "zram.ko"))
        with open(os.path.join(pkg_dir, ".ko_md5"), "w", encoding="utf-8", newline="\n") as f:
            f.write(ko_md5 + "\n")

        # Update module.prop
        mod_prop = (
            "id=comicfly_zram_lz4kds\n"
            f"name=COMICFLY ZRAM LZ4KDS + SDDC ({kver})\n"
            f"version={args.version}-{safe_kver}\n"
            f"versionCode={args.version_code}\n"
            "author=COMICFLY\n"
            f"description=COMICFLY Linux 6.1 ZRAM LZ4KDS + SDDC 跨页去重与 Hybridswap 驱动（{kver}，修复 XArray XA_ZERO_ENTRY Bug，集成护盘回写配额）。\n"
        )
        with open(os.path.join(pkg_dir, "module.prop"), "w", encoding="utf-8", newline="\n") as f:
            f.write(mod_prop)

        # Fill placeholders and enforce LF endings on shell scripts
        for rel in [
            "customize.sh",
            "post-fs-data.sh",
            "service.sh",
            "hybridswap_autostart.sh",
            "attr.sh",
            "uninstall.sh",
            "sepolicy.rule",
            "META-INF/com/google/android/update-binary",
            "META-INF/com/google/android/updater-script",
        ]:
            fp = os.path.join(pkg_dir, rel)
            if os.path.isfile(fp):
                txt = open(fp, "r", encoding="utf-8").read().replace("\r\n", "\n")
                txt = txt.replace("__EXPECT_KO_MD5__", ko_md5)
                txt = txt.replace("__EXPECT_VER__", kver)
                with open(fp, "w", encoding="utf-8", newline="\n") as f:
                    f.write(txt)

        zip_name = f"COMICFLY-zram-lz4kds-{safe_kver}-{args.version}.zip"
        zip_path = os.path.join(args.out_dir, zip_name)
        with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
            for root, _dirs, files in os.walk(pkg_dir):
                for fn in sorted(files):
                    full = os.path.join(root, fn)
                    arc = os.path.relpath(full, pkg_dir).replace("\\", "/")
                    zf.write(full, arc)

    # Also export standalone zram.ko into out_dir
    ko_out = os.path.join(args.out_dir, "zram.ko")
    if os.path.abspath(ko_out) != ko_path:
        shutil.copy2(ko_path, ko_out)

    # Write checksums
    checksum_targets = [zip_name, "zram.ko"]
    with open(os.path.join(args.out_dir, "SHA256SUMS.txt"), "w", encoding="utf-8", newline="\n") as sf:
        for fn in checksum_targets:
            sf.write(f"{sha256_file(os.path.join(args.out_dir, fn))}  {fn}\n")
    with open(os.path.join(args.out_dir, "MD5SUMS.txt"), "w", encoding="utf-8", newline="\n") as mf:
        for fn in checksum_targets:
            mf.write(f"{md5_file(os.path.join(args.out_dir, fn))}  {fn}\n")

    print(f"vermagic : {vermagic}")
    print(f"zram.ko  : {ko_out} (MD5={ko_md5}, {os.path.getsize(ko_out)} bytes)")
    print(f"zip      : {zip_path} ({os.path.getsize(zip_path)} bytes)")


if __name__ == "__main__":
    main()
