# scoop-android

[![CI](https://github.com/scoop-lang/scoop-android/actions/workflows/ci.yml/badge.svg)](https://github.com/scoop-lang/scoop-android/actions/workflows/ci.yml)

用 Scoop 创建、构建和运行 Android 应用。默认模板用 Android 控件显示由 Scoop 管理的计数器，`ui` 模板用 Scoop UI 绘制界面。两个模板都能从命令行或 Android Studio 构建。

## 快速开始

使用 Scoop 0.2.0-alpha.1 和配套的 0.2.0 基础库。在 Windows 上把 `scoop` 换成 `sco`。创建和同步工程无需安装 Android SDK。

```sh
scoop install scoop:scoop-android
scoop android new hello-scoop --group dev.example
cd hello-scoop
```

构建和运行需要 [Android ARM64 目标](https://github.com/scoop-lang/scoop/blob/main/docs/android/README.md)、JDK 和 Android SDK。建议设置 `JAVA_HOME` 指向 JDK 21，设置 `ANDROID_HOME` 指向 SDK 根目录。通过 Android Studio 的 SDK Manager 或下面的命令安装组件。Gradle Wrapper 随工程提供，首次构建会下载 Gradle 和插件。

```sh
scoopup target add aarch64-linux-android --skip-docs
sdkmanager "platform-tools" "platforms;android-36" "build-tools;36.0.0" "ndk;30.0.16248370"
scoop android build
scoop android run
```

连接一台开启 USB 调试的 ARM64 设备，或启动一个 ARM64 模拟器。最低 Android 11（API 30）。点 **Increment**，数字应从 0 变成 1。有多台在线设备时，从 `adb devices` 选取序列号。

```sh
scoop android run --device emulator-5554
scoop android build --release --no-sign
scoop android build --release --bundle
```

创建使用 Scoop 控件的应用时，在另一个目录执行以下命令。该模板使用 OpenGL ES 3，模拟器需启用图形加速。

```sh
scoop android new gallery --group dev.example --template ui --application-id dev.example.gallery
scoop android run gallery --release --device emulator-5554
```

## 命令

| 命令 | 行为 |
| --- | --- |
| `new <path> --group <group>` | 在新目录创建 `native-app` Cone 和 Android 工程。用 `--template counter\|ui` 选模板，用 `--name` 覆盖目录名。 |
| `generate [input]` | 用 PM 选择应用成员，更新 Gradle 接入脚本和本机工具路径。 |
| `build [input]` | 同步工程，默认构建 debug APK。用 `--bundle` 生成 AAB。最后一行是本次 Gradle 实际输出的文件路径。 |
| `run [input]` | 构建 APK，通过 adb 覆盖安装，再查询并启动该应用的启动 Activity。用 `--device` 或 `--serial` 选择在线设备。 |

- 应用 ID 默认用 `<group>.<name>`，连字符转成下划线。用 `--application-id` 或 `--bundle-id` 单独指定。各段用点分隔，以英文字母开头，后面可用英文字母、数字或下划线。
- `input` 省略时从当前目录查找，也可传成员目录或 `Cone.toml`。工作区需要选中一个 `native-app`。用 `--project-dir` 覆盖相对成员目录的宿主路径，默认 `android`。
- `build` 和 `run` 支持 `--profile debug|release`、`--release` 和 `--offline`。离线构建前需已缓存 Gradle 发行包、插件与 Scoop 依赖。构建、安装或启动失败时命令返回非零状态。
- 模板用调试密钥签名 debug APK。**发布签名由应用的 Gradle 配置负责**。没有配置时，`build --release` 输出未签名文件，`run --release` 为本地安装使用调试密钥。`build --no-sign` 可显式关闭本次签名。AAB 用于分发，`run` 只接受 APK 构建选项。

## 在 Android Studio 工作

克隆项目、移动工具或更换 Scoop 版本后，在应用目录运行 `scoop android generate`，然后打开 `android/`。使用 Android Studio 的 Run 或在该目录执行 `./gradlew :app:assembleDebug`。命令行工具和 IDE 共用同一组 Gradle 任务。

| 文件 | 维护方式 |
| --- | --- |
| `Cone.toml`、`src/app.scoop` | 编辑依赖和应用逻辑。UI 模板另有 `src/host.scoop` 连接窗口、事件循环和组件。 |
| `android/app/src/main/` | 编辑 AndroidManifest、资源、Java Activity 和 `cpp/bridge.c`。 |
| `android/app/build.gradle` | 编辑应用 ID、版本和签名。保留对生成脚本的引用。 |
| `android/scoop.generated.gradle` | 由 `generate` 维护，包含到 Cone 清单的相对路径，可以提交。 |
| `android/scoop.local.json` | 自动记录子命令、驱动和安装根，已由模板忽略。可用 `SCOOP_ANDROID_EXECUTABLE`、`SCOOP_EXECUTABLE`、`SCOOP_SYSROOT` 指定本机工具。 |

模板使用 [Android Gradle Plugin 9.1.1](https://developer.android.com/build/releases/agp-9-1-0-release-notes)、Gradle 9.3.1、compileSdk 和 targetSdk 36。以 `app` 为应用模块，命令行使用 debug 和 release 两个变体，各产生一个 ARM64 包。已有工程可参照 [Gradle 接入点](templates/common/android/app/build.gradle) 和 [JNI 桥](templates/counter/android/app/src/main/cpp/bridge.c) 整合。

Gradle 为各变体调用内部命令 `gradle-library`。它运行 `scoop build --target aarch64-linux-android`，再用 NDK 编译桥。两份动态库经 [AGP 的 jniLibs 接口](https://developer.android.com/reference/tools/gradle-api/9.1/com/android/build/api/variant/Sources) 打入 `arm64-v8a`。UI 模板从当前锁定的 `scoop.window` 取得配套 Java 代码和头文件，支持本地工作区依赖。

`JNI_OnLoad` 注册方法。首次普通 JNI 调用通过 `scoop_app_init` 取得函数表，Activity 重建时复用进程内状态。UI 模板还会转发 Surface、焦点、前后台切换、布局方向和输入法变化。应用进程终止后计数归零。

## 从源码开发

在本仓库执行以下命令。也可用 `scoop install --path .` 安装本地版本，或用 `scoop uninstall scoop:scoop-android` 卸载。

```sh
scoop fmt . --check
scoop check . --release
scoop check . --tests --release
scoop test . --release
scoop build . --release -o target/scoop-android
python3 tests/cli.py
scoop pm package . --check
```

Cone 测试覆盖工作区选择、工程生成、构建参数和设备响应。macOS 和 Linux 上的 CLI 测试使用真实 PM 和模拟的 Gradle、adb 进程。手动验证时先用 `run` 启动刚创建的模板，保持设备解锁，再执行下面的命令。测试通过无障碍节点定位按钮，检查点击加一、前后台切换、Activity 重建后保留计数，以及进程重启后归零。

```sh
python3 tests/device.py --serial emulator-5554 --application-id dev.example.hello_scoop
python3 tests/device.py --serial emulator-5554 --application-id dev.example.gallery --template ui
```

## CI 和发布

[CI](.github/workflows/ci.yml) 在 Linux、macOS 和 Windows 检查子命令和模板。Linux 还会安装子命令、构建两个模板的 APK 和计数器 AAB，验证调试签名与 ZIP 对齐。独立作业从源码包生成 `registry-candidate`，在模拟 S3 上测试发布、重试和冲突。

[Release](.github/workflows/release.yml) 手动运行时只预演。正式发布推送与清单一致的标签，例如 `scoop/scoop-android/v0.2.0`。如果同一提交已通过 main CI，发布只需重建和检查候选包。只有推送标签才能上传到 Scoop Registry。

仓库 [Actions 变量](https://github.com/scoop-lang/scoop-android/settings/variables/actions) 为 `R2_ENDPOINT_URL`、`R2_BUCKET_NAME`。[Actions secrets](https://github.com/scoop-lang/scoop-android/settings/secrets/actions) 为 `R2_ACCESS_KEY_ID`、`R2_SECRET_ACCESS_KEY`。密钥为空或为 `REPLACE_ME` 时，`publish` 会在上传前停止。填好两项后重跑失败作业即可。

## 许可

Scoop 代码和工程模板采用 MIT 或 Apache-2.0 许可。CLI 的一部分来自 [scoop-hmos](https://github.com/scoop-lang/scoop-hmos)，Android UI 接入改自 [Scoop UI Gallery](https://github.com/scoop-lang/scoop-ui/tree/main/src/scoop.ui.component/examples/shadcn/android)。[Gradle Wrapper](templates/wrapper) 由 Gradle 9.3.1 生成，采用 Apache-2.0 许可。
