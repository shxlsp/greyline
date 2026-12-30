using System;
using System.Collections.Generic;
using System.Data;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.Text;
using System.Threading;
using System.Windows.Forms;

namespace GreylineTester
{
    // 灰区撤离测试台：C# 5 语法（无字符串插值 / ?. / nameof / 自动属性初始化器）
    public class MainForm : Form
    {
        private const string Root = @"C:\project\engine\greyline";
        private const string DataDir = Root + @"\data";
        private const string ReportsDir = Root + @"\reports\test_runs";
        private const string TesterDir = Root + @"\tester";
        private const string BackupDir = TesterDir + @"\saves_backup";
        private const string ProfilePath = Root + @"\Saved\GreylineProfile.json";
        private const string CompareDoc = Root + @"\docs\对比三角洲行动_现状与升级.md";
        private const string PythonExe = @"C:\Users\sunhaoxing1\AppData\Local\DoubaoWork\User Data\sandbox_runtime\bases\443d029cf52a32ab98529bf54f395ce1\python\python.exe";

        private static readonly string[] TableFiles = new string[]
        {
            "weapons.csv", "ammo.csv", "armor.csv", "items.csv", "loot_tables.csv",
            "extraction_points.csv", "operators.csv", "attachments.csv", "difficulties.csv"
        };
        private static readonly string[] TableNames = new string[]
        {
            "武器数值与手感", "子弹穿透与伤害", "护甲与头盔", "商品价格与重量", "战利品爆率池",
            "撤离规则", "干员技能冷却", "枪械配件", "行动难度"
        };

        private static readonly Dictionary<string, string> ColumnHelp = new Dictionary<string, string>
        {
            { "weapons.csv", "weapons.csv｜mag_size=弹匣容量、rpm=每分钟射速、ads_time_ms=开镜耗时毫秒、recoil_pitch=垂直后坐力、ads_zoom=开镜倍率、optimal_range_m=最优射程米、caliber=口径、fire_mode=火力模式" },
            { "ammo.csv", "ammo.csv｜pen_tier=穿透等级T1-T5、base_damage=单发肉伤、caliber=口径、max_stack=叠加上限、display_name=显示名" },
            { "armor.csv", "armor.csv｜slot=部位(Vest躯干/Helmet头部)、armor_tier=等级T1-T5、durability=耐久、move_speed_mult=移速系数、display_name=显示名" },
            { "items.csv", "items.csv｜kind=种类(Weapon/Ammo/Armor/Med/Key/Valuable)、rarity=稀有度(Common/Uncommon/Rare/Epic/Red)、weight_kg=重量、grid_w/grid_h=占格、buy_price=商店售价、sell_value=出售价、max_stack=叠加上限" },
            { "loot_tables.csv", "loot_tables.csv｜container_id=容器ID、item_id=物品ID、weight=掉落权重、min_qty/max_qty=数量区间" },
            { "extraction_points.csv", "extraction_points.csv｜kind=类型(Standalone常驻/Switch拉闸/Paid付费/Drop丢包)、x/y/z=位置、channel_s=读条秒数、window_s=窗口秒数、max_weight_kg=限重kg(0不限)、fee_in_raid=门票哈夫币、enabled=1开启0关闭" },
            { "operators.csv", "operators.csv｜skill1_name/skill1_cd=技能1名称/冷却秒、skill2_name/skill2_cd=技能2名称/冷却秒、speed_mult=移速系数、display_name=显示名" },
            { "attachments.csv", "attachments.csv｜slot=槽位(Optic瞄具/Muzzle枪口/Grip握把/Mag弹匣/Stock枪托)、compatible_calibers=兼容口径、price=价格、desc=说明、display_name=显示名" },
            { "difficulties.csv", "difficulties.csv｜entry_fee=门票哈夫币、ai_hp_mult=AI血量倍率、ai_dmg_mult=AI伤害倍率、extra_squad_count=额外小队数、display_name=名称" }
        };

        private Panel[] pages;
        private Panel navPanel;
        private Button[] navButtons;
        private int currentTab = 0;

        // 页1
        private Label statusLabel;
        private System.Windows.Forms.Timer statusTimer;

        // 页2
        private TextBox logBox;
        private Label runStatusLabel;
        private ProgressBar progressBar;
        private Label bannerLabel;
        private Button openFolderBtn;
        private Process testProc;
        private string lastReportFolder = "";
        private bool testRunning = false;

        // 页3
        private ListBox tableList;
        private DataGridView dgv;
        private DataTable tableData;
        private string currentCsv = "";
        private Label explainLabel;

        // 页4
        private ListBox runList;
        private TextBox summaryBox;
        private ListBox shotList;
        private PictureBox picBox;

        // 页5
        private TextBox docBox;
        private Button refreshBtn;

        public int StartTab { get; set; }

        public MainForm()
        {
            Text = "灰区撤离测试台 Greyline";
            ClientSize = new Size(1280, 820);
            MinimumSize = new Size(1100, 720);
            StartPosition = FormStartPosition.CenterScreen;
            BackColor = Color.FromArgb(28, 32, 40);
            AutoScaleMode = AutoScaleMode.None;
            Font = new Font("Microsoft YaHei UI", 9f);

            BuildNav();
            BuildPages();
            ArrangeLayout();
            Resize += delegate { ArrangeLayout(); };
            SwitchTab(0);

            statusTimer = new System.Windows.Forms.Timer();
            statusTimer.Interval = 3000;
            statusTimer.Tick += new EventHandler(OnStatusTick);
            statusTimer.Start();
            RefreshStatus();
        }

        public void ApplyStartTab()
        {
            SwitchTab(StartTab);
        }

        private void ArrangeLayout()
        {
            int navW = 180;
            if (navPanel != null)
            {
                navPanel.Bounds = new Rectangle(0, 0, navW, ClientSize.Height);
            }
            if (pages != null)
            {
                foreach (Panel p in pages)
                {
                    p.Bounds = new Rectangle(navW, 0, Math.Max(50, ClientSize.Width - navW), ClientSize.Height);
                }
            }
        }

