# apk-extract

從 Android APK / XAPK 靜態分析遊戲機制與系統設計的研究專案，作為 [vibe-game-research](https://github.com/Sai-ideas/vibe-game-research) 的上游資料來源。

- **GitHub 上只保留**：環境建置方式、研究成果文件、結構化 metadata 證據、輕量查核腳本，以及**僅作為遊戲機制證據的精簡關鍵程式碼片段**。
- **不上 Git**：原始 `.apk` / `.xapk` / `.apks` / `.obb`、解包檔案、完整反編譯碼、原始圖音素材、`tools/` 二進位檔。
- Agent 協作與證據規範請見 [AGENTS.md](AGENTS.md) 與 [docs/methodology.md](docs/methodology.md)。

---

## 已研究遊戲索引

| Slug | 遊戲名稱 | 類型（Genre） | 版本 | 引擎 | 狀態 | 主文件 |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `the-wild-darkness` | The Wild Darkness | `roguelike`, `survival` | `1.4.31` | Cocos2d-x + Lua | 研究完成 | [README](games/the-wild-darkness/README.md) · [機制](games/the-wild-darkness/mechanics.md) · [目錄](games/the-wild-darkness/content-catalogue.md) · [難度](games/the-wild-darkness/difficulty-modes.md) · [原生演算法](games/the-wild-darkness/native-algorithms.md) |

---

## 目錄結構

```text
apk-extract/
├── AGENTS.md                 # [Git] Agent 啟動與證據規範
├── README.md                 # [Git] 環境建置與研究總索引
├── docs/                     # [Git] 方法論與研究產物模板
│   ├── methodology.md
│   └── templates/
├── scripts/                  # [Git] 環境與解包腳本
│   ├── setup_tools.ps1       # 一鍵下載可攜工具到 tools/
│   ├── env.ps1               # 載入 tools/ 到 PowerShell PATH
│   └── extract_apk.py        # 支援 APK / XAPK / APKS 解包、SHA-256 與引擎偵測
├── games/<game-slug>/        # [Git] 每款遊戲的研究成果
│   ├── README.md             # 總覽、genre 標籤、研究進度（跨對話接續點）
│   ├── apk-inventory.md      # 封包、引擎、架構與資料格式盤點
│   ├── mechanics.md          # 主產物：遊戲機制、Mermaid 圖、關鍵證據與證據缺口
│   ├── content-catalogue.md  # (選用) 內容 ID 與摘要索引
│   ├── evidence/             # 結構化驗證輸出 JSON
│   └── probes/               # (選用) 鎖定 SHA-256 的輕量查核腳本
├── apks/                     # [本機限定] 原始 <game-slug>.xapk / .apk
├── extracted/                # [本機限定] 對應 <game-slug>/ 解包目錄
└── tools/                    # [本機限定] 可攜工具（jdk/apktool/jadx/rg/engines/）
```

---

## 環境建置（新機器重現）

前置需求：`uv`、`7-Zip`（Windows）。

```powershell
# 1. 建立 Python 虛擬環境
uv venv

# 2. 下載可攜版工具（Temurin JRE 21、apktool、jadx、ripgrep）到 tools/
powershell -ExecutionPolicy Bypass -File .\scripts\setup_tools.ps1
```

遊戲引擎專用工具（如 Unity 的 Il2CppDumper / AssetStudio、Unreal 的 FModel 等）依實際解包結果按需安裝至 `tools/engines/<engine>/`。

---

## 快速使用（支援 `.apk` / `.xapk` / `.apks`）

1. 將封包放入 `apks/`，檔名即為 `<game-slug>`（例如 `apks/my-game.xapk`）。
2. 執行解包與盤點：

```powershell
# 查看 apks/ <-> extracted/ <-> games/ 對應狀態
uv run scripts/extract_apk.py --list

# 完整解包（自動處理 XAPK 內的 manifest.json、Base APK、ABI Split、Asset Pack 與 OBB）
uv run scripts/extract_apk.py my-game

# 若只想先快速解包 raw 並偵測引擎（跳過耗時的 jadx）
uv run scripts/extract_apk.py my-game --skip-jadx
```

解包完成後會在 `extracted/<game-slug>/summary.json` 寫入樣本 `SHA-256`、套件版本、偵測到的引擎、Split APKs 與 OBB 清單。
