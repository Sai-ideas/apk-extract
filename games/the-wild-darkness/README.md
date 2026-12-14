# The Wild Darkness (1.4.31)

- **Slug**：`the-wild-darkness`
- **Package Name**：`com.ctugames.km2`
- **版本**：`1.4.31`（`versionCode: 1431`）
- **類型標籤（對齊 `vibe-game-research`）**：`roguelike`、`survival`、`turn-based`
- **引擎架構**：Cocos2d-x + Lua（ARM64 原生 `libgame.so` + 自訂資源封包 `assets/bpk.png`）
- **來源樣本**：`apks/the-wild-darkness.xapk`（本機限定，不上 Git）
- **樣本 SHA-256**：`4c9d0ae74dac44c856aea7e147b1cd74677d8904392bda21f9553a97732640ce`

---

## 檔案導覽

- [apk-inventory.md](apk-inventory.md) — Stage 0 封包結構、原生引擎符號與資料格式盤點
- `mechanics.md` — *(尚未建立，待 Stage 1 確認研究範圍後開始)*

---

## 跨對話研究進度

- [x] **Stage 0**：XAPK 解包、SHA-256 紀錄、引擎與模組盤點（`apk-inventory.md`）
- [ ] **Stage 1**：與使用者確認優先研究的系統模組（與 `vibe-game-research` 需求對齊）
- [ ] **Stage 2**：逐系統靜態分析並建立 `mechanics.md`（與必要之 `probes/`、`evidence/`）
- [ ] **Stage 3**：邊界檢查、更新總索引並推送至 GitHub

### 下一步交接
- 已確認核心底層模組（`brogue` 地城生成、`grid` 格狀地圖／視野、`astar` / `astar2` 尋路）位於 `libgame.so`（ARM64 ELF，含 4,398 個 C++ 符號），其餘上層遊戲邏輯與設定表推測位於 `assets/bpk.png` 封包內。
- 等待 Stage 1 確認要先從哪個系統切入（例如：先分析 `libgame.so` 內的 `brogue` / `grid` / `astar` 演算法，或進一步檢視封包／Java 介面層）。