        private void BuildNav()
        {
            Panel nav = new Panel();
            navPanel = nav;
            nav.BackColor = Color.FromArgb(20, 24, 30);
            nav.Padding = new Padding(10, 16, 10, 10);
            Controls.Add(nav);

            string[] titles = { "① 总览与控制", "② 自动测试", "③ 改小机制", "④ 报告与截图", "⑤ 差距说明" };
            navButtons = new Button[titles.Length];
            for (int i = 0; i < titles.Length; i++)
            {
                Button b = new Button();
                b.Text = titles[i];
                b.Width = 156;
                b.Height = 56;
                b.Top = 20 + i * 66;
                b.Left = 10;
                b.FlatStyle = FlatStyle.Flat;
                b.BackColor = Color.FromArgb(40, 46, 56);
                b.ForeColor = Color.White;
                b.Font = new Font("Microsoft YaHei UI", 10f);
                b.Tag = i;
                b.Click += new EventHandler(OnNavClick);
                nav.Controls.Add(b);
                navButtons[i] = b;
            }
        }

        private void BuildPages()
        {
            pages = new Panel[5];
            for (int i = 0; i < 5; i++)
            {
                Panel p = new Panel();
                p.Visible = false;
                Controls.Add(p);
                pages[i] = p;
            }
            BuildPage1(pages[0]);
            BuildPage2(pages[1]);
            BuildPage3(pages[2]);
            BuildPage4(pages[3]);
            BuildPage5(pages[4]);
        }

        // ---------- 页1 ----------
        private void BuildPage1(Panel p)
        {
            Label title = MakeLabel(p, "游戏总览与控制", 20, 18, 400, 30, 16f, Color.White);

            Button startBtn = MakeButton(p, "一键启动游戏", 20, 64, 260, 56);
            startBtn.Click += delegate { StartGame(); };
            Button closeBtn = MakeButton(p, "一键关闭游戏窗口", 20, 130, 260, 56);
            closeBtn.Click += delegate { CloseUnrealWindows(); };
            Button backupBtn = MakeButton(p, "备份当前存档", 20, 196, 260, 56);
            backupBtn.Click += delegate { BackupProfile(); };
            Button restoreBtn = MakeButton(p, "恢复最近备份", 20, 262, 260, 56);
            restoreBtn.Click += delegate { RestoreProfile(); };

            statusLabel = MakeLabel(p, "状态读取中...", 320, 64, 620, 220, 11f, Color.White);
            statusLabel.AutoSize = false;
            statusLabel.BackColor = Color.FromArgb(36, 42, 52);

            Label warn = MakeLabel(p,
                "玩的时候如果遇到 EpicGamesLauncher 的 Windows 防火墙提示，点一次「取消」即可永久不再弹。请勿直接双击 Binaries 里的 Greyline.exe。",
                20, 360, 1100, 70, 10f, Color.FromArgb(230, 200, 120));
            warn.AutoSize = false;
            warn.BorderStyle = BorderStyle.FixedSingle;
        }

        // ---------- 页2 ----------
        private void BuildPage2(Panel p)
        {
            Label title = MakeLabel(p, "一键自动测试", 20, 16, 300, 28, 16f, Color.White);

            Button b1 = MakeButton(p, "① 数据表与经济平衡快检（约5秒，不开引擎）", 20, 58, 380, 44);
            b1.Click += delegate { RunTest("data"); };
            Button b2 = MakeButton(p, "② C++ 核心单元测试（约1分钟，自动跑完关闭）", 20, 110, 380, 44);
            b2.Click += delegate { RunTest("unit"); };
            Button b3 = MakeButton(p, "③ 独立游戏窗口稳定性冒烟（约2分钟，跨60秒崩溃点）", 20, 162, 380, 44);
            b3.Click += delegate { RunTest("smoke"); };
            Button b4 = MakeButton(p, "④ 全流程搜打撤实战闭环（约5~10分钟，自动连引擎跑完）", 20, 214, 380, 44);
            b4.Click += delegate { RunTest("pie"); };
            Button bAll = MakeButton(p, "一键全量回归（按顺序跑全部）", 430, 58, 300, 44);
            bAll.BackColor = Color.FromArgb(150, 110, 30);
            bAll.Click += delegate { RunTest("all"); };
            Button cancelBtn = MakeButton(p, "取消当前测试", 430, 110, 300, 44);
            cancelBtn.Click += delegate { CancelTest(); };

            runStatusLabel = MakeLabel(p, "就绪", 430, 168, 300, 24, 10f, Color.LightGray);
            progressBar = new ProgressBar();
            progressBar.Location = new Point(430, 196);
            progressBar.Width = 300;
            progressBar.Height = 18;
            p.Controls.Add(progressBar);

            bannerLabel = MakeLabel(p, "", 430, 226, 500, 30, 14f, Color.White);
            openFolderBtn = MakeButton(p, "打开本次报告文件夹", 430, 262, 220, 40);
            openFolderBtn.Enabled = false;
            openFolderBtn.Click += delegate { OpenReportFolder(); };

            logBox = new TextBox();
            logBox.Multiline = true;
            logBox.ReadOnly = true;
            logBox.ScrollBars = ScrollBars.Vertical;
            logBox.Location = new Point(20, 316);
            logBox.Width = 1220;
            logBox.Height = 430;
            logBox.BackColor = Color.FromArgb(18, 22, 28);
            logBox.ForeColor = Color.FromArgb(210, 220, 230);
            logBox.Font = new Font("Consolas", 9.5f);
            logBox.Anchor = AnchorStyles.Top | AnchorStyles.Bottom | AnchorStyles.Left | AnchorStyles.Right;
            p.Controls.Add(logBox);
        }

