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
- [content-catalogue.md](content-catalogue.md) — 第 3～5 章詳細目錄（24 主動技、21 可學魔法、186 詞條、道具／藥水／卷軸、17 職業、63 圖騰、28 區域怪物）
- [difficulty-modes.md](difficulty-modes.md) — 簡單（`/E`）／普通（`/N`）／困難（`/H`）模式完整數值與規則差異
- [native-algorithms.md](native-algorithms.md) — `libgame.so` 原生 `brogue` / `astar` / `astar2` / `grid` 演算法與 ELF 位址分析
- `probes/` 與 `evidence/` — 可重現靜態探針腳本（`difficulty_diff_probe.py`、`catalogue_probe.py`）與結構化輸出 JSON

---

## 跨對話研究進度

- [x] **Stage 0**：XAPK 解包、SHA-256 紀錄、引擎與模組盤點（`apk-inventory.md`）
- [x] **Stage 1**：確認研究範圍（路線 B：依序完成第 1–5 章上層玩法與資料表分析）
- [x] **Stage 2**：完成 1–5 章核心機制、內容目錄、難度差異與原生演算法靜態分析
- [x] **Stage 3**：邊界檢查、更新總索引並推送至 GitHub

### 下一步交接
- `The Wild Darkness 1.4.31` 客戶端靜態研究（含原列 3 項可處理證據缺口）已全數完成，可直接供 `vibe-game-research` 引用。
- 唯一保留於證據缺口的是伺服器端遺跡開箱掉率（`sendOpenBox`），依研究範圍不予處理。
