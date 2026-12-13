// 中药学管理工具 —— Windows 桌面端（.NET Framework 4.8 / WinForms，单文件编译）
// 编译：csc.exe /target:winexe /r:System.dll ... AdminTool.cs
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.Net;
using System.Net.Sockets;
using System.Text;
using System.Threading;
using System.Web.Script.Serialization;
using System.Windows.Forms;
using Microsoft.Win32;

namespace ZhongyaoAdmin
{
    // ---------------- 配置 ----------------
    static class Cfg
    {
        public static string Dir = null;

        // 依次尝试：%APPDATA%\ZhongyaoAdmin → exe 同级 data → %TEMP%\ZhongyaoAdmin
        public static void InitDir()
        {
            if (Dir != null) return;
            var cands = new List<string>();
            cands.Add(Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData), "ZhongyaoAdmin"));
            cands.Add(Path.Combine(Path.GetDirectoryName(System.Reflection.Assembly.GetExecutingAssembly().Location), "data"));
            cands.Add(Path.Combine(Path.GetTempPath(), "ZhongyaoAdmin"));
            foreach (var c in cands)
            {
                try
                {
                    Directory.CreateDirectory(c);
                    var probe = Path.Combine(c, ".w");
                    File.WriteAllText(probe, "1");
                    File.Delete(probe);
                    Dir = c;
                    return;
                }
                catch { }
            }
            Dir = cands[cands.Count - 1];
        }
        public static string CfgPath { get { return Path.Combine(Dir, "config.json"); } }
        public static string DataPath { get { return Path.Combine(Dir, "data.json"); } }

        public static string Repo = "feiyu2264/fish-CNmedicine";
        public static string Token = "";
        public static int Port = 8787;
        public static bool EnableServer = true;
        public static string ApiBase = "";     // App 实际访问的公网地址，可留空自动用本机地址
        public static string PublicApi = "";   // 手工填写的对外地址（例如 http://1.2.3.4:8787）

        public static void Load()
        {
            InitDir();
            try
            {
                if (!File.Exists(CfgPath)) return;
                var d = Json.Obj(File.ReadAllText(CfgPath, Encoding.UTF8));
                Repo = Json.Str(d, "repo", Repo);
                Token = Json.Str(d, "token", Token);
                Port = (int)Json.Num(d, "port", Port);
                EnableServer = Json.Bool(d, "enableServer", EnableServer);
                PublicApi = Json.Str(d, "publicApi", PublicApi);
            }
            catch { }
        }

        public static void Save()
        {
            Directory.CreateDirectory(Dir);
            var d = new Dictionary<string, object>();
            d["repo"] = Repo; d["token"] = Token; d["port"] = Port;
            d["enableServer"] = EnableServer; d["publicApi"] = PublicApi;
            File.WriteAllText(CfgPath, Json.Pretty(d), Encoding.UTF8);
        }
    }

    // ---------------- 极简 JSON 助手 ----------------
    static class Json
    {
        static readonly JavaScriptSerializer S = new JavaScriptSerializer { MaxJsonLength = int.MaxValue };

        public static object Parse(string s) { return S.DeserializeObject(s); }

        public static System.Collections.IList AsList(object o)
        {
            if (o == null) return new object[0];
            var l = o as System.Collections.IList;
            return l ?? (System.Collections.IList)new object[0];
        }

        public static Dictionary<string, object> Obj(string s)
        {
            var o = S.DeserializeObject(s) as Dictionary<string, object>;
            return o ?? new Dictionary<string, object>();
        }

        public static string Str(Dictionary<string, object> d, string k, string def)
        {
            object v; if (d != null && d.TryGetValue(k, out v) && v != null) return Convert.ToString(v);
            return def;
        }

        public static double Num(Dictionary<string, object> d, string k, double def)
        {
            object v; if (d != null && d.TryGetValue(k, out v) && v != null)
            { double n; if (double.TryParse(Convert.ToString(v), out n)) return n; }
            return def;
        }

        public static bool Bool(Dictionary<string, object> d, string k, bool def)
        {
            object v; if (d != null && d.TryGetValue(k, out v) && v != null)
            { bool b; if (bool.TryParse(Convert.ToString(v), out b)) return b; }
            return def;
        }

        public static string Dump(object o) { return S.Serialize(o); }
        public static string Pretty(object o) { return S.Serialize(o); }
    }

    // ---------------- 数据模型 ----------------
    class Install { public string Iid; public string First; public string Last; public string Ver; }
    class Feedback { public string Id; public string Ts; public string Name; public string Contact; public string Content; public string Ver; public string Device; public bool Read; }
    class Anno { public string Id; public string Title; public string Body; public string CreatedAt; public bool Published; }

    class Store
    {
        public List<Install> Installs = new List<Install>();
        public List<Feedback> Feeds = new List<Feedback>();
        public List<Anno> Annos = new List<Anno>();
        static readonly object Lock = new object();

        public static Store Load()
        {
            var st = new Store();
            try
            {
                if (!File.Exists(Cfg.DataPath)) return st;
                var root = Json.Obj(File.ReadAllText(Cfg.DataPath, Encoding.UTF8));
                object v;
                if (root.TryGetValue("installs", out v))
                    foreach (var i in Json.AsList(v))
                    {
                        var d = i as Dictionary<string, object>; if (d == null) continue;
                        st.Installs.Add(new Install { Iid = Json.Str(d, "iid", ""), First = Json.Str(d, "first", ""), Last = Json.Str(d, "last", ""), Ver = Json.Str(d, "ver", "") });
                    }
                if (root.TryGetValue("feedbacks", out v))
                    foreach (var i in Json.AsList(v))
                    {
                        var d = i as Dictionary<string, object>; if (d == null) continue;
                        st.Feeds.Add(new Feedback
                        {
                            Id = Json.Str(d, "id", ""), Ts = Json.Str(d, "ts", ""), Name = Json.Str(d, "name", ""),
                            Contact = Json.Str(d, "contact", ""), Content = Json.Str(d, "content", ""),
                            Ver = Json.Str(d, "ver", ""), Device = Json.Str(d, "device", ""),
                            Read = Json.Bool(d, "read", false)
                        });
                    }
                if (root.TryGetValue("announcements", out v))
                    foreach (var i in Json.AsList(v))
                    {
                        var d = i as Dictionary<string, object>; if (d == null) continue;
                        st.Annos.Add(new Anno
                        {
                            Id = Json.Str(d, "id", ""), Title = Json.Str(d, "title", ""), Body = Json.Str(d, "body", ""),
                            CreatedAt = Json.Str(d, "createdAt", ""), Published = Json.Bool(d, "published", false)
                        });
                    }
            }
            catch { }
            return st;
        }

        public void Save()
        {
            lock (Lock)
            {
                Cfg.InitDir();
                Directory.CreateDirectory(Cfg.Dir);
                var inst = new List<object>();
                foreach (var x in Installs) inst.Add(new Dictionary<string, object> { { "iid", x.Iid }, { "first", x.First }, { "last", x.Last }, { "ver", x.Ver } });
                var fd = new List<object>();
                foreach (var x in Feeds) fd.Add(new Dictionary<string, object> { { "id", x.Id }, { "ts", x.Ts }, { "name", x.Name }, { "contact", x.Contact }, { "content", x.Content }, { "ver", x.Ver }, { "device", x.Device }, { "read", x.Read } });
                var an = new List<object>();
                foreach (var x in Annos) an.Add(new Dictionary<string, object> { { "id", x.Id }, { "title", x.Title }, { "body", x.Body }, { "createdAt", x.CreatedAt }, { "published", x.Published } });
                var root = new Dictionary<string, object> { { "installs", inst }, { "feedbacks", fd }, { "announcements", an } };
                var tmp = Cfg.DataPath + ".tmp";
                File.WriteAllText(tmp, Json.Dump(root), Encoding.UTF8);
                if (File.Exists(Cfg.DataPath)) File.Delete(Cfg.DataPath);
                File.Move(tmp, Cfg.DataPath);
            }
        }

        public Install Ping(string iid, string ver)
        {
            lock (Lock)
            {
                var now = DateTime.Now.ToString("yyyy-MM-dd HH:mm:ss");
                var hit = Installs.Find(x => x.Iid == iid);
                if (hit == null) { hit = new Install { Iid = iid, First = now }; Installs.Add(hit); }
                hit.Last = now; hit.Ver = ver;
                return hit;
            }
        }

        public int TodayNew()
        {
            var today = DateTime.Now.ToString("yyyy-MM-dd");
            int n = 0;
            foreach (var x in Installs) if (x.First != null && x.First.StartsWith(today)) n++;
            return n;
        }
    }

    // ---------------- 本地 HTTP 服务（App 上报 / 收反馈 / 发公告） ----------------
    // 用 TcpListener 手写极简 HTTP：不需要管理员权限，也不用 netsh urlacl
    class AdminServer
    {
        TcpListener _l;
        Thread _t;
        public string LastError = "";
        public bool Running { get { return _l != null; } }

        public bool Start(int port)
        {
            Stop();
            try
            {
                _l = new TcpListener(System.Net.IPAddress.Any, port);
                _l.ExclusiveAddressUse = true;
                _l.Start();
                _t = new Thread(Loop) { IsBackground = true };
                _t.Start();
                LastError = "";
                return true;
            }
            catch (Exception e)
            {
                LastError = e.Message;
                _l = null;
                return false;
            }
        }

        public void Stop()
        {
            try { if (_l != null) _l.Stop(); } catch { }
            _l = null;
        }

        void Loop()
        {
            var listener = _l;
            while (true)
            {
                TcpClient c;
                try { c = listener.AcceptTcpClient(); }
                catch { return; }
                var th = new Thread(delegate (object o) { HandleClient((TcpClient)o); }) { IsBackground = true };
                th.Start(c);
            }
        }

        static string Esc(string s)
        {
            if (s == null) return "";
            return s.Replace("\\", "\\\\").Replace("\"", "\\\"").Replace("\r", " ").Replace("\n", " ");
        }

        static void Dbg(string msg)
        {
            try
            {
                File.AppendAllText(Path.Combine(Path.GetTempPath(), "zy-admin-debug.log"),
                    DateTime.Now.ToString("HH:mm:ss.fff") + " " + msg + Environment.NewLine, Encoding.UTF8);
            }
            catch { }
        }

        void HandleClient(TcpClient c)
        {
            try
            {
                c.NoDelay = true;
                c.ReceiveTimeout = 15000;
                var ns = c.GetStream();

                // 1) 读满 HTTP 头部
                var ms = new MemoryStream();
                var buf = new byte[4096];
                int hdrEnd = -1;
                while (ms.Length < 65536)
                {
                    int n = ns.Read(buf, 0, buf.Length);
                    if (n <= 0) break;
                    ms.Write(buf, 0, n);
                    var sofar = Encoding.UTF8.GetString(ms.ToArray());
                    hdrEnd = sofar.IndexOf("\r\n\r\n", StringComparison.Ordinal);
                    if (hdrEnd >= 0) break;
                }
                if (ms.Length == 0) { c.Close(); return; }

                var all = Encoding.UTF8.GetString(ms.ToArray());
                if (hdrEnd < 0) { Write(c, "{\"ok\":false,\"error\":\"bad request\"}"); return; }
                var header = all.Substring(0, hdrEnd);
                var body = all.Substring(hdrEnd + 4);

                // 2) 解析请求行与 Content-Length
                var lines = header.Split('\n');
                var reqLine = lines[0].Trim();
                var parts = reqLine.Split(' ');
                string method = parts.Length > 0 ? parts[0].ToUpperInvariant() : "GET";
                string path = parts.Length > 1 ? parts[1] : "/";
                string query = "";
                var qi = path.IndexOf('?');
                if (qi >= 0) { query = path.Substring(qi + 1); path = path.Substring(0, qi); }
                path = path.TrimEnd('/');
                if (path.Length == 0) path = "/";

                int contentLen = 0;
                foreach (var ln in lines)
                {
                    var t = ln.Trim();
                    if (t.ToLowerInvariant().StartsWith("content-length:"))
                        int.TryParse(t.Substring(15).Trim(), out contentLen);
                }

                // 3) 补齐 body（Content-Length 以字节计，按 UTF-8 折算）
                while (Encoding.UTF8.GetByteCount(body) < contentLen)
                {
                    int n = ns.Read(buf, 0, buf.Length);
                    if (n <= 0) break;
                    body += Encoding.UTF8.GetString(buf, 0, n);
                }

                Dbg("REQ " + method + " " + path + " len=" + contentLen + " got=" + body.Length);
                var resp = Route(method, path, query, body);
                Dbg("RESP " + resp.Length);
                Write(c, resp);
            }
            catch (Exception ex)
            {
                Dbg("ERR " + ex.GetType().Name + " :: " + ex.Message);
                try { c.Close(); } catch { }
            }
        }

        static void Write(TcpClient c, string json)
        {
            var bodyBytes = Encoding.UTF8.GetBytes(json ?? "");
            var head = "HTTP/1.1 200 OK\r\n"
                     + "Content-Type: application/json; charset=utf-8\r\n"
                     + "Access-Control-Allow-Origin: *\r\n"
                     + "Access-Control-Allow-Headers: Content-Type\r\n"
                     + "Access-Control-Allow-Methods: GET,POST,OPTIONS\r\n"
                     + "Content-Length: " + bodyBytes.Length + "\r\n"
                     + "Connection: close\r\n\r\n";
            var ns = c.GetStream();
            var hb = Encoding.ASCII.GetBytes(head);
            ns.Write(hb, 0, hb.Length);
            ns.Write(bodyBytes, 0, bodyBytes.Length);
            ns.Flush();
            try { c.Close(); } catch { }
        }

        static string Route(string method, string path, string query, string body)
        {
            if (method == "OPTIONS") return "{\"ok\":true}";
            if (path == "/health") return "{\"ok\":true,\"app\":\"zhongyao-admin\"}";

            if (path == "/api/ping")
            {
                var iid = Q(query, "iid");
                var ver = Q(query, "v");
                if (iid.Length < 6) return "{\"ok\":false,\"error\":\"iid required\"}";
                var st = Store.Load();
                st.Ping(iid, ver);
                st.Save();
                return "{\"ok\":true}";
            }

            if (path == "/api/feedback" && method == "POST")
            {
                Dictionary<string, object> d;
                try { d = Json.Obj(body); } catch { d = new Dictionary<string, object>(); }
                var content = Json.Str(d, "content", "");
                if (content.Trim().Length == 0) return "{\"ok\":false,\"error\":\"content empty\"}";
                var st = Store.Load();
                var item = new Feedback
                {
                    Id = Guid.NewGuid().ToString("N").Substring(0, 12),
                    Ts = DateTime.Now.ToString("yyyy-MM-dd HH:mm:ss"),
                    Name = Json.Str(d, "name", ""),
                    Contact = Json.Str(d, "contact", ""),
                    Content = content,
                    Ver = Json.Str(d, "ver", ""),
                    Device = Json.Str(d, "device", ""),
                    Read = false
                };
                st.Feeds.Add(item);
                st.Save();
                return "{\"ok\":true,\"id\":\"" + item.Id + "\"}";
            }

            if (path == "/api/announcements")
            {
                var st = Store.Load();
                var list = new List<object>();
                foreach (var a in st.Annos)
                    if (a.Published)
                        list.Add(new Dictionary<string, object> {
                            { "id", a.Id }, { "title", a.Title }, { "body", a.Body }, { "createdAt", a.CreatedAt } });
                return Json.Dump(new Dictionary<string, object> { { "ok", true }, { "items", list } });
            }

            return "{\"ok\":false,\"error\":\"not found\"}";
        }

        static string Q(string q, string key)
        {
            if (string.IsNullOrEmpty(q)) return "";
            foreach (var kv in q.Split('&'))
            {
                var i = kv.IndexOf('=');
                if (i > 0 && kv.Substring(0, i) == key) return Uri.UnescapeDataString(kv.Substring(i + 1));
            }
            return "";
        }
    }

    // ---------------- GitHub 读写 ----------------
    static class GitHub
    {
        public static string Get(string url)
        {
            var req = (HttpWebRequest)WebRequest.Create(url);
            req.Proxy = null;
            req.UserAgent = "zhongyao-admin";
            req.Timeout = 20000;
            if (Cfg.Token.Length > 0) req.Headers["Authorization"] = "Bearer " + Cfg.Token;
            req.Headers["Accept"] = "application/vnd.github+json";
            using (var r = (HttpWebResponse)req.GetResponse())
            using (var s = new StreamReader(r.GetResponseStream(), Encoding.UTF8))
                return s.ReadToEnd();
        }

        /* 读取所有 release 的下载量：assets[].download_count */
        public static List<Dictionary<string, object>> Releases(out string err)
        {
            err = "";
            var rows = new List<Dictionary<string, object>>();
            try
            {
                var arr = Json.AsList(Json.Parse(Get("https://api.github.com/repos/" + Cfg.Repo + "/releases?per_page=50")));
                foreach (var it in arr)
                    {
                        var rel = it as Dictionary<string, object>; if (rel == null) continue;
                        long total = 0; int assets = 0;
                        if (rel.ContainsKey("assets"))
                            foreach (var a in Json.AsList(rel["assets"]))
                            {
                                var ad = a as Dictionary<string, object>; if (ad == null) continue;
                                total += (long)Json.Num(ad, "download_count", 0); assets++;
                            }
                        var row = new Dictionary<string, object>();
                        row["tag"] = Json.Str(rel, "tag_name", "");
                        row["name"] = Json.Str(rel, "name", "");
                        row["at"] = Json.Str(rel, "published_at", "");
                        row["downloads"] = total;
                        row["assets"] = assets;
                        rows.Add(row);
                    }
            }
            catch (Exception e) { err = e.Message; }
            return rows;
        }

        /* 把一个文件写到仓库（Contents API） */
        public static bool PutFile(string path, string content, string message, out string err)
        {
            err = "";
            if (Cfg.Token.Length == 0) { err = "未配置 GitHub Token"; return false; }
            try
            {
                string sha = null;
                try
                {
                    var cur = Json.Obj(Get("https://api.github.com/repos/" + Cfg.Repo + "/contents/" + path));
                    sha = Json.Str(cur, "sha", null);
                }
                catch { }
                var body = new Dictionary<string, object>();
                body["message"] = message;
                body["content"] = Convert.ToBase64String(Encoding.UTF8.GetBytes(content));
                body["branch"] = "main";
                if (!string.IsNullOrEmpty(sha)) body["sha"] = sha;
                var data = Encoding.UTF8.GetBytes(Json.Dump(body));
                var req = (HttpWebRequest)WebRequest.Create("https://api.github.com/repos/" + Cfg.Repo + "/contents/" + path);
                req.Proxy = null;
                req.Method = "PUT";
                req.UserAgent = "zhongyao-admin";
                req.ContentType = "application/json";
                req.Headers["Authorization"] = "Bearer " + Cfg.Token;
                req.Headers["Accept"] = "application/vnd.github+json";
                req.ContentLength = data.Length;
                using (var st = req.GetRequestStream()) st.Write(data, 0, data.Length);
                using (var r = (HttpWebResponse)req.GetResponse()) { }
                return true;
            }
            catch (Exception e) { err = e.Message; return false; }
        }
    }

    // ---------------- 主窗口 ----------------
    class MainForm : Form
    {
        Store _store = Store.Load();
        AdminServer _server = new AdminServer();

        Label _lInstall = new Label(), _lToday = new Label(), _lFeed = new Label(), _lAnno = new Label(), _lServer = new Label(), _lDl = new Label();
        ListView _lvFeed = new ListView();
        ListView _lvDl = new ListView();
        TextBox _tbTitle = new TextBox(), _tbBody = new TextBox();
        ListView _lvAnno = new ListView();
        TextBox _tbToken = new TextBox(), _tbRepo = new TextBox(), _tbPort = new TextBox(), _tbPublic = new TextBox();
        CheckBox _ckServer = new CheckBox();
        TabControl _tabs = new TabControl();
        TextBox _tbLog = new TextBox();

        public MainForm()
        {
            Text = "中药学管理工具 1.0";
            Size = new Size(980, 700);
            StartPosition = FormStartPosition.CenterScreen;
            Font = new Font("Microsoft YaHei UI", 9f);
            BackColor = Color.FromArgb(246, 247, 249);

            _tabs.Dock = DockStyle.Fill;
            BuildOverview();
            BuildFeedback();
            BuildAnno();
            BuildLog();
            BuildSettings();
            Controls.Add(_tabs);

            Load += delegate
            {
                RefreshOverview();
                RefreshFeedback();
                RefreshAnno();
                if (Cfg.EnableServer) StartServer();
            };
            FormClosing += delegate { _server.Stop(); };
        }

        static Label Title(string s)
        {
            return new Label { Text = s, AutoSize = true, Font = new Font("Microsoft YaHei UI", 11f, FontStyle.Bold), Margin = new Padding(0, 0, 0, 8) };
        }

        static Label Big(Label l)
        {
            l.AutoSize = false; l.Size = new Size(210, 84); l.TextAlign = ContentAlignment.MiddleCenter;
            l.BackColor = Color.White; l.BorderStyle = BorderStyle.FixedSingle;
            l.Font = new Font("Microsoft YaHei UI", 18f, FontStyle.Bold);
            l.ForeColor = Color.FromArgb(31, 107, 79);
            return l;
        }

        void BuildOverview()
        {
            var p = new TabPage("概览") { BackColor = Color.FromArgb(246, 247, 249) };
            var flow = new FlowLayoutPanel { Dock = DockStyle.Top, Height = 200, Padding = new Padding(16), AutoScroll = true };
            flow.Controls.Add(Title("数据概览"));
            Big(_lInstall); Big(_lToday); Big(_lFeed); Big(_lAnno);
            flow.Controls.Add(_lInstall); flow.Controls.Add(_lToday); flow.Controls.Add(_lFeed); flow.Controls.Add(_lAnno);
            var btn = new Button { Text = "刷新", Width = 96, Height = 30, Margin = new Padding(16, 8, 0, 0) };
            btn.Click += delegate { RefreshOverview(); RefreshDl(); };
            flow.Controls.Add(btn);
            var btnDl = new Button { Text = "拉取下载统计(GitHub)", Width = 180, Height = 30, Margin = new Padding(8, 8, 0, 0) };
            btnDl.Click += delegate { RefreshDl(); };
            flow.Controls.Add(btnDl);

            _lServer.AutoSize = true; _lServer.Margin = new Padding(16, 8, 0, 0);
            _lServer.Text = "服务未启动";
            flow.Controls.Add(_lServer);

            _lvDl.Dock = DockStyle.Fill; _lvDl.View = View.Details; _lvDl.FullRowSelect = true;
            _lvDl.Columns.Add("版本", 120); _lvDl.Columns.Add("名称", 260); _lvDl.Columns.Add("发布时间", 180); _lvDl.Columns.Add("下载次数", 100); _lvDl.Columns.Add("附件数", 80);
            var box = new Panel { Dock = DockStyle.Fill, Padding = new Padding(16, 8, 16, 16) };
            box.Controls.Add(_lvDl);
            p.Controls.Add(box);
            p.Controls.Add(flow);
            _tabs.TabPages.Add(p);
        }

        void BuildFeedback()
        {
            var p = new TabPage("反馈") { BackColor = Color.FromArgb(246, 247, 249) };
            var bar = new FlowLayoutPanel { Dock = DockStyle.Top, Height = 52, Padding = new Padding(16, 10, 16, 6) };
            var b1 = new Button { Text = "刷新", Width = 80, Height = 30 };
            b1.Click += delegate { RefreshFeedback(); };
            var b2 = new Button { Text = "标记已读", Width = 96, Height = 30 };
            b2.Click += delegate
            {
                foreach (ListViewItem it in _lvFeed.SelectedItems)
                {
                    var f = _store.Feeds.Find(x => x.Id == it.Tag as string);
                    if (f != null) f.Read = true;
                }
                _store.Save(); RefreshFeedback();
            };
            var b3 = new Button { Text = "导出 CSV", Width = 96, Height = 30 };
            b3.Click += delegate { ExportFeed(); };
            var b4 = new Button { Text = "时间倒序/正序", Width = 130, Height = 30 };
            b4.Click += delegate { _feedDesc = !_feedDesc; RefreshFeedback(); };
            bar.Controls.Add(b1); bar.Controls.Add(b2); bar.Controls.Add(b3); bar.Controls.Add(b4);

            _lvFeed.Dock = DockStyle.Fill; _lvFeed.View = View.Details; _lvFeed.FullRowSelect = true;
            _lvFeed.Columns.Add("时间", 160); _lvFeed.Columns.Add("版本", 80); _lvFeed.Columns.Add("内容", 460);
            _lvFeed.Columns.Add("联系", 110); _lvFeed.Columns.Add("设备", 120); _lvFeed.Columns.Add("状态", 60);
            _lvFeed.DoubleClick += delegate { ShowFeed(); };
            var box = new Panel { Dock = DockStyle.Fill, Padding = new Padding(16, 8, 16, 16) };
            box.Controls.Add(_lvFeed);
            p.Controls.Add(box); p.Controls.Add(bar);
            _tabs.TabPages.Add(p);
        }

        bool _feedDesc = true;

        void BuildAnno()
        {
            var p = new TabPage("公告") { BackColor = Color.FromArgb(246, 247, 249) };
            var top = new Panel { Dock = DockStyle.Top, Height = 250, Padding = new Padding(16, 12, 16, 8) };
            var l1 = new Label { Text = "标题", AutoSize = true, Location = new Point(16, 12) };
            _tbTitle.Location = new Point(16, 34); _tbTitle.Width = 520;
            var l2 = new Label { Text = "正文", AutoSize = true, Location = new Point(16, 66) };
            _tbBody.Location = new Point(16, 88); _tbBody.Width = 900; _tbBody.Height = 96; _tbBody.Multiline = true; _tbBody.ScrollBars = ScrollBars.Vertical;
            var bPub = new Button { Text = "发布公告", Width = 120, Height = 32, Location = new Point(16, 196) };
            bPub.Click += delegate { PublishAnno(); };
            var bOff = new Button { Text = "下线选中公告", Width = 130, Height = 32, Location = new Point(148, 196) };
            bOff.Click += delegate { OfflineAnno(); };
            var hint = new Label { AutoSize = true, Location = new Point(292, 202), ForeColor = Color.Gray,
                Text = "发布后写入仓库 data/announcements.json，App 启动时拉取，弹过一次就不再弹" };
            top.Controls.Add(l1); top.Controls.Add(_tbTitle); top.Controls.Add(l2); top.Controls.Add(_tbBody);
            top.Controls.Add(bPub); top.Controls.Add(bOff); top.Controls.Add(hint);

            _lvAnno.Dock = DockStyle.Fill; _lvAnno.View = View.Details; _lvAnno.FullRowSelect = true;
            _lvAnno.Columns.Add("发布时间", 160); _lvAnno.Columns.Add("标题", 260); _lvAnno.Columns.Add("正文", 420); _lvAnno.Columns.Add("状态", 80);
            var box = new Panel { Dock = DockStyle.Fill, Padding = new Padding(16, 8, 16, 16) };
            box.Controls.Add(_lvAnno);
            p.Controls.Add(box); p.Controls.Add(top);
            _tabs.TabPages.Add(p);
        }

        void BuildLog()
        {
            var p = new TabPage("日志") { BackColor = Color.FromArgb(246, 247, 249) };
            var bar = new FlowLayoutPanel { Dock = DockStyle.Top, Height = 52, Padding = new Padding(16, 10, 16, 6) };
            var b1 = new Button { Text = "刷新历史（公告 + 版本更新）", Width = 240, Height = 30 };
            b1.Click += delegate { RefreshLog(); };
            bar.Controls.Add(b1);
            _tbLog.Dock = DockStyle.Fill; _tbLog.Multiline = true; _tbLog.ScrollBars = ScrollBars.Both;
            _tbLog.ReadOnly = true; _tbLog.Font = new Font("Consolas", 10f);
            _tbLog.BackColor = Color.White;
            var box = new Panel { Dock = DockStyle.Fill, Padding = new Padding(16, 8, 16, 16) };
            box.Controls.Add(_tbLog);
            p.Controls.Add(box); p.Controls.Add(bar);
            _tabs.TabPages.Add(p);
        }

        void BuildSettings()
        {
            var p = new TabPage("设置") { BackColor = Color.FromArgb(246, 247, 249), AutoScroll = true };
            var y = 20;
            Action<string, Control> add = delegate (string label, Control c)
            {
                var l = new Label { Text = label, AutoSize = true, Location = new Point(20, y) };
                c.Location = new Point(20, y + 22);
                c.Width = 560;
                p.Controls.Add(l); p.Controls.Add(c);
                y += 58;
            };
            add("GitHub 仓库（owner/repo）", _tbRepo);
            add("GitHub Token（用于发布公告，只有 repo 权限即可）", _tbToken);
            add("本机接收服务端口", _tbPort);
            add("对外地址（App 里填的地址，例如 http://你的域名:8787）", _tbPublic);

            _ckServer.Text = "启动本机接收服务（App 上报安装、提交反馈、拉取公告）";
            _ckServer.AutoSize = true; _ckServer.Location = new Point(20, y); y += 30;
            p.Controls.Add(_ckServer);

            var bs = new Button { Text = "保存并重启服务", Width = 150, Height = 32, Location = new Point(20, y) };
            bs.Click += delegate
            {
                Cfg.Repo = _tbRepo.Text.Trim();
                Cfg.Token = _tbToken.Text.Trim();
                int port; if (!int.TryParse(_tbPort.Text.Trim(), out port)) port = 8787;
                Cfg.Port = port;
                Cfg.EnableServer = _ckServer.Checked;
                Cfg.PublicApi = _tbPublic.Text.Trim();
                Cfg.Save();
                if (Cfg.EnableServer) StartServer(); else _server.Stop();
                RefreshOverview();
            };
            p.Controls.Add(bs);
            var bl = new Button { Text = "打开数据目录", Width = 130, Height = 32, Location = new Point(182, y) };
            bl.Click += delegate { Directory.CreateDirectory(Cfg.Dir); Process.Start("explorer.exe", Cfg.Dir); };
            p.Controls.Add(bl);

            var tip = new TextBox
            {
                Multiline = true, ReadOnly = true, ScrollBars = ScrollBars.Vertical,
                Location = new Point(20, y + 44), Size = new Size(880, 250),
                BackColor = Color.White, BorderStyle = BorderStyle.FixedSingle,
                Text = @"App 端要配合的三个地址：
  安装上报：GET  {对外地址}/api/ping?iid=<安装id>&v=<版本>
  提交反馈：POST {对外地址}/api/feedback   body: {""content"":""..."",""contact"":""..."",""ver"":""1.5""}
  拉取公告：GET  {对外地址}/api/announcements   （或直接用 GitHub Pages 的 data/announcements.json）

说明：
  1. 本机服务默认监听所有网卡，手机在同一 Wi-Fi 下用 http://电脑IP:端口 就能连；
     要让外网访问，需要把这个端口映射出去（或把本工具跑在有公网 IP 的机器上）。
  2. 公告的权威数据放在仓库 data/announcements.json，App 优先读 Pages；本机服务是兜底。
  3. 下载次数来自 GitHub Release 附件计数；安装人数来自 /api/ping 的去重 iid。"
            };
            p.Controls.Add(tip);
            _tabs.TabPages.Add(p);

            _tbRepo.Text = Cfg.Repo; _tbToken.Text = Cfg.Token; _tbPort.Text = Cfg.Port.ToString();
            _tbPublic.Text = Cfg.PublicApi; _ckServer.Checked = Cfg.EnableServer;
        }

        // ---------- 服务 ----------
        void StartServer()
        {
            if (_server.Start(Cfg.Port))
                _lServer.Text = "服务已启动：" + LocalUrls();
            else
                _lServer.Text = "服务启动失败（端口被占用或需要管理员权限）：" + _server.LastError;
        }

        string LocalUrls()
        {
            var sb = new StringBuilder();
            sb.Append("http://localhost:" + Cfg.Port);
            try
            {
                foreach (var ip in Dns.GetHostAddresses(Dns.GetHostName()))
                    if (ip.AddressFamily == System.Net.Sockets.AddressFamily.InterNetwork)
                        sb.Append("  ·  http://" + ip + ":" + Cfg.Port);
            }
            catch { }
            return sb.ToString();
        }

        // ---------- 刷新 ----------
        void RefreshOverview()
        {
            _lInstall.Text = "累计安装\n" + _store.Installs.Count;
            _lToday.Text = "今日新增\n" + _store.TodayNew();
            _lFeed.Text = "反馈总数\n" + _store.Feeds.Count;
            int pub = 0; foreach (var a in _store.Annos) if (a.Published) pub++;
            _lAnno.Text = "生效公告\n" + pub;
            if (!_server.Running) _lServer.Text = "服务未启动";
        }

        void RefreshDl()
        {
            string err;
            var rows = GitHub.Releases(out err);
            _lvDl.Items.Clear();
            if (err.Length > 0) { _lServer.Text = "下载统计拉取失败：" + err; return; }
            long total = 0;
            foreach (var r in rows)
            {
                var it = new ListViewItem(Convert.ToString(r["tag"]));
                it.SubItems.Add(Convert.ToString(r["name"]));
                it.SubItems.Add(Convert.ToString(r["at"]));
                it.SubItems.Add(Convert.ToString(r["downloads"]));
                it.SubItems.Add(Convert.ToString(r["assets"]));
                _lvDl.Items.Add(it);
                long d; if (long.TryParse(Convert.ToString(r["downloads"]), out d)) total += d;
            }
            _lDl.Text = "GitHub 下载合计 " + total;
        }

        void RefreshFeedback()
        {
            _lvFeed.Items.Clear();
            var list = new List<Feedback>(_store.Feeds);
            list.Sort(delegate (Feedback a, Feedback b) { return string.Compare(b.Ts, a.Ts, StringComparison.Ordinal); });
            if (!_feedDesc) list.Reverse();
            foreach (var f in list)
            {
                var it = new ListViewItem(f.Ts);
                it.SubItems.Add(f.Ver);
                it.SubItems.Add((f.Content ?? "").Replace("\r", " ").Replace("\n", " "));
                it.SubItems.Add(f.Contact);
                it.SubItems.Add(f.Device);
                it.SubItems.Add(f.Read ? "已读" : "新");
                it.Tag = f.Id;
                if (!f.Read) it.ForeColor = Color.FromArgb(190, 60, 50);
                _lvFeed.Items.Add(it);
            }
            _lFeed.Text = "反馈总数\n" + _store.Feeds.Count;
        }

        void ShowFeed()
        {
            if (_lvFeed.SelectedItems.Count == 0) return;
            var id = _lvFeed.SelectedItems[0].Tag as string;
            var f = _store.Feeds.Find(x => x.Id == id);
            if (f == null) return;
            f.Read = true; _store.Save();
            MessageBox.Show("时间：" + f.Ts + "\n版本：" + f.Ver + "\n设备：" + f.Device + "\n联系方式：" + f.Contact + "\n\n" + f.Content,
                "反馈详情", MessageBoxButtons.OK, MessageBoxIcon.Information);
            RefreshFeedback();
        }

        void ExportFeed()
        {
            var sfd = new SaveFileDialog { Filter = "CSV|*.csv", FileName = "feedback.csv" };
            if (sfd.ShowDialog() != DialogResult.OK) return;
            var sb = new StringBuilder();
            sb.AppendLine("时间,版本,内容,联系,设备,已读");
            foreach (var f in _store.Feeds)
                sb.AppendLine(string.Join(",", new string[] {
                    Csv(f.Ts), Csv(f.Ver), Csv(f.Content), Csv(f.Contact), Csv(f.Device), f.Read ? "1" : "0" }));
            File.WriteAllText(sfd.FileName, sb.ToString(), new UTF8Encoding(true));
        }

        static string Csv(string s)
        {
            if (s == null) return "";
            return "\"" + s.Replace("\"", "\"\"") + "\"";
        }

        void RefreshAnno()
        {
            _lvAnno.Items.Clear();
            var list = new List<Anno>(_store.Annos);
            list.Sort(delegate (Anno a, Anno b) { return string.Compare(b.CreatedAt, a.CreatedAt, StringComparison.Ordinal); });
            foreach (var a in list)
            {
                var it = new ListViewItem(a.CreatedAt);
                it.SubItems.Add(a.Title);
                it.SubItems.Add((a.Body ?? "").Replace("\r", " ").Replace("\n", " "));
                it.SubItems.Add(a.Published ? "生效中" : "已下线");
                it.Tag = a.Id;
                _lvAnno.Items.Add(it);
            }
        }

        // ---------- 公告发布 ----------
        void PublishAnno()
        {
            var title = _tbTitle.Text.Trim();
            var body = _tbBody.Text.Trim();
            if (title.Length == 0 && body.Length == 0) { MessageBox.Show("标题和正文至少写一个"); return; }

            var a = new Anno
            {
                Id = Guid.NewGuid().ToString("N").Substring(0, 10),
                Title = title,
                Body = body,
                CreatedAt = DateTime.Now.ToString("yyyy-MM-dd HH:mm"),
                Published = true
            };
            // 一次性公告：发布新公告时，旧公告自动下线，保证同一时间只有一条
            foreach (var old in _store.Annos) old.Published = false;
            _store.Annos.Add(a);
            _store.Save();
            RefreshAnno();

            if (Cfg.Token.Length == 0)
            {
                MessageBox.Show("公告已存在本机（已生效给本机服务）。\n要让所有用户收到，请在设置里填 GitHub Token 后再点发布。");
                return;
            }

            var payload = BuildAnnouncementJson();
            string err;
            if (GitHub.PutFile("data/announcements.json", payload, "公告：" + (title.Length > 0 ? title : body.Substring(0, Math.Min(20, body.Length))), out err))
                MessageBox.Show("已发布：" + (title.Length > 0 ? title : "（无标题）"));
            else
                MessageBox.Show("写仓库失败：" + err);
        }

        string BuildAnnouncementJson()
        {
            var items = new List<object>();
            foreach (var a in _store.Annos)
                if (a.Published)
                    items.Add(new Dictionary<string, object> {
                        { "id", a.Id }, { "title", a.Title }, { "body", a.Body }, { "createdAt", a.CreatedAt } });
            var root = new Dictionary<string, object> { { "updatedAt", DateTime.Now.ToString("yyyy-MM-dd HH:mm:ss") }, { "items", items } };
            return Json.Dump(root);
        }

        void OfflineAnno()
        {
            if (_lvAnno.SelectedItems.Count == 0) { MessageBox.Show("先选一条公告"); return; }
            var id = _lvAnno.SelectedItems[0].Tag as string;
            var a = _store.Annos.Find(x => x.Id == id);
            if (a == null) return;
            a.Published = false;
            _store.Save(); RefreshAnno();
            if (Cfg.Token.Length > 0)
            {
                string err;
                if (!GitHub.PutFile("data/announcements.json", BuildAnnouncementJson(), "公告下线：" + a.Id, out err))
                    MessageBox.Show("本机已下线，但写仓库失败：" + err);
            }
        }

        // ---------- 日志 ----------
        void RefreshLog()
        {
            var sb = new StringBuilder();
            sb.AppendLine("==== 公告历史 ====");
            var list = new List<Anno>(_store.Annos);
            list.Sort(delegate (Anno a, Anno b) { return string.Compare(b.CreatedAt, a.CreatedAt, StringComparison.Ordinal); });
            if (list.Count == 0) sb.AppendLine("（暂无公告）");
            foreach (var a in list)
                sb.AppendLine(a.CreatedAt + "  [" + (a.Published ? "生效中" : "已下线") + "]  " + a.Title + "  " + (a.Body ?? "").Replace("\n", " "));

            sb.AppendLine();
            sb.AppendLine("==== 版本更新（GitHub Release）====");
            string err;
            var rel = GitHub.Releases(out err);
            if (err.Length > 0) sb.AppendLine("拉取失败：" + err);
            else if (rel.Count == 0) sb.AppendLine("（暂无 release）");
            foreach (var r in rel)
            {
                sb.AppendLine(Convert.ToString(r["tag"]) + "  " + Convert.ToString(r["at"]) + "  下载 " + Convert.ToString(r["downloads"]));
            }
            _tbLog.Text = sb.ToString();
        }
    }

    // ---------------- 自检 ----------------
    static class SelfTest
    {
        public static int Run()
        {
            int fail = 0;
            Action<bool, string> check = delegate (bool ok, string name)
            {
                Console.WriteLine((ok ? "PASS  " : "FAIL  ") + name);
                if (!ok) fail++;
            };

            var dir = Path.Combine(Path.GetTempPath(), "zy-admin-selftest-" + Guid.NewGuid().ToString("N").Substring(0, 6));
            Directory.CreateDirectory(dir);
            Cfg.Dir = dir;
            Cfg.Repo = "feiyu2264/fish-CNmedicine";
            Cfg.Port = 18800 + new Random().Next(0, 900);
            Cfg.Token = "";

            var st = new Store();
            st.Ping("iid-aaa111", "1.5");
            st.Ping("iid-bbb222", "1.5");
            st.Ping("iid-aaa111", "1.5");
            check(st.Installs.Count == 2, "安装去重（3 次上报 = 2 人）");

            st.Feeds.Add(new Feedback { Id = "f1", Ts = "2026-01-01 10:00:00", Content = "第一条反馈", Ver = "1.5" });
            st.Annos.Add(new Anno { Id = "a1", Title = "公告一", Body = "正文", CreatedAt = "2026-01-01 10:00", Published = true });
            st.Save();
            var st2 = Store.Load();
            check(st2.Installs.Count == 2 && st2.Feeds.Count == 1 && st2.Annos.Count == 1, "数据落盘/读回");

            var srv = new AdminServer();
            check(srv.Start(Cfg.Port), "服务启动 :" + Cfg.Port + " " + srv.LastError);
            if (srv.Running)
            {
                var hh = Http("http://127.0.0.1:" + Cfg.Port + "/health");
                Console.WriteLine("  health resp: " + hh);
                check(hh.Contains("ok"), "GET /health");
                check(Http("http://127.0.0.1:" + Cfg.Port + "/api/ping?iid=iid-ccc333&v=1.5").Contains("true"), "GET /api/ping");
                check(Store.Load().Installs.Count == 3, "上报后安装数 = 3");
                var fr = HttpPost("http://127.0.0.1:" + Cfg.Port + "/api/feedback", "{\"content\":\"闪退\",\"contact\":\"qq\",\"ver\":\"1.5\",\"device\":\"Pixel\"}");
                Console.WriteLine("  feedback resp: " + fr);
                check(fr.Contains("true"), "POST /api/feedback");
                check(Store.Load().Feeds.Count == 2, "反馈写入 = 2 条");
                var ann = Http("http://127.0.0.1:" + Cfg.Port + "/api/announcements");
                check(ann.Contains("公告一"), "GET /api/announcements 只返回生效公告");
                srv.Stop();
            }
            check(!srv.Running, "服务停止");
            try { Directory.Delete(dir, true); } catch { }
            Console.WriteLine(fail == 0 ? "ALL PASS" : ("FAILED " + fail));
            return fail == 0 ? 0 : 1;
        }

        static string Http(string url)
        {
            var u = new Uri(url);
            var path = u.PathAndQuery;
            return Raw("GET", path, null);
        }

        static string HttpPost(string url, string json)
        {
            var u = new Uri(url);
            return Raw("POST", u.PathAndQuery, json);
        }

        // 裸 HTTP/1.1：模拟浏览器 fetch 的行为（一次性把 head+body 发出去，不等 100-continue）
        static string Raw(string method, string path, string body)
        {
            try
            {
                using (var t = new TcpClient())
                {
                    t.Connect("127.0.0.1", Cfg.Port);
                    var ns = t.GetStream();
                    var bodyBytes = body == null ? new byte[0] : Encoding.UTF8.GetBytes(body);
                    var sb = new StringBuilder();
                    sb.Append(method + " " + path + " HTTP/1.1\r\n");
                    sb.Append("Host: 127.0.0.1:" + Cfg.Port + "\r\n");
                    sb.Append("Connection: close\r\n");
                    sb.Append("Accept: */*\r\n");
                    if (bodyBytes.Length > 0)
                    {
                        sb.Append("Content-Type: application/json\r\n");
                        sb.Append("Content-Length: " + bodyBytes.Length + "\r\n");
                    }
                    sb.Append("\r\n");
                    var head = Encoding.ASCII.GetBytes(sb.ToString());
                    ns.Write(head, 0, head.Length);
                    if (bodyBytes.Length > 0) ns.Write(bodyBytes, 0, bodyBytes.Length);
                    ns.Flush();

                    var ms = new MemoryStream();
                    var buf = new byte[4096];
                    ns.ReadTimeout = 5000;
                    int n;
                    while ((n = ns.Read(buf, 0, buf.Length)) > 0) ms.Write(buf, 0, n);
                    var text = Encoding.UTF8.GetString(ms.ToArray());
                    var i = text.IndexOf("\r\n\r\n");
                    if (i < 0) return "ERR:bad response";
                    var header = text.Substring(0, i);
                    if (header.IndexOf(" 200 ", StringComparison.Ordinal) < 0) return "ERR:" + header;
                    return text.Substring(i + 4);
                }
            }
            catch (Exception e) { return "ERR:" + e.Message; }
        }
    }

    static class Program
    {
        [STAThread]
        static int Main(string[] args)
        {
            if (args.Length > 0 && args[0] == "--selftest")
                return SelfTest.Run();

            if (args.Length > 1 && args[0] == "--serve")
            {
                Cfg.Load();
                int port; if (!int.TryParse(args[1], out port)) port = 8787;
                var srv = new AdminServer();
                Console.WriteLine(srv.Start(port) ? ("serving on " + port) : ("start failed: " + srv.LastError));
                Console.WriteLine("data: " + Cfg.DataPath);
                Thread.Sleep(Timeout.Infinite);
                return 0;
            }

            ServicePointManager.Expect100Continue = false;
            Cfg.Load();
            Application.EnableVisualStyles();
            Application.SetCompatibleTextRenderingDefault(false);
            Application.Run(new MainForm());
            return 0;
        }
    }
}
