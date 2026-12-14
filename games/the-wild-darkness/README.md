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
- [mechanics.md](mechanics.md) — Stage 2 全五章遊戲機制分析（核心生存、地圖生成、戰鬥與 AI、製作經濟、職業圖騰與存檔）

---

## 跨對話研究進度

- [x] **Stage 0**：XAPK 解包、SHA-256 紀錄、引擎與模組盤點（`apk-inventory.md`）
- [x] **Stage 1**：確認研究範圍（路線 B：依序完成第 1–5 章上層玩法與資料表分析）
- [x] **Stage 2**：完成 1–5 章靜態分析並撰寫 `mechanics.md`
- [x] **Stage 3**：邊界檢查、更新總索引並推送至 GitHub

### 下一步交接
- `mechanics.md` 已完成全部 5 大系統的核心機制與公式靜態確認，可直接作為 `vibe-game-research`（`roguelike` / `survival` 類型研究）的上游參考資料。
- 後續若需延伸，可選擇：
  1. 撰寫 `probes/` 腳本輸出 `/E`、`/N`、`/H` 難度差異或 `content-catalogue.md`；
  2. 走路線 A 深挖 `libgame.so` 內的 C++ `brogue` / `grid` / `astar` 原生演算法細節。
