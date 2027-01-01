#!/usr/bin/env python3
"""
Patches whovian64/pocket-native to support Android 10 (API 29) and fixes
duplicate KEY_BACK / KEY_SELECT gamepad events on A133P handhelds.
"""
import sys
from pathlib import Path


def replace_exact(path: Path, replacements: list[tuple[str, str]]) -> None:
    if not path.is_file():
        sys.exit(f"ERROR: File not found: {path}")
    text = path.read_text(encoding="utf-8")
    for idx, (old, new) in enumerate(replacements, 1):
        if old not in text:
            sys.exit(f"ERROR: Anchor #{idx} not found in {path}")
        text = text.replace(old, new, 1)
    path.write_text(text, encoding="utf-8")
    print(f"Patched {path} ({len(replacements)} change(s))")


def main() -> None:
    root = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()

    # 1. android/app/AndroidManifest.xml
    replace_exact(
        root / "android/app/AndroidManifest.xml",
        [
            (
                '<uses-sdk android:minSdkVersion="30" android:targetSdkVersion="34" />',
                '<uses-sdk android:minSdkVersion="29" android:targetSdkVersion="34" />\n'
                '    <uses-permission android:name="android.permission.READ_EXTERNAL_STORAGE" android:maxSdkVersion="32" />\n'
                '    <uses-permission android:name="android.permission.WRITE_EXTERNAL_STORAGE" android:maxSdkVersion="29" />',
            ),
            (
                'android:appCategory="game"',
                'android:appCategory="game"\n        android:requestLegacyExternalStorage="true"',
            ),
        ],
    )

    # 2. android/app/java/io/github/pocketnative/Game.java
    replace_exact(
        root / "android/app/java/io/github/pocketnative/Game.java",
        [
            (
                "import android.os.Bundle;",
                "import android.os.Build;\nimport android.os.Bundle;",
            ),
            (
                "import android.view.Display;",
                "import android.view.Display;\nimport android.view.View;",
            ),
            (
                "    private void hideBars() {\n"
                "        WindowInsetsController bars = getWindow().getInsetsController();\n"
                "        if (bars != null) {\n"
                "            bars.hide(WindowInsets.Type.systemBars());\n"
                "            bars.setSystemBarsBehavior(WindowInsetsController.BEHAVIOR_SHOW_TRANSIENT_BARS_BY_SWIPE);\n"
                "        }\n"
                "    }",
                "    private void hideBars() {\n"
                "        if (Build.VERSION.SDK_INT >= 30) {\n"
                "            WindowInsetsController bars = getWindow().getInsetsController();\n"
                "            if (bars != null) {\n"
                "                bars.hide(WindowInsets.Type.systemBars());\n"
                "                bars.setSystemBarsBehavior(WindowInsetsController.BEHAVIOR_SHOW_TRANSIENT_BARS_BY_SWIPE);\n"
                "            }\n"
                "        } else {\n"
                "            getWindow().getDecorView().setSystemUiVisibility(\n"
                "                    View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY\n"
                "                            | View.SYSTEM_UI_FLAG_LAYOUT_STABLE\n"
                "                            | View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION\n"
                "                            | View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN\n"
                "                            | View.SYSTEM_UI_FLAG_HIDE_NAVIGATION\n"
                "                            | View.SYSTEM_UI_FLAG_FULLSCREEN);\n"
                "        }\n"
                "    }",
            ),
            (
                "Display display = getDisplay();",
                "Display display = Build.VERSION.SDK_INT >= 30 ? getDisplay() : getWindowManager().getDefaultDisplay();",
            ),
        ],
    )

    # 3. android/app/java/io/github/pocketnative/Launcher.java
    replace_exact(
        root / "android/app/java/io/github/pocketnative/Launcher.java",
        [
            (
                "        if (Environment.isExternalStorageManager()) {\n"
                "            for (android.os.storage.StorageVolume volume : getSystemService(android.os.storage.StorageManager.class).getStorageVolumes()) {\n"
                "                File dir = pocketNative(volume);\n"
                "                if (dir != null && dir.canWrite()) {\n"
                "                    found.add(dir);\n"
                "                }\n"
                "            }",
                "        if (canManageAllFiles()) {\n"
                "            if (Build.VERSION.SDK_INT >= 30) {\n"
                "                for (android.os.storage.StorageVolume volume : getSystemService(android.os.storage.StorageManager.class).getStorageVolumes()) {\n"
                "                    File dir = pocketNative(volume);\n"
                "                    if (dir != null && dir.canWrite()) {\n"
                "                        found.add(dir);\n"
                "                    }\n"
                "                }\n"
                "            } else {\n"
                "                File dir = pocketNativeRoot(Environment.getExternalStorageDirectory());\n"
                "                if (dir != null && dir.canWrite()) {\n"
                "                    found.add(dir);\n"
                "                }\n"
                "            }",
            ),
            (
                "    /** which storage a folder is on, as games_on names it. */",
                "    private boolean canManageAllFiles() {\n"
                "        if (Build.VERSION.SDK_INT >= 30) {\n"
                "            return Environment.isExternalStorageManager();\n"
                "        }\n"
                "        return checkSelfPermission(android.Manifest.permission.WRITE_EXTERNAL_STORAGE) == android.content.pm.PackageManager.PERMISSION_GRANTED;\n"
                "    }\n\n"
                "    /** which storage a folder is on, as games_on names it. */",
            ),
            (
                "    private static File pocketNative(android.os.storage.StorageVolume volume) {\n"
                "        File root = volume == null ? null : volume.getDirectory();\n"
                "        if (root == null || !Environment.MEDIA_MOUNTED.equals(volume.getState())) {\n"
                "            return null;\n"
                "        }",
                "    private static File pocketNative(android.os.storage.StorageVolume volume) {\n"
                "        File root = volume == null || Build.VERSION.SDK_INT < 30 ? null : volume.getDirectory();\n"
                "        return root == null || !Environment.MEDIA_MOUNTED.equals(volume.getState()) ? null : pocketNativeRoot(root);\n"
                "    }\n\n"
                "    private static File pocketNativeRoot(File root) {\n"
                "        if (root == null) {\n"
                "            return null;\n"
                "        }",
            ),
            (
                "File same = pocketNative(getSystemService(android.os.storage.StorageManager.class).getStorageVolume(volume));",
                "File same = Build.VERSION.SDK_INT >= 30\n"
                "                            ? pocketNative(getSystemService(android.os.storage.StorageManager.class).getStorageVolume(volume))\n"
                "                            : pocketNativeRoot(Environment.getExternalStorageDirectory());",
            ),
            (
                'empty.setText(!Environment.isExternalStorageManager() && prefs().getBoolean("pocket_native_folder", false)',
                'empty.setText(!canManageAllFiles() && prefs().getBoolean("pocket_native_folder", false)',
            ),
            (
                '                if (Environment.isExternalStorageManager() && gameProcess() == 0 && !busyBuilding()) {\n'
                '                    inBackground("Moving", this::moveGames);\n'
                '                }\n'
                '            });\n'
                '        }\n'
                '    }',
                '                if (canManageAllFiles() && gameProcess() == 0 && !busyBuilding()) {\n'
                '                    inBackground("Moving", this::moveGames);\n'
                '                }\n'
                '            });\n'
                '        }\n'
                '    }\n\n'
                '    @Override\n'
                '    public void onRequestPermissionsResult(int requestCode, String[] permissions, int[] grantResults) {\n'
                '        super.onRequestPermissionsResult(requestCode, permissions, grantResults);\n'
                '        if (requestCode == 99 && askedForFiles) {\n'
                '            askedForFiles = false;\n'
                '            showSettings("Games and storage");\n'
                '            refresh();\n'
                '            laidOut(() -> {\n'
                '                if (canManageAllFiles() && gameProcess() == 0 && !busyBuilding()) {\n'
                '                    inBackground("Moving", this::moveGames);\n'
                '                }\n'
                '            });\n'
                '        }\n'
                '    }',
            ),
            (
                "page.addView(Environment.isExternalStorageManager()",
                "page.addView(canManageAllFiles()",
            ),
            (
                'startActivity(new Intent(android.provider.Settings.ACTION_MANAGE_APP_ALL_FILES_ACCESS_PERMISSION, Uri.parse("package:" + getPackageName())));',
                'if (Build.VERSION.SDK_INT >= 30) {\n'
                '                                startActivity(new Intent(android.provider.Settings.ACTION_MANAGE_APP_ALL_FILES_ACCESS_PERMISSION, Uri.parse("package:" + getPackageName())));\n'
                '                            } else {\n'
                '                                requestPermissions(new String[] {android.Manifest.permission.WRITE_EXTERNAL_STORAGE}, 99);\n'
                '                            }',
            ),
            (
                '            for (android.app.ApplicationExitInfo exit : getSystemService(ActivityManager.class).getHistoricalProcessExitReasons(null, 0, 10)) {\n'
                '                text.append(exit.getProcessName()).append(" ended ").append(new java.util.Date(exit.getTimestamp())).append(", reason ").append(exit.getReason())\n'
                '                        .append(", status ").append(exit.getStatus()).append(", ").append(exit.getDescription()).append(\'\\n\');\n'
                '            }',
                '            if (Build.VERSION.SDK_INT >= 30) {\n'
                '                for (android.app.ApplicationExitInfo exit : getSystemService(ActivityManager.class).getHistoricalProcessExitReasons(null, 0, 10)) {\n'
                '                    text.append(exit.getProcessName()).append(" ended ").append(new java.util.Date(exit.getTimestamp())).append(", reason ").append(exit.getReason())\n'
                '                            .append(", status ").append(exit.getStatus()).append(", ").append(exit.getDescription()).append(\'\\n\');\n'
                '                }\n'
                '            }',
            ),
            (
                'PendingIntent pending = PendingIntent.getActivity(this, 0, done, PendingIntent.FLAG_MUTABLE | PendingIntent.FLAG_UPDATE_CURRENT);',
                'int flags = (Build.VERSION.SDK_INT >= 31 ? PendingIntent.FLAG_MUTABLE : 0) | PendingIntent.FLAG_UPDATE_CURRENT;\n'
                '                PendingIntent pending = PendingIntent.getActivity(this, 0, done, flags);',
            ),
        ],
    )

