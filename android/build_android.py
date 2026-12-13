# -*- coding: utf-8 -*-
"""不依赖 Gradle：aapt2 + javac + d8 + zipalign + apksigner 手动打 APK"""
import glob
import io
import os
import re
import shutil
import subprocess
import sys
import zipfile

SDK = r'<android-sdk>'
PROJ = r'.'
APP = os.path.join(PROJ, 'app')
OUT = os.path.join(PROJ, 'out')
APK_DIR = r'.\apk'
SITE = r'.\site\index.html'
JAVA_HOME_HINT = r'C:\Program Files\Java'


def run(cmd, cwd=None):
    """沙箱里不能建管道，输出改走临时文件"""
    print('>', ' '.join(cmd[:4]), '...' if len(cmd) > 4 else '')
    log = os.path.join(OUT, '_step.log')
    with open(log, 'wb') as fh:
        p = subprocess.run(cmd, cwd=cwd, stdin=subprocess.DEVNULL,
                           stdout=fh, stderr=subprocess.STDOUT)
    out = open(log, 'rb').read().decode('utf-8', 'replace')
    if p.returncode != 0:
        print(out[-3000:])
        sys.exit('FAILED: ' + cmd[0] + ' rc=' + str(p.returncode))
    if out.strip():
        print(out.strip()[-1200:])
    return out


def latest(pattern):
    hits = sorted(glob.glob(os.path.join(SDK, pattern)))
    if not hits:
        sys.exit('missing SDK component: ' + pattern)
    return hits[-1]


BT = latest(r'build-tools\*')
PLATFORM = latest(r'platforms\android-*')
ANDROID_JAR = os.path.join(PLATFORM, 'android.jar')
TOOLS = {
    'aapt2': os.path.join(BT, 'aapt2.exe'),
    'zipalign': os.path.join(BT, 'zipalign.exe'),
    'apksigner': os.path.join(BT, 'apksigner.bat'),
}
D8 = os.path.join(BT, 'd8.bat')

os.makedirs(OUT, exist_ok=True)
os.makedirs(APK_DIR, exist_ok=True)
print('build-tools', BT)
print('platform', PLATFORM)

# 1) 把站点放进 assets
assets = os.path.join(APP, 'assets')
os.makedirs(assets, exist_ok=True)
shutil.copyfile(SITE, os.path.join(assets, 'index.html'))
print('assets index.html', os.path.getsize(os.path.join(assets, 'index.html')))

# 1.5) 每次清掉上次的编译产物，避免删掉的类还留在包里
for d in ('classes', 'dex'):
    p2 = os.path.join(OUT, d)
    if os.path.isdir(p2):
        shutil.rmtree(p2)
os.makedirs(os.path.join(OUT, 'classes'), exist_ok=True)
os.makedirs(os.path.join(OUT, 'dex'), exist_ok=True)

# 2) aapt2 编译资源
flat = os.path.join(OUT, 'res.zip')
run([TOOLS['aapt2'], 'compile', '--dir', os.path.join(APP, 'res'), '-o', flat])

# 3) aapt2 链接出基础 APK（含资源与 assets）
unsigned = os.path.join(OUT, 'base-unsigned.apk')
run([TOOLS['aapt2'], 'link', '-o', unsigned,
     '-I', ANDROID_JAR,
     '--manifest', os.path.join(APP, 'AndroidManifest.xml'),
     '-A', assets,
     '--min-sdk-version', '23', '--target-sdk-version', '34',
     '--version-code', '1', '--version-name', '1.0',
     flat])

# 4) javac
classes = os.path.join(OUT, 'classes')
os.makedirs(classes, exist_ok=True)
srcs = []
for root, _, files in os.walk(os.path.join(APP, 'java')):
    srcs += [os.path.join(root, f) for f in files if f.endswith('.java')]
run(['javac', '-encoding', 'UTF-8', '--release', '11', '-nowarn',
     '-classpath', ANDROID_JAR, '-d', classes] + srcs)

# 5) d8 → classes.dex
dexdir = os.path.join(OUT, 'dex')
os.makedirs(dexdir, exist_ok=True)
class_files = []
for root, _, files in os.walk(classes):
    class_files += [os.path.join(root, f) for f in files if f.endswith('.class')]
run([D8, '--release', '--min-api', '23', '--lib', ANDROID_JAR,
     '--output', dexdir] + class_files)

# 6) 把 dex 塞进 APK
merged = os.path.join(OUT, 'merged.apk')
with zipfile.ZipFile(unsigned) as zin, zipfile.ZipFile(merged, 'w', zipfile.ZIP_DEFLATED) as zout:
    for item in zin.infolist():
        zout.writestr(item, zin.read(item.filename))
    zout.write(os.path.join(dexdir, 'classes.dex'), 'classes.dex')
print('merged apk', os.path.getsize(merged))

# 7) zipalign + 签名
aligned = os.path.join(OUT, 'aligned.apk')
run([TOOLS['zipalign'], '-f', '-p', '4', merged, aligned])

def find_keytool():
    kt = shutil.which('keytool')
    if kt:
        return kt
    # java 可能只是 javapath 的转发器，真正的 JDK 在 java.home 里
    javahome = None
    try:
        log = os.path.join(OUT, '_java.log')
        with open(log, 'wb') as fh:
            subprocess.run(['java', '-XshowSettings:properties', '-version'],
                           stdin=subprocess.DEVNULL, stdout=fh, stderr=fh)
        text = open(log, 'rb').read().decode('utf-8', 'replace')
        for line in text.splitlines():
            if 'java.home' in line and '=' in line:
                javahome = line.split('=', 1)[1].strip()
    except Exception as exc:
        print('probe java.home failed:', exc)
    cands = []
    if javahome:
        cands.append(os.path.join(javahome, 'bin', 'keytool.exe'))
    java = shutil.which('java')
    if java:
        cands.append(os.path.join(os.path.dirname(os.path.realpath(java)), 'keytool.exe'))
    for c in cands:
        if os.path.exists(c):
            return c
    return None


ks = os.path.join(PROJ, 'debug.keystore')
if not os.path.exists(ks):
    keytool = find_keytool()
    if not keytool:
        sys.exit('keytool not found; set JAVA_HOME to a JDK')
    run([keytool, '-genkeypair', '-keystore', ks, '-alias', 'androiddebugkey',
         '-storepass', 'android', '-keypass', 'android', '-keyalg', 'RSA',
         '-keysize', '2048', '-validity', '10000',
         '-dname', 'CN=Android Debug,O=Android,C=US'])

# 文件名跟着 AndroidManifest 的 versionName 走
_mf = io.open(os.path.join(APP, 'AndroidManifest.xml'), encoding='utf-8').read()
_ver = re.search(r'android:versionName="([^"]+)"', _mf).group(1)
final = os.path.join(APK_DIR, 'zhongyao-review-%s.apk' % _ver)
run([TOOLS['apksigner'], 'sign', '--ks', ks, '--ks-pass', 'pass:android',
     '--key-pass', 'pass:android', '--out', final, aligned])
run([TOOLS['apksigner'], 'verify', '--print-certs', final])

# 8) 打点信息
run([TOOLS['aapt2'], 'dump', 'badging', final])
print('APK ->', final, os.path.getsize(final), 'bytes')