        // ---------- 页3 ----------
        private void BuildPage3(Panel p)
        {
            Label title = MakeLabel(p, "改小机制（中文可视化改表，保存前自动备份、校验失败自动还原）", 20, 16, 900, 28, 15f, Color.White);

            tableList = new ListBox();
            tableList.Location = new Point(20, 60);
            tableList.Width = 220;
            tableList.Height = 420;
            tableList.Font = new Font("Microsoft YaHei UI", 10f);
            for (int i = 0; i < TableFiles.Length; i++)
            {
                tableList.Items.Add(TableNames[i] + "｜" + TableFiles[i]);
            }
            tableList.SelectedIndexChanged += delegate { LoadSelectedTable(); };
            p.Controls.Add(tableList);

            dgv = new DataGridView();
            dgv.Location = new Point(260, 60);
            dgv.Width = 980;
            dgv.Height = 280;
            dgv.Font = new Font("Microsoft YaHei UI", 10f);
            dgv.SelectionMode = DataGridViewSelectionMode.FullRowSelect;
            dgv.RowHeadersVisible = true;
            dgv.AutoSizeColumnsMode = DataGridViewAutoSizeColumnsMode.Fill;
            dgv.Anchor = AnchorStyles.Top | AnchorStyles.Left | AnchorStyles.Right;
            p.Controls.Add(dgv);

            Button addBtn = MakeButton(p, "新增一行", 260, 356, 140, 40);
            addBtn.Click += delegate { AddRow(); };
            Button delBtn = MakeButton(p, "删除选中行", 410, 356, 140, 40);
            delBtn.Click += delegate { DeleteRow(); };
            Button reloadBtn = MakeButton(p, "重新加载（放弃未保存改动）", 560, 356, 220, 40);
            reloadBtn.Click += delegate { LoadSelectedTable(); };
            Button saveBtn = MakeButton(p, "保存并自动校验", 790, 356, 200, 40);
            saveBtn.BackColor = Color.FromArgb(40, 110, 60);
            saveBtn.Click += delegate { SaveAndValidate(); };

            explainLabel = MakeLabel(p, "选择左侧表格查看关键列中文说明。", 260, 410, 824, 64, 10f, Color.LightGray);
            explainLabel.AutoSize = false;
            explainLabel.BackColor = Color.FromArgb(36, 42, 52);
            explainLabel.Anchor = AnchorStyles.Top | AnchorStyles.Left;
            tableList.SelectedIndex = 0;
        }

        // ---------- 页4 ----------
        private void BuildPage4(Panel p)
        {
            Label title = MakeLabel(p, "测试报告与截图", 16, 10, 500, 28, 16f, Color.White);

            runList = new ListBox();
            runList.Location = new Point(16, 50);
            runList.Size = new Size(300, 590);
            runList.BackColor = Color.FromArgb(18, 22, 28);
            runList.ForeColor = Color.FromArgb(220, 228, 236);
            runList.BorderStyle = BorderStyle.FixedSingle;
            runList.Font = new Font("Microsoft YaHei UI", 9.5f);
            runList.Anchor = AnchorStyles.Top | AnchorStyles.Left;
            runList.SelectedIndexChanged += delegate { LoadRunSummary(); };
            p.Controls.Add(runList);

            summaryBox = new TextBox();
            summaryBox.Multiline = true;
            summaryBox.ReadOnly = true;
            summaryBox.ScrollBars = ScrollBars.Vertical;
            summaryBox.WordWrap = true;
            summaryBox.Location = new Point(328, 50);
            summaryBox.Size = new Size(756, 270);
            summaryBox.BackColor = Color.FromArgb(18, 22, 28);
            summaryBox.ForeColor = Color.FromArgb(210, 220, 230);
            summaryBox.Font = new Font("Microsoft YaHei UI", 10f);
            summaryBox.Anchor = AnchorStyles.Top | AnchorStyles.Left;
            p.Controls.Add(summaryBox);

            Label shotLbl = MakeLabel(p, "本次运行截图（点击在右下预览）", 328, 326, 360, 22, 9.5f, Color.FromArgb(150, 200, 220));
            shotLbl.Anchor = AnchorStyles.Top | AnchorStyles.Left;

            shotList = new ListBox();
            shotList.Location = new Point(328, 350);
            shotList.Size = new Size(260, 290);
            shotList.BackColor = Color.FromArgb(18, 22, 28);
            shotList.ForeColor = Color.FromArgb(220, 228, 236);
            shotList.BorderStyle = BorderStyle.FixedSingle;
            shotList.Font = new Font("Microsoft YaHei UI", 9f);
            shotList.Anchor = AnchorStyles.Top | AnchorStyles.Left;
            shotList.SelectedIndexChanged += delegate { LoadShot(); };
            p.Controls.Add(shotList);

            picBox = new PictureBox();
            picBox.Location = new Point(600, 350);
            picBox.Size = new Size(484, 290);
            picBox.SizeMode = PictureBoxSizeMode.Zoom;
            picBox.BackColor = Color.FromArgb(18, 22, 28);
            picBox.BorderStyle = BorderStyle.FixedSingle;
            picBox.Anchor = AnchorStyles.Top | AnchorStyles.Left;
            p.Controls.Add(picBox);

            RefreshRunList();
        }

        // ---------- 页5 ----------
        private System.Collections.Generic.List<string> currentShotPaths = new System.Collections.Generic.List<string>();
        private Label docInfoLabel;

        private static string NormNl(string s)
        {
            if (s == null) return "";
            return s.Replace("\r\n", "\n").Replace("\n", "\r\n");
        }

        private void BuildPage5(Panel p)
        {
            refreshBtn = new Button();
            refreshBtn.Text = "刷新文档";
            refreshBtn.Location = new Point(16, 10);
            refreshBtn.Size = new Size(130, 32);
            refreshBtn.Anchor = AnchorStyles.Top | AnchorStyles.Left;
            refreshBtn.BackColor = Color.FromArgb(40, 90, 120);
            refreshBtn.ForeColor = Color.White;
            refreshBtn.FlatStyle = FlatStyle.Flat;
            refreshBtn.Click += delegate { LoadDoc(); };
            p.Controls.Add(refreshBtn);

            docInfoLabel = new Label();
            docInfoLabel.Location = new Point(156, 15);
            docInfoLabel.Size = new Size(880, 24);
            docInfoLabel.Font = new Font("Microsoft YaHei UI", 9.5f);
            docInfoLabel.ForeColor = Color.FromArgb(170, 215, 195);
            docInfoLabel.Text = "";
            p.Controls.Add(docInfoLabel);

            docBox = new TextBox();
            docBox.Multiline = true;
            docBox.ReadOnly = true;
            docBox.WordWrap = true;
            docBox.ScrollBars = ScrollBars.Vertical;
            docBox.Location = new Point(16, 50);
            docBox.Size = new Size(1068, 706);
            docBox.Anchor = AnchorStyles.Top | AnchorStyles.Left;
            docBox.BackColor = Color.FromArgb(18, 22, 28);
            docBox.ForeColor = Color.FromArgb(215, 224, 234);
            docBox.Font = new Font("Microsoft YaHei UI", 10.5f);
            p.Controls.Add(docBox);

            LoadDoc();
        }