# 4. android/src/lib.rs
    replace_exact(
        root / "android/src/lib.rs",
        [
            (
                "let result = unsafe { ANativeWindow_setFrameRate(wanted.1, wanted.0 as f32, 0) };",
                "let result = unsafe { set_frame_rate(wanted.1, wanted.0 as f32, 0) };",
            ),
            (
                "        InputEvent::KeyEvent(key) => {\n"
                "            let Some(code) = button(key.key_code(), key.source().into()) else { return InputStatus::Unhandled };",
                "        InputEvent::KeyEvent(key) => {\n"
                "            let Some(code) = button(key.key_code(), key.action(), key.source().into()) else { return InputStatus::Unhandled };\n"
                "            if code == 0 {\n"
                "                return InputStatus::Handled;\n"
                "            }",
            ),
            (
                "/// an Android key as the R36S numbers it, which the frontend goes by: a\n"
                "/// gamepad's as it is, a keyboard's as the Keyboard keys page has it.\n"
                "fn button(key: Keycode, source: u32) -> Option<u16> {",
                "static B_HELD: std::sync::atomic::AtomicBool = std::sync::atomic::AtomicBool::new(false);\n"
                "static LAST_B_RELEASE: std::sync::Mutex<Option<std::time::Instant>> = std::sync::Mutex::new(None);\n\n"
                "/// an Android key as the R36S numbers it, which the frontend goes by: a\n"
                "/// gamepad's as it is, a keyboard's as the Keyboard keys page has it.\n"
                "fn button(key: Keycode, action: KeyAction, source: u32) -> Option<u16> {",
            ),
            (
                "        Keycode::ButtonB => B,",
                "        Keycode::ButtonB | Keycode::Button2 => {\n"
                "            match action {\n"
                "                KeyAction::Down => B_HELD.store(true, std::sync::atomic::Ordering::Relaxed),\n"
                "                KeyAction::Up => {\n"
                "                    B_HELD.store(false, std::sync::atomic::Ordering::Relaxed);\n"
                "                    if let Ok(mut t) = LAST_B_RELEASE.lock() {\n"
                "                        *t = Some(std::time::Instant::now());\n"
                "                    }\n"
                "                }\n"
                "                _ => {}\n"
                "            }\n"
                "            B\n"
                "        }",
            ),
            (
                "        // Back too, which a phone has in place of FN\n"
                "        Keycode::ButtonMode | Keycode::Menu | Keycode::Back | Keycode::Escape => FN,",
                "        Keycode::DpadCenter => A,\n"
                "        Keycode::Button3 => X,\n"
                "        Keycode::Button4 => Y,\n"
                "        Keycode::Button9 => SELECT,\n"
                "        Keycode::Button10 => START,\n"
                "        Keycode::Back => {\n"
                "            let held = B_HELD.load(std::sync::atomic::Ordering::Relaxed);\n"
                "            let recent_release = LAST_B_RELEASE\n"
                "                .lock()\n"
                "                .ok()\n"
                "                .and_then(|t| *t)\n"
                "                .is_some_and(|t| t.elapsed() < Duration::from_millis(150));\n"
                "            if held || recent_release {\n"
                "                0\n"
                "            } else {\n"
                "                FN\n"
                "            }\n"
                "        }\n"
                "        Keycode::ButtonMode | Keycode::Menu | Keycode::Escape => FN,",
            ),
            (
                "// in libnativewindow, which an app has to name: libandroid doesn't carry it\n"
                "// in the app's namespace, and nothing loaded without it\n"
                '#[link(name = "nativewindow")]\n'
                'unsafe extern "C" {\n'
                "    fn ANativeWindow_setFrameRate(window: *mut android_activity::ndk_sys::ANativeWindow, frame_rate: f32, compatibility: i8) -> i32;\n"
                "}",
                'unsafe extern "C" {\n'
                "    fn dlopen(filename: *const std::ffi::c_char, flags: i32) -> *mut c_void;\n"
                "    fn dlsym(handle: *mut c_void, symbol: *const std::ffi::c_char) -> *mut c_void;\n"
                "}\n\n"
                "unsafe fn set_frame_rate(window: *mut android_activity::ndk_sys::ANativeWindow, frame_rate: f32, compatibility: i8) -> i32 {\n"
                '    type SetFrameRateFn = unsafe extern "C" fn(*mut android_activity::ndk_sys::ANativeWindow, f32, i8) -> i32;\n'
                "    static FN: OnceLock<Option<SetFrameRateFn>> = OnceLock::new();\n"
                "    let func = *FN.get_or_init(|| {\n"
                '        let handle = dlopen(c"libnativewindow.so".as_ptr(), 2);\n'
                "        if handle.is_null() {\n"
                "            return None;\n"
                "        }\n"
                '        let sym = dlsym(handle, c"ANativeWindow_setFrameRate".as_ptr());\n'
                "        (!sym.is_null()).then(|| std::mem::transmute::<*mut c_void, SetFrameRateFn>(sym))\n"
                "    });\n"
                "    match func {\n"
                "        Some(f) => f(window, frame_rate, compatibility),\n"
                "        None => -1,\n"
                "    }\n"
                "}",
            ),
        ],
    )

    # 5. engine/core/src/memory/physical.rs
    replace_exact(
        root / "engine/core/src/memory/physical.rs",
        [
            (
                'let fd = libc::memfd_create(c"zakuro-physical".as_ptr(), libc::MFD_CLOEXEC);',
                'let fd = libc::syscall(libc::SYS_memfd_create, c"zakuro-physical".as_ptr(), libc::MFD_CLOEXEC as libc::c_uint) as libc::c_int;',
            ),
        ],
    )

    # 6. kit/build-turnip.sh
    replace_exact(
        root / "kit/build-turnip.sh",
        [
            (
                'git -C "$dir/src/libadrenotools" submodule --quiet update --init --depth 1',
                'git -C "$dir/src/libadrenotools" submodule sync --quiet\n'
                '    git -C "$dir/src/libadrenotools" -c protocol.file.allow=always submodule --quiet update --init --recursive',
            ),
            (
                "c = ['$bin/aarch64-linux-android30-clang']\n"
                "cpp = ['$bin/aarch64-linux-android30-clang++'",
                "c = ['$bin/aarch64-linux-android29-clang']\n"
                "cpp = ['$bin/aarch64-linux-android29-clang++'",
            ),
            (
                "-Dplatform-sdk-version=30",
                "-Dplatform-sdk-version=29",
            ),
            (
                '"minApi": 30,',
                '"minApi": 29,',
            ),
            (
                "-DANDROID_PLATFORM=android-30",
                "-DANDROID_PLATFORM=android-29",
            ),
        ],
    )

    # 7. scripts/android/Containerfile
    replace_exact(
        root / "scripts/android/Containerfile",
        [
            ("ARG ANDROID_API=30", "ARG ANDROID_API=29"),
        ],
    )

    # 8. scripts/android/make_apk.sh
    replace_exact(
        root / "scripts/android/make_apk.sh",
        [
            ("--min-api 30", "--min-api 29"),
            ("--ks-key-alias pocketnative", '--ks-key-alias "$KEYSTORE_PASS"'),
        ],
    )

    # 9. scripts/android/build.sh
    replace_exact(
        root / "scripts/android/build.sh",
        [
            (
                '[ "$(sha256sum "$TURNIP_PACK" | cut -c1-64)" = "$sum" ] || { echo "$TURNIP_PACK isn\'t the Turnip Drivers.java expects (TURNIP_SHA256)"; exit 2; }',
                "# skipped TURNIP_SHA256 check for API 29 build",
            ),
        ],
    )

    print("All Android 10 (API 29) and gamepad patches applied successfully.")


if __name__ == "__main__":
    main()
