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
  - **靜態確認**由 `libgame.so` 中的 `TinyFileSystem::Load`（`0x002404b0`）、`TinyFileSystem::decode`（`0x0023cc04`）與 `TinyFileSystem::Decompress`（`0x0023e52c`）讀取。
  - 封包格式為 8-byte 檔頭（`version=0`, `count=1116`）接續 1,116 筆 `[96-byte 編碼 Entry Header + zlib 壓縮或原始 Payload]`。
  - 內部檔案類型分布（共 **1,116** 檔）：
    - `.json`（274，粒子與骨骼資料）、`.lua`（**271，明文 Lua 原始碼**）、`.wav`（231）、`.png`（157）、`.atlas`（132）、`.mp3`（23）、`.plist`（19）、`.fnt`（6）、`app.bla`（1）、`.otc`（1）、`.xml`（1）。
- `raw/` 中未發現明文 `.sqlite` / `.db` 檔案；所有遊戲數值與設定表均以 Lua table 存放於 `media/script/data/`。

---

## 上層 Lua 腳本架構總覽（271 支）

| 目錄 | 檔案數 | 職責 | 關鍵代表檔案 |
| :--- | ---: | :--- | :--- |
| `media/script/` | 18 | 核心模擬、世界迴圈、地圖生成、物品工具與存檔 | `World.lua`、`GameData.lua`、`MapGenerator.lua`、`TileGround.lua`、`item_util.lua`、`buff.lua`、`userDB.lua` |
| `media/script/actor/` | 89 | 角色、怪物、建築、陷阱、門與地城設施 | `Player.lua`、`MyPlayer.lua`、`NPC.lua`、`Object.lua`、`Building.lua`、`Trap.lua`、`DropItem.lua`、`Merchant.lua` |
| `media/script/data/` | 44 | 遊戲靜態設定表與平衡常數 | `consttable.lua`、`monstertable.lua`、`itemtable.lua`、`recipetable.lua`、`cooktable.lua`、`maptable.lua`、`roomtable.lua`、`spawntable.lua`、`fsmtable.lua`、`bufftable.lua`、`skilltable.lua`、`spelltable.lua`、`jobtable.lua`、`totemtable.lua`、`optiontable.lua`、`evaltable.lua`、`drop1table.lua` / `drop2table.lua` |
| `media/script/wnd/` | 56 | UI 彈窗、製作／烹飪／修理介面、抽卡／圖騰／結局 | `Inventory.lua`、`BuildItemPopup.lua`、`CookPopup.lua`、`RepairPopup.lua`、`MerchantPopup.lua`、`TotemPopup.lua`、`GachaPopup.lua`、`WorldMap.lua`、`Ending.lua` |
| `media/script/util/` | 50 | UI 元件、序列化、計時器與工具函式 | `sqdata.lua`、`tfs.lua`、`DataDumper.lua` |
| `media/script/common/` | 12 | LuaSocket / HTTP / MD5 網路層 | `http.lua`、`asynchttp.lua` |

---

## 建議補充工具（`tools/engines/`）

- 已於專案 `.venv` 安裝 `pyelftools 0.33` 與 `capstone 5.0.9`（用於 ELF 符號與反組譯查核）。
- 因遊戲邏輯與資料表幾乎全部以明文 Lua 存在於封包內，**不需要額外安裝大型引擎工具（Unity/Ghidra）**即可進行大部分遊戲機制研究；僅在後續需要深挖 C++ `brogue` / `grid` / `astar` 細部演算法時再評估是否需要。