        // ---------- 通用控件助手 ----------
        private Label MakeLabel(Panel p, string text, int x, int y, int w, int h, float size, Color color)
        {
            Label l = new Label();
            l.Text = text;
            l.Location = new Point(x, y);
            l.Width = w;
            l.Height = h;
            l.ForeColor = color;
            l.Font = new Font("Microsoft YaHei UI", size);
            p.Controls.Add(l);
            return l;
        }

        private Button MakeButton(Panel p, string text, int x, int y, int w, int h)
        {
            Button b = new Button();
            b.Text = text;
            b.Location = new Point(x, y);
            b.Width = w;
            b.Height = h;
            b.FlatStyle = FlatStyle.Flat;
            b.BackColor = Color.FromArgb(50, 58, 70);
            b.ForeColor = Color.White;
            b.Font = new Font("Microsoft YaHei UI", 9.5f);
            p.Controls.Add(b);
            return b;
        }

        private void OnNavClick(object sender, EventArgs e)
        {
            Button b = (Button)sender;
            SwitchTab((int)b.Tag);
        }

        private void SwitchTab(int idx)
        {
            currentTab = idx;
            for (int i = 0; i < pages.Length; i++)
            {
                pages[i].Visible = (i == idx);
                navButtons[i].BackColor = (i == idx) ? Color.FromArgb(90, 100, 120) : Color.FromArgb(40, 46, 56);
            }
            if (idx == 3) { RefreshRunList(); if (runList.SelectedIndex < 0 && runList.Items.Count > 0) runList.SelectedIndex = 0; }
        }

        // ---------- 页1 行为 ----------
        private void StartGame()
        {
            try
            {
                ProcessStartInfo psi = new ProcessStartInfo();
                psi.FileName = Root + @"\启动游戏_灰区撤离.bat";
                psi.UseShellExecute = true;
                Process.Start(psi);
                AppendLog("已触发启动游戏（通过启动批处理）。");
            }
            catch (Exception ex)
            {
                MessageBox.Show("启动游戏失败：" + ex.Message);
            }
        }

        private void BackupProfile()
        {
            try
            {
                if (!File.Exists(ProfilePath)) { MessageBox.Show("未找到当前存档文件。"); return; }
                Directory.CreateDirectory(BackupDir);
                string stamp = DateTime.Now.ToString("yyyyMMdd_HHmmss");
                string dst = Path.Combine(BackupDir, "GreylineProfile_" + stamp + ".json");
                File.Copy(ProfilePath, dst, true);
                MessageBox.Show("存档已备份到：\n" + dst);
            }
            catch (Exception ex) { MessageBox.Show("备份失败：" + ex.Message); }
        }

        private void RestoreProfile()
        {
            try
            {
                if (!Directory.Exists(BackupDir)) { MessageBox.Show("还没有备份存档。"); return; }
                string[] files = Directory.GetFiles(BackupDir, "GreylineProfile_*.json");
                if (files.Length == 0) { MessageBox.Show("备份目录为空。"); return; }
                string latest = files[0];
                foreach (string f in files)
                {
                    if (File.GetLastWriteTime(f) > File.GetLastWriteTime(latest)) latest = f;
                }
                File.Copy(latest, ProfilePath, true);
                MessageBox.Show("已恢复最近备份：\n" + latest);
                RefreshStatus();
            }
            catch (Exception ex) { MessageBox.Show("恢复失败：" + ex.Message); }
        }

        private void RefreshStatus()
        {
            bool gameRunning = Process.GetProcessesByName("UnrealEditor").Length > 0;
            bool watchdog = Process.GetProcessesByName("PatchBacktracer").Length > 0;

            string stats = ReadProfileStats();
            StringBuilder sb = new StringBuilder();
            sb.AppendLine("游戏进程：" + (gameRunning ? "运行中" : "未运行"));
            sb.AppendLine("防崩守护 PatchBacktracer：" + (watchdog ? "运行中" : "未运行"));
            sb.AppendLine(stats);
            if (statusLabel.InvokeRequired)
            {
                statusLabel.BeginInvoke((MethodInvoker)delegate { statusLabel.Text = sb.ToString(); });
            }
            else
            {
                statusLabel.Text = sb.ToString();
            }
        }

        private string ReadProfileStats()
        {
            if (!File.Exists(ProfilePath)) return "存档文件不存在。";
            // 用固定 Python 一行解析 JSON，避免在 C# 里引第三方 JSON 库
            string code = "import json,io; d=json.load(io.open(r'" + ProfilePath + "',encoding='utf-8')); "
                + "print(json.dumps({'credits':d.get('credits',0),'stash':len(d.get('stash',[])),'safe':len(d.get('safe',[])),"
                + "'raids':d.get('total_raids',0),'extracts':d.get('total_extracts',0),'kills':d.get('total_kills',0)}))";
            try
            {
                Process p = new Process();
                p.StartInfo.FileName = PythonExe;
                p.StartInfo.Arguments = "-X utf8 -c \"" + code + "\"";
                p.StartInfo.UseShellExecute = false;
                p.StartInfo.RedirectStandardOutput = true;
                p.StartInfo.CreateNoWindow = true;
                p.StartInfo.StandardOutputEncoding = Encoding.UTF8;
                p.Start();
                string jsonOut = p.StandardOutput.ReadToEnd();
                p.WaitForExit(3000);
                string credits = RegexField(jsonOut, "credits");
                string stash = RegexField(jsonOut, "stash");
                string safe = RegexField(jsonOut, "safe");
                string raids = RegexField(jsonOut, "raids");
                string extracts = RegexField(jsonOut, "extracts");
                string kills = RegexField(jsonOut, "kills");
                int r = SafeInt(raids);
                int e = SafeInt(extracts);
                string rate = r > 0 ? (e * 100 / r).ToString() + "%" : "0%";
                return "哈夫币：" + credits + "\n仓库件数：" + stash + "　安全箱件数：" + safe
                    + "\n生涯撤离：" + extracts + "/" + raids + "（撤离率 " + rate + "）　击杀：" + kills;
            }
            catch (Exception ex)
            {
                return "存档统计读取失败：" + ex.Message;
            }
        }

