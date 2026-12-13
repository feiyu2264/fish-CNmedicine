# 中药学（复习站 + 安卓离线包）

用《中药学（1）十四五更新课件》整理的复习资料站，手机端优先，包含 321 味药和 73 组药物对比。
纯静态：一个 `index.html` 打开就用；安卓版把这些内容打进 APK，不联网也能看。

- 网页版：<https://feiyu2264.github.io/fish-CNmedicine/>
- 安卓包：`apk/zhongyao-review-1.1.apk`（minSdk 23，包名 com.feiyu.zhongyao）
- 版本清单：`apk/version.json`，App 的「检查更新」读这个文件

## 功能

- 按章节 / 分类浏览，掌握、熟悉、了解三档筛选，全文搜索
- 「区分」视图：课件里的同异表与章末共性/个性表，药名可点进详情
- 详情页：定位、功效、应用（要点 + 配伍）、用法用量、使用注意，左右滑动换药
- App：右上角齿轮里显示版本号，可检查更新并自动下载安装

## 版本与更新

当前版本 **1.1**（versionCode 2）。网页版自带「下载 App」按钮，App 里右上角齿轮能看到版本号并点「检查更新」：
先读 `apk/version.json`（走 GitHub Pages，带时间戳防缓存），版本比当前高就下载安装包并拉起系统安装器。

发新版只要三步：改 `android/app/build.gradle` 里的 `versionName/versionCode`（在 `build_android.py` 顶部常量里）→ 重打 APK
→ 把 `apk/zhongyao-review-<新版本>.apk` 和 `apk/version.json` 一起推到 main。Pages 部署完成后 App 就能检测到。

## 目录

```
index.html      打包好的单文件页面（含数据）
apk/            安卓安装包与版本清单
src/            页面模板与数据生成脚本（extract / compare / build）
android/        安卓壳源码（WebView + 原生更新逻辑，无 Gradle 的手工构建脚本）
```

## 自己构建

```bash
cd src
python extract.py     # 课件 -> herbs.json（需要放好自己的课件目录）
python compare.py     # 课件 -> compare.json
python build.py       # -> index.html
cd ../android
python make_icons.py
python build_android.py   # 需要 android-sdk：build-tools 34.0.0 + platforms android-34
```

数据与文字均来自课件原文，未补充课件之外的内容。
