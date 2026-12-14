package com.feiyu.zhongyao;

import android.app.Activity;
import android.app.DownloadManager;
import android.content.Context;
import android.content.Intent;
import android.database.Cursor;
import android.net.Uri;
import android.os.Environment;
import android.os.Handler;
import android.os.Looper;
import android.webkit.JavascriptInterface;
import android.webkit.WebView;

import org.json.JSONObject;

import java.io.ByteArrayOutputStream;
import java.io.InputStream;
import java.net.HttpURLConnection;
import java.net.URL;

/**
 * 页面 ↔ 原生：详情页状态、检查更新、下载并安装新版本。
 *
 * 注意：这版 d8(8.2.2) 处理匿名内部类会崩，所以下面所有回调都是具名类。
 */
public class AppBridge {

    static final int VERSION_CODE = 17;
    static final String VERSION_NAME = "1.8.5";
    static final String VERSION_URL =
            "https://feiyu2264.github.io/fish-CNmedicine/apk/version.json";

    public volatile boolean open = false;

    private final Activity host;
    private final WebView web;
    private final Handler main = new Handler(Looper.getMainLooper());

    public AppBridge(Activity host, WebView web) {
        this.host = host;
        this.web = web;
    }

    @JavascriptInterface
    public void setOpen(boolean value) {
        this.open = value;
    }

    @JavascriptInterface
    public void checkUpdate() {
        new Thread(new CheckTask(this)).start();
    }

    @JavascriptInterface
    public void installApk(String url) {
        new Thread(new DownloadTask(this, url)).start();
    }

    void postJs(final String js) {
        main.post(new JsRunner(this, js));
    }

    void postToast(final String text) {
        main.post(new ToastRunner(this, text));
    }

    Activity activity() { return host; }
    Context context() { return host; }
    WebView webView() { return web; }

    /** 后台线程：拉 version.json */
    static class CheckTask implements Runnable {
        private final AppBridge b;
        CheckTask(AppBridge b) { this.b = b; }

        @Override public void run() {
            String result;
            try {
                URL u = new URL(VERSION_URL + "?t=" + System.currentTimeMillis());
                HttpURLConnection c = (HttpURLConnection) u.openConnection();
                c.setConnectTimeout(8000);
                c.setReadTimeout(8000);
                c.setRequestProperty("Cache-Control", "no-cache");
                c.setRequestProperty("Accept-Encoding", "gzip");
                InputStream in = c.getInputStream();
                if ("gzip".equalsIgnoreCase(c.getContentEncoding())) {
                    in = new java.util.zip.GZIPInputStream(in);
                }
                ByteArrayOutputStream bo = new ByteArrayOutputStream();
                byte[] buf = new byte[4096];
                int n;
                while ((n = in.read(buf)) > 0) bo.write(buf, 0, n);
                in.close();
                c.disconnect();
                String body = bo.toString("UTF-8");
                if (body.length() > 0 && body.charAt(0) == '\uFEFF') body = body.substring(1);
                JSONObject o = new JSONObject(body.trim());
                result = "{\"versionCode\":" + o.optInt("versionCode", 0)
                        + ",\"versionName\":" + JSONObject.quote(o.optString("versionName", ""))
                        + ",\"url\":" + JSONObject.quote(o.optString("url", ""))
                        + ",\"notes\":" + JSONObject.quote(o.optString("notes", ""))
                        + ",\"current\":" + VERSION_CODE + "}";
            } catch (Exception e) {
                result = "{\"error\":" + JSONObject.quote(String.valueOf(e.getMessage())) + "}";
            }
            b.postJs("window.__onUpdateInfo && window.__onUpdateInfo(" + result + ")");
        }
    }

    /** 后台线程：用系统下载器拉 APK，轮询到完成后请求安装 */
    static class DownloadTask implements Runnable {
        private final AppBridge b;
        private final String url;
        DownloadTask(AppBridge b, String url) { this.b = b; this.url = url; }

        @Override public void run() {
            try {
                DownloadManager dm = (DownloadManager) b.context()
                        .getSystemService(Context.DOWNLOAD_SERVICE);
                DownloadManager.Request req = new DownloadManager.Request(Uri.parse(url));
                req.setTitle("中药学新版本");
                req.setDescription("正在下载更新");
                req.setNotificationVisibility(
                        DownloadManager.Request.VISIBILITY_VISIBLE_NOTIFY_COMPLETED);
                req.setDestinationInExternalFilesDir(b.context(),
                        Environment.DIRECTORY_DOWNLOADS, "zhongyao-update.apk");
                long id = dm.enqueue(req);
                b.postToast("开始下载更新");

                for (int i = 0; i < 180; i++) {
                    Thread.sleep(1000);
                    Cursor cur = dm.query(new DownloadManager.Query().setFilterById(id));
                    if (cur == null) continue;
                    boolean moved = cur.moveToFirst();
                    int status = moved ? cur.getInt(cur.getColumnIndexOrThrow(DownloadManager.COLUMN_STATUS)) : -1;
                    cur.close();
                    if (status == DownloadManager.STATUS_SUCCESSFUL) {
                        Uri apk = dm.getUriForDownloadedFile(id);
                        if (apk != null) {
                            b.main.post(new InstallRunner(b, apk));
                            return;
                        }
                        b.postToast("下载完成但取不到文件");
                        return;
                    }
                    if (status == DownloadManager.STATUS_FAILED) {
                        b.postToast("下载失败，请检查网络");
                        return;
                    }
                }
                b.postToast("下载超时");
            } catch (Exception e) {
                b.postToast("下载出错：" + e.getMessage());
            }
        }
    }

    /** 主线程：跳到系统安装器 */
    static class InstallRunner implements Runnable {
        private final AppBridge b;
        private final Uri apk;
        InstallRunner(AppBridge b, Uri apk) { this.b = b; this.apk = apk; }

        @Override public void run() {
            try {
                if (android.os.Build.VERSION.SDK_INT >= 26
                        && !b.activity().getPackageManager().canRequestPackageInstalls()) {
                    b.postToast("请允许本应用安装未知来源应用后再更新");
                }
                Intent i = new Intent(Intent.ACTION_VIEW);
                i.setDataAndType(apk, "application/vnd.android.package-archive");
                i.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);
                i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
                b.activity().startActivity(i);
                b.postToast("下载完成，按提示安装");
            } catch (Exception e) {
                b.postToast("无法打开安装器：" + e.getMessage());
            }
        }
    }

    static class JsRunner implements Runnable {
        private final AppBridge b;
        private final String js;
        JsRunner(AppBridge b, String js) { this.b = b; this.js = js; }

        @Override public void run() {
            if (b.webView() == null) return;
            b.webView().evaluateJavascript(js, null);
        }
    }

    static class ToastRunner implements Runnable {
        private final AppBridge b;
        private final String text;
        ToastRunner(AppBridge b, String text) { this.b = b; this.text = text; }

        @Override public void run() {
            if (b.activity() == null) return;
            android.widget.Toast.makeText(b.activity(), text, android.widget.Toast.LENGTH_SHORT).show();
            b.postJs("window.__onUpdateState && window.__onUpdateState(" + JSONObject.quote(text) + ", false)");
        }
    }
}