        private static string RegexField(string json, string key)
        {
            System.Text.RegularExpressions.Regex rx = new System.Text.RegularExpressions.Regex("\"" + key + "\"\\s*:\\s*([-0-9]+)");
            System.Text.RegularExpressions.Match m = rx.Match(json);
            return m.Success ? m.Groups[1].Value : "0";
        }

        private static int SafeInt(string s)
        {
            int v;
            return int.TryParse(s, out v) ? v : 0;
        }

        private void OnStatusTick(object sender, EventArgs e)
        {
            RefreshStatus();
        }

        // ---------- 页2 行为 ----------
        private void RunTest(string suite)
        {
            if (testRunning) { MessageBox.Show("当前已有测试在跑，请先取消。"); return; }
            testRunning = true;
            bannerLabel.Text = "";
            openFolderBtn.Enabled = false;
            lastReportFolder = "";
            AppendLog("===== 开始套件 " + suite + " =====");

            try
            {
                ProcessStartInfo psi = new ProcessStartInfo();
                psi.FileName = File.Exists(PythonExe) ? PythonExe : "python.exe";
                psi.Arguments = "-X utf8 tools\\test_bridge.py --suite " + suite;
                psi.WorkingDirectory = Root;
                psi.UseShellExecute = false;
                psi.RedirectStandardOutput = true;
                psi.RedirectStandardError = true;
                psi.CreateNoWindow = true;
                psi.StandardOutputEncoding = Encoding.UTF8;
                psi.StandardErrorEncoding = Encoding.UTF8;
                testProc = new Process();
                testProc.StartInfo = psi;
                testProc.OutputDataReceived += new DataReceivedEventHandler(OnOutput);
                testProc.ErrorDataReceived += new DataReceivedEventHandler(OnOutput);
                testProc.Start();
                testProc.BeginOutputReadLine();
                testProc.BeginErrorReadLine();
                progressBar.Style = ProgressBarStyle.Marquee;
                runStatusLabel.Text = "测试运行中...";
            }
            catch (Exception ex)
            {
                testRunning = false;
                AppendLog("启动测试失败：" + ex.Message);
                runStatusLabel.Text = "启动失败";
            }
        }

        private void OnOutput(object sender, DataReceivedEventArgs e)
        {
            if (e.Data == null) return;
            string line = e.Data;
            if (line.StartsWith("TEST_BRIDGE_JSON:"))
            {
                ParseBridgeJson(line.Substring("TEST_BRIDGE_JSON:".Length));
            }
            if (logBox.InvokeRequired)
            {
                logBox.BeginInvoke((MethodInvoker)delegate { AppendLog(line); });
            }
            else
            {
                AppendLog(line);
            }
        }

        private void ParseBridgeJson(string json)
        {
            try
            {
                System.Text.RegularExpressions.Regex rxPass = new System.Text.RegularExpressions.Regex("\"passed\"\\s*:\\s*(true|false)");
                System.Text.RegularExpressions.Regex rxTotal = new System.Text.RegularExpressions.Regex("\"total\"\\s*:\\s*([0-9]+)");
                System.Text.RegularExpressions.Regex rxCount = new System.Text.RegularExpressions.Regex("\"passed_count\"\\s*:\\s*([0-9]+)");
                System.Text.RegularExpressions.Regex rxFolder = new System.Text.RegularExpressions.Regex("\"result_json\"\\s*:\\s*\"([^\"]+)\"");
                bool passed = rxPass.Match(json).Groups[1].Value == "true";
                int total = SafeInt(rxTotal.Match(json).Groups[1].Value);
                int count = SafeInt(rxCount.Match(json).Groups[1].Value);
                string rj = rxFolder.Match(json).Groups[1].Value;
                if (!string.IsNullOrEmpty(rj)) lastReportFolder = Path.GetDirectoryName(rj);

                if (this.InvokeRequired)
                {
                    this.BeginInvoke((MethodInvoker)delegate
                    {
                        FinishTest(passed, count, total);
                    });
                }
                else
                {
                    FinishTest(passed, count, total);
                }
            }
            catch (Exception ex)
            {
                AppendLog("解析测试结果失败：" + ex.Message);
            }
        }

        private void FinishTest(bool passed, int count, int total)
        {
            testRunning = false;
            progressBar.Style = ProgressBarStyle.Blocks;
            runStatusLabel.Text = passed ? "测试完成" : "存在失败";
            bannerLabel.Text = "通过 " + count + " / " + total + " 项，报告已生成";
            bannerLabel.ForeColor = passed ? Color.FromArgb(90, 220, 130) : Color.FromArgb(230, 90, 80);
            if (!string.IsNullOrEmpty(lastReportFolder)) openFolderBtn.Enabled = true;
        }

        private void CancelTest()
        {
            if (testProc != null && !testProc.HasExited)
            {
                // 对自己拉起的测试子进程取消，属软件功能
                testProc.Kill();
                AppendLog("已取消当前测试。");
                testRunning = false;
                progressBar.Style = ProgressBarStyle.Blocks;
                runStatusLabel.Text = "已取消";
            }
        }

        private void OpenReportFolder()
        {
            if (!string.IsNullOrEmpty(lastReportFolder) && Directory.Exists(lastReportFolder))
            {
                Process.Start("explorer.exe", lastReportFolder);
            }
        }

