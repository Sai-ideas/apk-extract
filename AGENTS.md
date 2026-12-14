# Agent Research Instructions — apk-extract

本 repo（`https://github.com/Sai-ideas/apk-extract`）專注於從 Android APK / XAPK 靜態分析遊戲機制與系統設計，作為 `https://github.com/Sai-ideas/vibe-game-research` 的上游證據與資料來源。

## 核心原則

1. **只研究機制，不留侵權資產與完整原始碼**
   - GitHub 只保存：環境建置腳本、分析文件、Mermaid 流程圖、結構化 metadata 證據（`evidence/*.json`）、輕量探針腳本（`probes/`），以及**僅作為遊戲機制證據的精簡關鍵程式碼片段**。
   - **嚴禁提交**：`.apk` / `.xapk` / `.apks` / `.obb`、解包後的完整檔案、完整反編譯碼、圖片／音訊／模型等原始素材、`tools/` 內的二進位執行檔。
2. **三處 `<game-slug>` 一對一對應**
   - 本機原始檔：`apks/<game-slug>.apk`（或 `.xapk` / `.apks`）
   - 本機解包檔：`extracted/<game-slug>/`
   - GitHub 研究成果：`games/<game-slug>/`
   - 每份研究必須記錄樣本檔名、版本與 `SHA-256`，確保無法上 Git 的樣本仍可精確核對與重現。
3. **證據紀律（對齊 `vibe-game-research`）**
   - 嚴格區分：**靜態確認**（直接程式碼、資料表、呼叫關係）、**推論**（由部分欄位或結構推斷）、**無法由客戶端確認**（伺服器邏輯或缺少證據）。
   - 每個重要機制結論都必須附可核對位置（類別／方法／資源路徑／位址）或簡短關鍵片段。
   - 未確認項目一律集中列於 `mechanics.md` 文末的「證據缺口與重現」，不得補腦或假稱已驗證。
4. **跨對話接續**
   - 不使用 GitHub Issues；每款遊戲的進度、已完成章節與下一步交接資訊統一維護在 `games/<game-slug>/README.md`。
   - 新對話開始時，先讀本檔與目標遊戲的 `games/<game-slug>/README.md` 即可接續。

## 標準工作流程

1. **Stage 0（解包與盤點）**：執行 `uv run scripts/extract_apk.py <game-slug>`，依結果建立 `games/<game-slug>/README.md` 與 `apk-inventory.md`。若發現需要特定遊戲引擎工具（如 Unity 的 Il2CppDumper / AssetStudio），再安裝至 `tools/engines/<engine>/`。
2. **Stage 1（確認研究範圍）**：與使用者確認本次要深入的系統模組（對齊 `vibe-game-research` 需求）。
3. **Stage 2（靜態分析與證據化）**：逐模組更新 `games/<game-slug>/mechanics.md`（參考 `docs/templates/mechanics.md`），必要時新增 `content-catalogue.md`、`probes/` 與 `evidence/*.json`。
4. **Stage 3（檢查與提交）**：確認 `git status` 無任何大型二進位或違規檔案，更新根目錄 `README.md` 的遊戲索引表後提交。
