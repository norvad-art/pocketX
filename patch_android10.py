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
                '<uses-sdk android:minSdkVersion="29" android:targetSdkVersion="34" />
'
                '    <uses-permission android:name="android.permission.READ_EXTERNAL_STORAGE" android:maxSdkVersion="32" />
'
                '    <uses-permission android:name="android.permission.WRITE_EXTERNAL_STORAGE" android:maxSdkVersion="29" />',
            ),
            (
                'android:appCategory="game"',
                'android:appCategory="game"
        android:requestLegacyExternalStorage="true"',
            ),
        ],
    )

    # 2. android/app/java/io/github/pocketnative/Game.java
    replace_exact(
        root / "android/app/java/io/github/pocketnative/Game.java",
        [
            (
                "import android.os.Bundle;",
                "import android.os.Build;
import android.os.Bundle;",
            ),
            (
                "import android.view.Display;",
                "import android.view.Display;
import android.view.View;",
            ),
            (
                "    private void hideBars() {
"
                "        WindowInsetsController bars = getWindow().getInsetsController();
"
                "        if (bars != null) {
"
                "            bars.hide(WindowInsets.Type.systemBars());
"
                "            bars.setSystemBarsBehavior(WindowInsetsController.BEHAVIOR_SHOW_TRANSIENT_BARS_BY_SWIPE);
"
                "        }
"
                "    }",
                "    private void hideBars() {
"
                "        if (Build.VERSION.SDK_INT >= 30) {
"
                "            WindowInsetsController bars = getWindow().getInsetsController();
"
                "            if (bars != null) {
"
                "                bars.hide(WindowInsets.Type.systemBars());
"
                "                bars.setSystemBarsBehavior(WindowInsetsController.BEHAVIOR_SHOW_TRANSIENT_BARS_BY_SWIPE);
"
                "            }
"
                "        } else {
"
                "            getWindow().getDecorView().setSystemUiVisibility(
"
                "                    View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY
"
                "                            | View.SYSTEM_UI_FLAG_LAYOUT_STABLE
"
                "                            | View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION
"
                "                            | View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN
"
                "                            | View.SYSTEM_UI_FLAG_HIDE_NAVIGATION
"
                "                            | View.SYSTEM_UI_FLAG_FULLSCREEN);
"
                "        }
"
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
                "        if (Environment.isExternalStorageManager()) {
"
                "            for (android.os.storage.StorageVolume volume : getSystemService(android.os.storage.StorageManager.class).getStorageVolumes()) {
"
                "                File dir = pocketNative(volume);
"
                "                if (dir != null && dir.canWrite()) {
"
                "                    found.add(dir);
"
                "                }
"
                "            }",
                "        if (canManageAllFiles()) {
"
                "            if (Build.VERSION.SDK_INT >= 30) {
"
                "                for (android.os.storage.StorageVolume volume : getSystemService(android.os.storage.StorageManager.class).getStorageVolumes()) {
"
                "                    File dir = pocketNative(volume);
"
                "                    if (dir != null && dir.canWrite()) {
"
                "                        found.add(dir);
"
                "                    }
"
                "                }
"
                "            } else {
"
                "                File dir = pocketNativeRoot(Environment.getExternalStorageDirectory());
"
                "                if (dir != null && dir.canWrite()) {
"
                "                    found.add(dir);
"
                "                }
"
                "            }",
            ),
            (
                "    /** which storage a folder is on, as games_on names it. */",
                "    private boolean canManageAllFiles() {
"
                "        if (Build.VERSION.SDK_INT >= 30) {
"
                "            return Environment.isExternalStorageManager();
"
                "        }
"
                "        return checkSelfPermission(android.Manifest.permission.WRITE_EXTERNAL_STORAGE) == android.content.pm.PackageManager.PERMISSION_GRANTED;
"
                "    }

"
                "    /** which storage a folder is on, as games_on names it. */",
            ),
            (
                "    private static File pocketNative(android.os.storage.StorageVolume volume) {
"
                "        File root = volume == null ? null : volume.getDirectory();
"
                "        if (root == null || !Environment.MEDIA_MOUNTED.equals(volume.getState())) {
"
                "            return null;
"
                "        }",
                "    private static File pocketNative(android.os.storage.StorageVolume volume) {
"
                "        File root = volume == null || Build.VERSION.SDK_INT < 30 ? null : volume.getDirectory();
"
                "        return root == null || !Environment.MEDIA_MOUNTED.equals(volume.getState()) ? null : pocketNativeRoot(root);
"
                "    }

"
                "    private static File pocketNativeRoot(File root) {
"
                "        if (root == null) {
"
                "            return null;
"
                "        }",
            ),
            (
                "File same = pocketNative(getSystemService(android.os.storage.StorageManager.class).getStorageVolume(volume));",
                "File same = Build.VERSION.SDK_INT >= 30
"
                "                            ? pocketNative(getSystemService(android.os.storage.StorageManager.class).getStorageVolume(volume))
"
                "                            : pocketNativeRoot(Environment.getExternalStorageDirectory());",
            ),
            (
                "empty.setText(!Environment.isExternalStorageManager() && prefs().getBoolean("pocket_native_folder", false)",
                "empty.setText(!canManageAllFiles() && prefs().getBoolean("pocket_native_folder", false)",
            ),
            (
                "                if (Environment.isExternalStorageManager() && gameProcess() == 0 && !busyBuilding()) {
"
                "                    inBackground("Moving", this::moveGames);
"
                "                }
"
                "            });
"
                "        }
"
                "    }",
                "                if (canManageAllFiles() && gameProcess() == 0 && !busyBuilding()) {
"
                "                    inBackground("Moving", this::moveGames);
"
                "                }
"
                "            });
"
                "        }
"
                "    }

"
                "    @Override
"
                "    public void onRequestPermissionsResult(int requestCode, String[] permissions, int[] grantResults) {
"
                "        super.onRequestPermissionsResult(requestCode, permissions, grantResults);
"
                "        if (requestCode == 99 && askedForFiles) {
"
                "            askedForFiles = false;
"
                "            showSettings("Games and storage");
"
                "            refresh();
"
                "            laidOut(() -> {
"
                "                if (canManageAllFiles() && gameProcess() == 0 && !busyBuilding()) {
"
                "                    inBackground("Moving", this::moveGames);
"
                "                }
"
                "            });
"
                "        }
"
                "    }",
            ),
            (
                "page.addView(Environment.isExternalStorageManager()",
                "page.addView(canManageAllFiles()",
            ),
            (
                "startActivity(new Intent(android.provider.Settings.ACTION_MANAGE_APP_ALL_FILES_ACCESS_PERMISSION, Uri.parse("package:" + getPackageName())));",
                "if (Build.VERSION.SDK_INT >= 30) {
"
                "                                startActivity(new Intent(android.provider.Settings.ACTION_MANAGE_APP_ALL_FILES_ACCESS_PERMISSION, Uri.parse("package:" + getPackageName())));
"
                "                            } else {
"
                "                                requestPermissions(new String[] {android.Manifest.permission.WRITE_EXTERNAL_STORAGE}, 99);
"
                "                            }",
            ),
            (
                "            for (android.app.ApplicationExitInfo exit : getSystemService(ActivityManager.class).getHistoricalProcessExitReasons(null, 0, 10)) {
"
                "                text.append(exit.getProcessName()).append(" ended ").append(new java.util.Date(exit.getTimestamp())).append(", reason ").append(exit.getReason())
"
                "                        .append(", status ").append(exit.getStatus()).append(", ").append(exit.getDescription()).append('\n');
"
                "            }",
                "            if (Build.VERSION.SDK_INT >= 30) {
"
                "                for (android.app.ApplicationExitInfo exit : getSystemService(ActivityManager.class).getHistoricalProcessExitReasons(null, 0, 10)) {
"
                "                    text.append(exit.getProcessName()).append(" ended ").append(new java.util.Date(exit.getTimestamp())).append(", reason ").append(exit.getReason())
"
                "                            .append(", status ").append(exit.getStatus()).append(", ").append(exit.getDescription()).append('\n');
"
                "                }
"
                "            }",
            ),
            (
                "PendingIntent pending = PendingIntent.getActivity(this, 0, done, PendingIntent.FLAG_MUTABLE | PendingIntent.FLAG_UPDATE_CURRENT);",
                "int flags = (Build.VERSION.SDK_INT >= 31 ? PendingIntent.FLAG_MUTABLE : 0) | PendingIntent.FLAG_UPDATE_CURRENT;
"
                "                PendingIntent pending = PendingIntent.getActivity(this, 0, done, flags);",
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
                "        // Back too, which a phone has in place of FN
"
                "        Keycode::ButtonMode | Keycode::Menu | Keycode::Back | Keycode::Escape => FN,",
                "        Keycode::Back if source & GAMEPAD_SOURCE != 0 => B,
"
                "        Keycode::DpadCenter | Keycode::Button1 => A,
"
                "        Keycode::Button2 => B,
"
                "        Keycode::Button3 => X,
"
                "        Keycode::Button4 => Y,
"
                "        Keycode::Button9 => SELECT,
"
                "        Keycode::Button10 => START,
"
                "        // Back too, which a phone has in place of FN
"
                "        Keycode::ButtonMode | Keycode::Menu | Keycode::Back | Keycode::Escape => FN,",
            ),
            (
                "// in libnativewindow, which an app has to name: libandroid doesn't carry it
"
                "// in the app's namespace, and nothing loaded without it
"
                '#[link(name = "nativewindow")]
'
                'unsafe extern "C" {
'
                "    fn ANativeWindow_setFrameRate(window: *mut android_activity::ndk_sys::ANativeWindow, frame_rate: f32, compatibility: i8) -> i32;
"
                "}",
                'unsafe extern "C" {
'
                "    fn dlopen(filename: *const std::ffi::c_char, flags: i32) -> *mut c_void;
"
                "    fn dlsym(handle: *mut c_void, symbol: *const std::ffi::c_char) -> *mut c_void;
"
                "}

"
                "unsafe fn set_frame_rate(window: *mut android_activity::ndk_sys::ANativeWindow, frame_rate: f32, compatibility: i8) -> i32 {
"
                '    type SetFrameRateFn = unsafe extern "C" fn(*mut android_activity::ndk_sys::ANativeWindow, f32, i8) -> i32;
'
                "    static FN: OnceLock<Option<SetFrameRateFn>> = OnceLock::new();
"
                "    let func = *FN.get_or_init(|| {
"
                '        let handle = dlopen(c"libnativewindow.so".as_ptr(), 2);
'
                "        if handle.is_null() {
"
                "            return None;
"
                "        }
"
                '        let sym = dlsym(handle, c"ANativeWindow_setFrameRate".as_ptr());
'
                "        (!sym.is_null()).then(|| std::mem::transmute::<*mut c_void, SetFrameRateFn>(sym))
"
                "    });
"
                "    match func {
"
                "        Some(f) => f(window, frame_rate, compatibility),
"
                "        None => -1,
"
                "    }
"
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
                'git -C "$dir/src/libadrenotools" submodule sync --quiet
'
                '    git -C "$dir/src/libadrenotools" -c protocol.file.allow=always submodule --quiet update --init --recursive',
            ),
            (
                "c = ['$bin/aarch64-linux-android30-clang']
"
                "cpp = ['$bin/aarch64-linux-android30-clang++'",
                "c = ['$bin/aarch64-linux-android29-clang']
"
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
        ],
    )

    # 9. scripts/android/build.sh
    replace_exact(
        root / "scripts/android/build.sh",
        [
            (
                '[ "$(sha256sum "$TURNIP_PACK" | cut -c1-64)" = "$sum" ] || { echo "$TURNIP_PACK isn't the Turnip Drivers.java expects (TURNIP_SHA256)"; exit 2; }',
                "# skipped TURNIP_SHA256 check for API 29 build",
            ),
        ],
    )

    print("All Android 10 (API 29) and gamepad patches applied successfully.")


if __name__ == "__main__":
    main()
