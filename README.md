# 中药学（复习站 + 安卓离线包）

用《中药学（1）十四五更新课件》整理的复习资料站，手机端优先，包含 321 味药和 73 组药物对比。
纯静态：一个 `index.html` 打开就用；安卓版把这些内容打进 APK，不联网也能看。

- 网页版：<https://feiyu2264.github.io/fish-CNmedicine/>
- 安卓包：`apk/zhongyao-latest.apk`（固定文件名，最新版永远是它；minSdk 23，包名 com.feiyu.zhongyao）
- 版本清单：`apk/version.json`，App 的「检查更新」读这个文件

## 功能

- 按章节 / 分类浏览，掌握、熟悉、了解三档筛选，全文搜索
- 「区分」视图：课件里的同异表与章末共性/个性表，药名可点进详情
- 详情页：定位、功效、应用（要点 + 配伍）、用法用量、使用注意，向左滑切下一味、向右滑切上一味（平移过渡）
- App：右上角齿轮里显示版本号，可检查更新并自动下载安装

## 更新一版

1. 改内容 → `cd src && python build.py`
2. 打新包：改 `android/app/AndroidManifest.xml` 的 versionName/versionCode 和
   `android/java/com/feiyu/zhongyao/AppBridge.java` 里的同名常量 → `python build_android.py`
3. 把新包覆盖成 `apk/zhongyao-latest.apk`，并把 `apk/version.json` 的 versionCode/versionName 改成一样
4. 一次 commit 推上去，Pages 部署完成后 App 里「检查更新」即可拉到

> version.json 的数字必须和 APK 里的一致，否则会一直提示更新或一直说已是最新。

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
