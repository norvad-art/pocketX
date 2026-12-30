#!/usr/bin/env python3
"""
Patches upstream nsmbu-recomp for Android 10 (API 29) and Allwinner A133P
(arm64-v8a, PowerVR GE8300 Vulkan 1.1, 2 GB total / 1 GB free RAM).
"""

import pathlib
import sys


def patch_file(path: pathlib.Path, replacements: list[tuple[str, str]]) -> None:
    if not path.is_file():
        sys.exit(f"[ERROR] Expected file not found: {path}")

    content = path.read_text(encoding="utf-8")
    original = content

    for old, new in replacements:
        if old not in content:
            sys.exit(f"[ERROR] Pattern not found in {path}:\n  {old!r}")
        content = content.replace(old, new, 1)

    if content != original:
        path.write_text(content, encoding="utf-8")
        print(f"[OK] Patched {path}")
    else:
        print(f"[SKIP] No changes needed in {path}")


def main() -> None:
    repo = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "upstream")
    if not repo.is_dir():
        sys.exit(f"[ERROR] Upstream directory does not exist: {repo}")

    # 1. Lower Android Gradle minSdk from 33 (Android 13) to 29 (Android 10)
    patch_file(
        repo / "runtime/android/app/build.gradle",
        [
            ("minSdk 33", "minSdk 29"),
        ],
    )

    # 2. Lower NDK platform API level from 33 to 29 for Android 10 compatibility
    patch_file(
        repo / "runtime/android/build_native.sh",
        [
            ("api=33", "api=29"),
        ],
    )

    # 3. Lower AndroidManifest Vulkan requirement from 1.3 (0x403000) to 1.1 (0x401000)
    patch_file(
        repo / "runtime/android/app/src/main/AndroidManifest.xml",
        [
            ('android:version="0x403000"', 'android:version="0x401000"'),
        ],
    )

    # 4. Optimize recompiled guest code for binary size (-Os) to save RAM on A133P
    patch_file(
        repo / "CMakeLists.txt",
        [
            (
                "target_compile_options(gamecode PRIVATE -O3 -ffp-contract=off -fno-strict-aliasing -w)",
                "target_compile_options(gamecode PRIVATE -Os -ffp-contract=off -fno-strict-aliasing -w)",
            ),
        ],
    )

    print("[DONE] All Android 10 + A133P patches applied successfully.")


if __name__ == "__main__":
    main()