        // ---------- 页3 行为 ----------
        private void LoadSelectedTable()
        {
            if (explainLabel == null || tableList.SelectedIndex < 0) return;
            currentCsv = TableFiles[tableList.SelectedIndex];
            string path = Path.Combine(DataDir, currentCsv);
            string htxt = ColumnHelp.ContainsKey(currentCsv) ? ColumnHelp[currentCsv] : currentCsv;
            int halfIdx = htxt.IndexOf('、', Math.Max(0, htxt.Length / 2));
            if (halfIdx > 0 && halfIdx < htxt.Length - 1) htxt = htxt.Substring(0, halfIdx) + "\r\n" + htxt.Substring(halfIdx + 1);
            explainLabel.Text = htxt;
            try
            {
                List<List<string>> rows;
                List<string> header;
                CsvUtil.ReadCsv(path, out header, out rows);
                tableData = new DataTable();
                foreach (string col in header) tableData.Columns.Add(col);
                foreach (List<string> row in rows)
                {
                    DataRow dr = tableData.NewRow();
                    for (int i = 0; i < header.Count; i++)
                    {
                        dr[i] = i < row.Count ? row[i] : "";
                    }
                    tableData.Rows.Add(dr);
                }
                dgv.DataSource = tableData;
            }
            catch (Exception ex)
            {
                MessageBox.Show("读取 CSV 失败：" + ex.Message);
            }
        }

        private void AddRow()
        {
            if (tableData == null) return;
            DataRow dr = tableData.NewRow();
            tableData.Rows.Add(dr);
        }

        private void DeleteRow()
        {
            if (dgv.CurrentRow == null || dgv.CurrentRow.Index < 0) return;
            if (dgv.CurrentRow.IsNewRow) return;
            tableData.Rows.RemoveAt(dgv.CurrentRow.Index);
        }

        private void SaveAndValidate()
        {
            if (tableData == null || string.IsNullOrEmpty(currentCsv)) return;
            string path = Path.Combine(DataDir, currentCsv);
            // 备份原 CSV
            try
            {
                Directory.CreateDirectory(Root + @"\data\_backups");
                string stamp = DateTime.Now.ToString("yyyyMMdd_HHmmss");
                string backup = Path.Combine(Root + @"\data\_backups", currentCsv.Replace(".csv", "_" + stamp + ".csv"));
                if (File.Exists(path)) File.Copy(path, backup, true);

                List<string> header = new List<string>();
                foreach (DataColumn c in tableData.Columns) header.Add(c.ColumnName);
                List<List<string>> rows = new List<List<string>>();
                foreach (DataRow dr in tableData.Rows)
                {
                    List<string> row = new List<string>();
                    foreach (DataColumn c in tableData.Columns) row.Add(Convert.ToString(dr[c]));
                    rows.Add(row);
                }
                CsvUtil.WriteCsv(path, header, rows);
                AppendLog("已写入 " + currentCsv + "，开始校验...");

                Thread t = new Thread(delegate()
                {
                    RunValidateAndMaybeRestore(backup, path);
                });
                t.IsBackground = true;
                t.Start();
            }
            catch (Exception ex)
            {
                MessageBox.Show("保存失败：" + ex.Message);
            }
        }

        private void RunValidateAndMaybeRestore(string backup, string path)
        {
            string stdout = "";
            int rc = -1;
            try
            {
                Process p = new Process();
                p.StartInfo.FileName = File.Exists(PythonExe) ? PythonExe : "python.exe";
                p.StartInfo.Arguments = "-X utf8 tools\\validate_data.py";
                p.StartInfo.WorkingDirectory = Root;
                p.StartInfo.UseShellExecute = false;
                p.StartInfo.RedirectStandardOutput = true;
                p.StartInfo.RedirectStandardError = true;
                p.StartInfo.CreateNoWindow = true;
                p.StartInfo.StandardOutputEncoding = Encoding.UTF8;
                p.Start();
                if (!p.WaitForExit(30000))
                {
                    p.Kill();
                    stdout = "校验超时（30s）";
                }
                else
                {
                    stdout = p.StandardOutput.ReadToEnd() + p.StandardError.ReadToEnd();
                    rc = p.ExitCode;
                }
            }
            catch (Exception ex)
            {
                stdout = ex.Message;
            }

            bool ok = rc == 0 && stdout.Contains("ALL DATA VALIDATION PASSED");
            if (!ok && File.Exists(backup))
            {
                File.Copy(backup, path, true);
            }

            if (this.InvokeRequired)
            {
                this.BeginInvoke((MethodInvoker)delegate
                {
                    if (ok)
                    {
                        MessageBox.Show("已保存并通过平衡校验！下次启动游戏自动生效（若游戏开着请先关掉重开）");
                    }
                    else
                    {
                        string tail = stdout.Length > 600 ? stdout.Substring(stdout.Length - 600) : stdout;
                        MessageBox.Show("校验未通过，已自动还原备份。\n报错原因：\n" + tail);
                    }
                    LoadSelectedTable();
                });
            }
        }

