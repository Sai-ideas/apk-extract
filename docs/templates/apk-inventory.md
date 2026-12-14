# <遊戲名稱> APK / XAPK 盤點

- **Slug**：`<game-slug>`
- **來源檔名**：`<filename>.apk / .xapk`
- **樣本 SHA-256**：`<sha256>`
- **Package Name**：`<com.example.game>`
- **版本**：`<versionName> (<versionCode>)`
- **偵測引擎**：`<Unity (IL2CPP) / Unity (Mono) / Unreal / Cocos / Native ...>`

## 封包結構（XAPK / Split APKs / OBB）

| 檔案 | 用途 | 備註 |
| :--- | :--- | :--- |
| `base.apk` | DEX 程式碼與主資源 | |
| `config.arm64_v8a.apk` | ARM64 原生函式庫 | |
| *(OBB / Asset Pack)* | | |

## 原生函式庫與架構

- **ABIs**：`arm64-v8a` / `armeabi-v7a`
- **關鍵 `.so`**：
  - `lib...so`：用途說明

## 資源與資料格式

- **設定表／資料庫**：SQLite / JSON / Protobuf / ScriptableObject / FlatBuffers ...
- **本地化文字**：位置與格式
- **主要遊戲素材**：AssetBundle / `.pak` / `assets/`

## 建議補充工具（`tools/engines/`）

- [ ] `<工具名稱>`：用途說明
