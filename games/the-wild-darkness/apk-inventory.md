# The Wild Darkness 1.4.31 APK / XAPK 盤點

- **Slug**：`the-wild-darkness`
- **來源檔名**：`the-wild-darkness.xapk`（原檔名 `The Wild Darkness-1.4.31.xapk`）
- **XAPK SHA-256**：`4c9d0ae74dac44c856aea7e147b1cd74677d8904392bda21f9553a97732640ce`
- **Base APK SHA-256**：`c749c9d6cf293dffbfb146c1e07cfd857a5b028385f584abb93bc6abead2d068`
- **Package Name**：`com.ctugames.km2`
- **版本**：`1.4.31`（`versionCode: 1431`）
- **偵測引擎**：**Cocos2d-x + Lua**（自訂 C++ 擴充模組，含 Spine、DragonBones、Box2D、TinyXML）

---

## 封包結構（XAPK Split APKs）

| 檔案 | 大小 | 用途 | 備註 |
| :--- | ---: | :--- | :--- |
| `com.ctugames.km2.apk` | 155.5 MB | Base APK（`classes.dex`、`AndroidManifest.xml`、`assets/bpk.png`） | 遊戲 Java 外殼與主資產封包 |
| `config.arm64_v8a.apk` | 4.3 MB | ARM64 原生函式庫 | 內含唯一 `.so`：`lib/arm64-v8a/libgame.so` |
| `config.en.apk` | 20.9 KB | 英文 Android 資源分包 | |
| `config.xxhdpi.apk` | 67.4 KB | 圖示／密度資源分包 | |
| `manifest.json` | 372 B | XAPK 封包描述檔 | `xapk_version: 2` |

無 OBB 擴充檔。

---

## Java 層盤點（`classes.dex`）

- 僅有單一 `classes.dex`，遊戲本體套件 `com.ctugames.km2` 下只有兩個類別：
  - `com.ctugames.km2.TiredBirds`（主 Launcher Activity，負責 Android 生命週期、權限、內購／廣告 SDK 橋接與載入原生引擎）
  - `com.ctugames.km2.R`
- 整合的第三方 SDK（由 `AndroidManifest.xml` 靜態確認）：
  - Google Play Billing (`8.0.0`)、Google Play Games Services、AdMob、Unity Ads、AndroidX WorkManager。

---

## 原生函式庫盤點（`lib/arm64-v8a/libgame.so`）

- **格式**：64-bit ARM64 (`aarch64`) ELF，大小 `4,299,264` bytes（約 4.3 MB）。
- **符號保留度**：含 **4,398 個 C++ mangled 符號**（靜態確認），非常利於直接辨識引擎與底層遊戲模組。
- **偵測到的底層引擎與中介軟體**：
  - Cocos2d-x、Lua（含 `bit32`、`utf8`、`struct`、`json`、`zlib`、`md5`、`socket`）
  - Spine（2D 骨骼動畫）、DragonBones、Box2D（物理）、TinyXML、FreeType、libpng、OpenGL ES。
- **暴露給 Lua 的關鍵遊戲／演算法模組**（由 `luaopen_*` 符號靜態確認）：
  - `luaopen_brogue`：Brogue 風格地城／地圖生成模組
  - `luaopen_grid`：格狀地圖／視野／網格運算模組
  - `luaopen_astar` / `luaopen_astar2`：A* 尋路演算法
  - `luaopen_physics`：Box2D 物理介面
  - `luaopen_spine` / `luaopen_dbones`：骨骼動畫介面
  - `luaopen_xml` / `luaopen_json` / `luaopen_zlib`：資料解析與解壓介面

---

## 資源與資料格式

- `assets/bpk.png`（`150,703,728` bytes，約 150.7 MB）：
  - **非標準 PNG**：檔案前 32 bytes 為 `00 00 00 00 5c 04 00 00 5b b6 00 29 9d 86 17 4c 2c b7 06 08 12 ee 77 1a 2c b7 06 08 12 ee 77 1a`（可見重複 8-byte 區塊，為自訂／編碼封包，以 `.png` 副檔名避免 Android aapt 二次壓縮）。
  - 推測存放上層 Lua 腳本、遊戲數值設定表、本地化文字與圖音資源（尚待 Stage 2 進一步確認）。
- `raw/` 中未發現明文 `.sqlite` / `.db` 檔案。

---

## 建議補充工具（`tools/engines/`）

因本遊戲為 **ARM64 原生 C++ (`libgame.so`) + Lua**（非 Unity / Unreal），不需要安裝 Unity 工具；若 Stage 2 需深入分析 `libgame.so` 的 `brogue` / `grid` / `astar` 演算法，可按需加入：
- [ ] **Python `pyelftools` + `capstone`**（透過 `uv add pyelftools capstone` 安裝於 `.venv`，比照 `Darkness-Survival` 的靜態探針模式）
- [ ] **Ghidra**（可選，若需對 `libgame.so` 做完整 C++ 反編譯與交叉引用分析，可安裝至 `tools/engines/ghidra/`）