        // ---------- 页4 行为 ----------
        private void RefreshRunList()
        {
            runList.Items.Clear();
            if (Directory.Exists(ReportsDir))
            {
                string[] dirs = Directory.GetDirectories(ReportsDir);
                Array.Sort(dirs);
                Array.Reverse(dirs);
                foreach (string d in dirs)
                {
                    string rj = Path.Combine(d, "result.json");
                    if (File.Exists(rj))
                    {
                        string name = Path.GetFileName(d);
                        string suite = "-", pass = "-";
                        try
                        {
                            string txt = File.ReadAllText(rj, Encoding.UTF8);
                            System.Text.RegularExpressions.Regex rxS = new System.Text.RegularExpressions.Regex("\"suite\"\\s*:\\s*\"([^\"]+)\"");
                            System.Text.RegularExpressions.Regex rxP = new System.Text.RegularExpressions.Regex("\"passed\"\\s*:\\s*(true|false)");
                            suite = rxS.Match(txt).Groups[1].Value;
                            pass = rxP.Match(txt).Groups[1].Value == "true" ? "通过" : "失败";
                        }
                        catch { }
                        runList.Items.Add(name + "　" + suite + "　" + pass);
                        runList.Tag = d;
                    }
                }
            }
            // 历史单元测试日志
            string logDir = Root + @"\Saved\Logs";
            if (Directory.Exists(logDir))
            {
                foreach (string f in Directory.GetFiles(logDir, "unit_test*.log"))
                {
                    runList.Items.Add("日志：" + Path.GetFileName(f));
                }
            }
            if (runList.Items.Count > 0)
            {
                int bestIdx = 0;
                for (int i = 0; i < runList.Items.Count; i++)
                {
                    string itxt = runList.Items[i].ToString();
                    if (itxt.StartsWith("日志：")) continue;
                    string stamp = itxt.Split('　')[0];
                    string sd = Path.Combine(ReportsDir, stamp, "shots");
                    if (Directory.Exists(sd) && Directory.GetFiles(sd, "*.png").Length > 0) { bestIdx = i; break; }
                }
                runList.SelectedIndex = bestIdx;
            }
        }

        private void LoadRunSummary()
        {
            if (runList.SelectedIndex < 0) return;
            string item = runList.SelectedItem.ToString();
            summaryBox.Clear();
            shotList.Items.Clear();
            picBox.Image = null;

            if (item.StartsWith("日志："))
            {
                string f = Path.Combine(Root + @"\Saved\Logs", item.Substring(3));
                if (File.Exists(f)) summaryBox.Text = NormNl(ReadTail(f, 200));
                return;
            }
            // 找到对应目录
            if (Directory.Exists(ReportsDir))
            {
                string stamp = item.Split('　')[0];
                string dir = Path.Combine(ReportsDir, stamp);
                string rj = Path.Combine(dir, "result.json");
                string md = Path.Combine(dir, "summary.md");
                if (File.Exists(md)) summaryBox.Text = NormNl(File.ReadAllText(md, Encoding.UTF8));
                else if (File.Exists(rj)) summaryBox.Text = NormNl(File.ReadAllText(rj, Encoding.UTF8));

                currentShotPaths.Clear();
                string shotsDir = Path.Combine(dir, "shots");
                if (Directory.Exists(shotsDir))
                {
                    string[] shots = Directory.GetFiles(shotsDir, "*.png");
                    Array.Sort(shots);
                    foreach (string s in shots) { shotList.Items.Add(Path.GetFileName(s)); currentShotPaths.Add(s); }
                }
                if (File.Exists(rj))
                {
                    try
                    {
                        string txt = File.ReadAllText(rj, Encoding.UTF8);
                        System.Text.RegularExpressions.Regex rx = new System.Text.RegularExpressions.Regex("\"([^\"]+\\.png)\"");
                        foreach (System.Text.RegularExpressions.Match m in rx.Matches(txt))
                        {
                            string sp = m.Groups[1].Value;
                            if (!shotList.Items.Contains(Path.GetFileName(sp)) && File.Exists(sp)) { shotList.Items.Add(Path.GetFileName(sp)); currentShotPaths.Add(sp); }
                        }
                    }
                    catch { }
                }
            }
            if (shotList.Items.Count > 0) shotList.SelectedIndex = 0;
        }

        private void LoadShot()
        {
            int idx = shotList.SelectedIndex;
            if (idx < 0 || idx >= currentShotPaths.Count) return;
            string f = currentShotPaths[idx];
            if (File.Exists(f))
            {
                try
                {
                    if (picBox.Image != null) picBox.Image.Dispose();
                    picBox.Image = new Bitmap(f);
                }
                catch (Exception ex)
                {
                    summaryBox.Text = "图片加载失败：" + ex.Message;
                }
            }
        }

        private static string ReadTail(string f, int lines)
        {
            string[] all = File.ReadAllLines(f, Encoding.UTF8);
            int start = Math.Max(0, all.Length - lines);
            return string.Join("\n", all, start, all.Length - start);
        }

        // ---------- 页5 ----------
        private void LoadDoc()
        {
            if (File.Exists(CompareDoc))
            {
                string raw = File.ReadAllText(CompareDoc, Encoding.UTF8);
                docBox.Text = NormNl(raw);
                if (docInfoLabel != null)
                    docInfoLabel.Text = "已加载正式文档：docs/对比三角洲行动_现状与升级.md（" + raw.Length + " 字符）";
            }
            else
            {
                docBox.Text = "【内置兜底摘要 · 正式对比文档尚未生成】\r\n\r\n"
                    + "《灰区撤离 Greyline》当前为单机打 AI 原型，程序化灰盒美术，与《三角洲行动》级别的成品相比仍有明显差距：\r\n"
                    + "1. 玩法：单机搜打撤，6 名干员、3 种行动难度、5 类撤离方式。\r\n"
                    + "2. 改枪：5 槽配件兼容口径安装，可在改枪台购买、卸下折算退款。";
                if (docInfoLabel != null)
                    docInfoLabel.Text = "未找到 docs/对比三角洲行动_现状与升级.md，正在显示内置兜底摘要";
            }
        }

        // ---------- Win32：枚举并关闭 Unreal 游戏窗口 ----------
        private delegate bool EnumWindowsProc(IntPtr hWnd, IntPtr lParam);

        [System.Runtime.InteropServices.DllImport("user32.dll")]
        private static extern bool EnumWindows(EnumWindowsProc cb, IntPtr lParam);
        [System.Runtime.InteropServices.DllImport("user32.dll")]
        private static extern uint GetWindowThreadProcessId(IntPtr hWnd, out uint pid);
        [System.Runtime.InteropServices.DllImport("user32.dll")]
        private static extern bool IsWindowVisible(IntPtr hWnd);
        [System.Runtime.InteropServices.DllImport("user32.dll", CharSet = System.Runtime.InteropServices.CharSet.Unicode)]
        private static extern int GetWindowText(IntPtr hWnd, StringBuilder sb, int max);
        [System.Runtime.InteropServices.DllImport("user32.dll")]
        private static extern bool PostMessage(IntPtr hWnd, uint msg, IntPtr w, IntPtr l);

        private void CloseUnrealWindows()
        {
            int[] pids = Array.ConvertAll(Process.GetProcessesByName("UnrealEditor"), delegate(Process p) { return p.Id; });
            if (pids.Length == 0) { MessageBox.Show("当前没有运行中的游戏窗口。"); return; }
            List<IntPtr> handles = new List<IntPtr>();
            EnumWindows(delegate(IntPtr hWnd, IntPtr lParam)
            {
                uint wpid;
                GetWindowThreadProcessId(hWnd, out wpid);
                if (Array.IndexOf(pids, (int)wpid) >= 0 && IsWindowVisible(hWnd))
                {
                    StringBuilder sb = new StringBuilder(256);
                    GetWindowText(hWnd, sb, 256);
                    if (sb.ToString().Length > 0) handles.Add(hWnd);
                }
                return true;
            }, IntPtr.Zero);
            foreach (IntPtr h in handles) PostMessage(h, 0x0010, IntPtr.Zero, IntPtr.Zero);
            AppendLog("已向 " + handles.Count + " 个游戏窗口发送关闭消息（WM_CLOSE）。");
        }

        private void AppendLog(string line)
        {
            logBox.AppendText(line + "\r\n");
            logBox.SelectionStart = logBox.TextLength;
            logBox.ScrollToCaret();
        }

        protected override void OnFormClosing(FormClosingEventArgs e)
        {
            if (testProc != null && !testProc.HasExited)
            {
                try { testProc.Kill(); } catch { }
            }
            base.OnFormClosing(e);
        }
    }

    // RFC4180 CSV 读写（支持双引号包裹、内部双写引号、逗号字段）
    public static class CsvUtil
    {
        public static void ReadCsv(string path, out List<string> header, out List<List<string>> rows)
        {
            rows = new List<List<string>>();
            header = new List<string>();
            string[] all = File.ReadAllLines(path, Encoding.UTF8);
            if (all.Length == 0) return;
            foreach (string line in SplitLines(all))
            {
                List<string> fields = ParseLine(line);
                if (header.Count == 0) { header = fields; }
                else rows.Add(fields);
            }
        }

        private static List<string> SplitLines(string[] all)
        {
            // 兼容字段内换行：逐字符解析
            List<string> outLines = new List<string>();
            StringBuilder cur = new StringBuilder();
            bool inQ = false;
            foreach (string raw in all)
            {
                for (int i = 0; i < raw.Length; i++)
                {
                    char c = raw[i];
                    if (c == '"')
                    {
                        if (inQ && i + 1 < raw.Length && raw[i + 1] == '"') { cur.Append('"'); i++; }
                        else inQ = !inQ;
                    }
                    else cur.Append(c);
                }
                if (inQ) cur.Append("\r\n");
                else { outLines.Add(cur.ToString()); cur = new StringBuilder(); }
            }
            if (cur.Length > 0) outLines.Add(cur.ToString());
            return outLines;
        }

        private static List<string> ParseLine(string line)
        {
            List<string> fields = new List<string>();
            StringBuilder cur = new StringBuilder();
            bool inQ = false;
            for (int i = 0; i < line.Length; i++)
            {
                char c = line[i];
                if (inQ)
                {
                    if (c == '"')
                    {
                        if (i + 1 < line.Length && line[i + 1] == '"') { cur.Append('"'); i++; }
                        else inQ = false;
                    }
                    else cur.Append(c);
                }
                else
                {
                    if (c == ',') { fields.Add(cur.ToString()); cur = new StringBuilder(); }
                    else if (c == '"') inQ = true;
                    else cur.Append(c);
                }
            }
            fields.Add(cur.ToString());
            return fields;
        }

        public static void WriteCsv(string path, List<string> header, List<List<string>> rows)
        {
            StringBuilder sb = new StringBuilder();
            sb.AppendLine(Join(header));
            foreach (List<string> row in rows) sb.AppendLine(Join(row));
            File.WriteAllText(path, sb.ToString(), new UTF8Encoding(false));
        }

        private static string Join(List<string> fields)
        {
            StringBuilder sb = new StringBuilder();
            for (int i = 0; i < fields.Count; i++)
            {
                if (i > 0) sb.Append(',');
                sb.Append(Escape(fields[i]));
            }
            return sb.ToString();
        }

        private static string Escape(string f)
        {
            if (f == null) f = "";
            if (f.IndexOfAny(new char[] { ',', '"', '\r', '\n' }) >= 0)
            {
                return "\"" + f.Replace("\"", "\"\"") + "\"";
            }
            return f;
        }
    }

    internal static class Program
    {
        [STAThread]
        private static void Main(string[] args)
        {
            string errLog = @"C:\project\engine\greyline\tester\startup_error.txt";
            AppDomain.CurrentDomain.UnhandledException += delegate(object s, UnhandledExceptionEventArgs e)
            {
                try { File.WriteAllText(errLog, "UNHANDLED: " + e.ExceptionObject, Encoding.UTF8); } catch { }
            };
            Application.ThreadException += delegate(object s, System.Threading.ThreadExceptionEventArgs e)
            {
                try { File.WriteAllText(errLog, "THREAD: " + e.Exception, Encoding.UTF8); } catch { }
            };
            int startTab = 0;
            for (int i = 0; i < args.Length; i++)
            {
                if (args[i] == "--tab" && i + 1 < args.Length)
                {
                    int v;
                    if (int.TryParse(args[i + 1], out v)) startTab = Math.Max(0, Math.Min(4, v - 1));
                }
            }
            Application.EnableVisualStyles();
            Application.SetCompatibleTextRenderingDefault(false);
            MainForm form;
            try
            {
                form = new MainForm();
                form.StartTab = startTab;
                form.ApplyStartTab();
            }
            catch (Exception ex)
            {
                File.WriteAllText(errLog, "CTOR: " + ex, Encoding.UTF8);
                return;
            }
            Application.Run(form);
        }
    }
}
