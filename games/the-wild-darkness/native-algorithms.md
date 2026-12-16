# The Wild Darkness 1.4.31 原生 C++ 演算法分析（`libgame.so`）

本文件針對 `config.arm64_v8a.apk` 內的 `lib/arm64-v8a/libgame.so`（ARM64 ELF，`4,299,264` bytes）進行靜態符號與 `luaL_Reg` 綁定分析，還原 Lua 層所呼叫的四大原生底層模組：`brogue`（地城與野外生成）、`astar` / `astar2`（尋路、視野與射線）、`grid`（空間查詢）。

以下位址均為 `libgame.so` ELF 虛擬位址（靜態確認）。

---

## 1. `brogue` 地城與地形生成引擎（`0x0021d16c–0x0022d3c0`）

- **模組入口**：`_Z14luaopen_brogueP9lua_State`（`0x002290c8`），註冊表位於 `0x0041abe0`，共暴露 **33 個 Lua 函式**。
- **演算法血統（靜態確認）**：核心架構直接移植自開源經典 Roguelike **Brogue**（`Architect.c`、`Dijkstra.c`、`Grid.c`、`Random.c`），並由開發團隊擴充了迷宮生成器（`designMazeDFS`、`designMazePrim`）、特殊房拼接（`attachSpecialRooms`、`insertRoomAt2`）與帶轉彎懲罰的走廊連接器（`_connectHallway`）。

### 1.1 房間形狀生成器（9 種）

| 原生符號 | ELF 位址 | 大小 | 職責 |
| :--- | :--- | ---: | :--- |
| `designEntranceRoom` | `0x0021eda0` | 212 B | 入口起始房模板 |
| `designCrossRoom` | `0x0021ee74` | 336 B | 十字形交疊房間 |
| `designSymmetricalCrossRoom` | `0x0021efc4` | 452 B | 對稱十字房 |
| `designSmallRoom` | `0x0021f188` | 192 B | 小型矩形房 |
| `designCircularRoom` | `0x0021f248` | 132 B | 圓形房 |
| `designChunkyRoom` | `0x0021f2cc` | 480 B | 不規則塊狀房（疊加圓形／Blob） |
| `designCavern` | `0x0021e61c` | 308 B | 細胞自動機洞穴（呼叫 `createBlobOnGrid` / `cellularAutomataRound`） |
| `designMazeDFS` | `0x0021e750` | 900 B | 深度優先搜尋（DFS）迷宮房（擴充） |
| `designMazePrim` | `0x0021ead4` | 716 B | Prim 最小生成樹迷宮房（擴充） |
| `designRandomRoom` | `0x00220158` | 408 B | 依權重隨機分派上述房型 |

### 1.2 房間拼接、迴路打通與湖泊連通性保護

| 階段 | 關鍵函式與位址 | 演算法行為 |
| :--- | :--- | :--- |
| **門位與碰撞檢測** | `chooseRandomDoorSites` (`0x21f6f0`)、`directionOfDoorSite` (`0x21f4ac`)、`roomFitsAt` (`0x2202f0`)、`checkBlockRoom` (`0x220478`) | 從既有房間邊界挑選候選門位，檢查新房間或走廊是否與現有結構重疊或越界。 |
| **房間與走廊接入** | `attachHallwayTo` (`0x21f8c8`)、`insertRoomAt` (`0x21e380`)、`insertRoomAt2` (`0x21dda0`)、`attachRooms` (`0x223ef4`)、`attachSpecialRooms` (`0x220538`) | 嘗試直接貼牆接門或拉出走廊接房；特殊房（Boss／寶庫／預設模板）走 `attachSpecialRooms`（3,156 B）。 |
| **自訂走廊尋路** | `_Z15_connectHallwayP9lua_State` (`0x22ab6c`)、`_Z6SearchPPiiiiRK6IPointS3_` (`0x22a034`)、`_Z10countTurns` (`0x229174`) | 在指定兩點間搜尋走廊路徑並計算轉彎次數（`countTurns`），避免走廊過度曲折。 |
| **防死路與地形平滑** | `addLoops` (`0x21d554`)、`smoothGrid` (`0x21d1c8`)、`finishWalls` (`0x221190`)、`finishDoors` (`0x2226dc`) | 打通額外迴路降低單行死路比例，最後統一收斂牆面與門格。 |
| **湖泊與連通性檢查** | `designLakes` (`0x22229c`)、`lakeFloodFill` (`0x222000`)、`lakeDisruptsPassability` (`0x2221e4`)、`cleanUpLakeBoundaries` (`0x21d940`) | 生成水域／熔岩湖前先以 `lakeDisruptsPassability` 檢驗是否會切斷可通行連通圖，避免生成死圖。 |
| **瓶頸與距離場分析** | `analyzeMap` (`0x22313c`, 3,068 B)、`dijkstraScan` (`0x22b478`)、`calculateDistances` (`0x22b4d8`)、`pdsUpdate` (`0x22ad30`) | 透過 Dijkstra 距離場（PDS）與連通分量掃描找出地形瓶頸（choke points），供 `MapGenerator.lua` 決定鑰匙、陷阱與探索物位置。 |

### 1.3 暴露給 Lua 的 33 個 `brogue` 介面（`0x0041abe0`）

- **生命週期與畫布**：`init` (`0x226954`)、`beginDig` (`0x226928`)、`endDig` (`0x226904`)、`cancelDig` (`0x22572c`)、`finishDig` (`0x226838`)、`release` (`0x2261b4`)、`getLastError` (`0x226024`)
- **房間與地形操作**：`setOption` (`0x226c1c`)、`setTileCatalog` (`0x2279ac`)、`setAutoGenerator` (`0x227c58`)、`addFirstRoom` (`0x228ef0`)、`addRoom` (`0x228be8`)、`addPath` (`0x2268b8`)、`addLakes` (`0x226630`)、`smoothGrid` (`0x226854`)、`connectHallway` (`0x22ab6c`)
- **格點讀寫與圖形運算**：`setTile` (`0x225eac`)、`setGrid` (`0x225e20`)、`getGrid` (`0x22646c`)、`getMap` (`0x226528`)、`createGrid` (`0x225fe4`)、`releaseGrid` (`0x225708`)、`designRoom` (`0x225f3c`)、`mergeGrid` (`0x2259c8`)、`fitGrid` (`0x225750`)、`rotateGrid` (`0x225580`)
- **分析與亂數工具**：`analyzeMap` (`0x2269d4`)、`distance` (`0x226654`)、`distanceMap` (`0x2261d0`)、`rand` (`0x225dc4`)、`srand` (`0x22617c`)、`concatInt8` (`0x2260cc`)、`splitInt8` (`0x226048`)

---

## 2. `astar` 與 `astar2` 尋路、視野（LOS）與射線系統

遊戲內建兩代尋路模組，目前主戰場 `world.ground.pathFinder` 使用強化版的 **`astar2`**：

| 模組 | 入口與方法表位址 | 功能定位 | 關鍵方法（附位址） |
| :--- | :--- | :--- | :--- |
| **`astar`** | `luaopen_astar` (`0x1a0ba0`)<br>方法表 `0x0041a090`（19 函式） | 基礎格點 A* 尋路 | `Init` (`0x19eb78`)、`SetWalkability` (`0x1a0534`)、`Goto` (`0x19f1c4`)、`CanGoto` (`0x19f9f8`)、`GotoCircleArea` (`0x19ef48`)、`GetNextPos` (`0x19fe00`) |
| **`astar2`** | `luaopen_astar2` (`0x1a7d90`)<br>方法表 `0x0041a1f0`（29 函式） | **整合 A* 尋路 ＋ 視野（LOS）＋ 投射物射線** | **尋路**：`Goto` (`0x1a5c34`)、`CanGoto` (`0x1a67b0`)、`Gotolist` (`0x1a79f0`)、`GetPathLength` (`0x1a4408`)<br>**視野**：`SetVisibility` (`0x1a5314`)、`ComputeLOS` (`0x1a7830`)、`LOS` (`0x1a4a84`)、`CanVisible` (`0x1a6388`)<br>**射線**：`Raycast` (`0x1a6118`)、`Raywalk` (`0x1a585c`)、`Raythrow` (`0x1a59a0`)、`Raylist` (`0x1a34e8`) |

> **設計亮點**：將 `Raycast`（視線/法術射線）、`Raythrow`（投擲物軌跡）、`Raywalk`（衝鋒/位移阻擋）與 `ComputeLOS`（戰爭迷霧與偵察視野）直接下沉到 C++ `astar2`，確保每回合大量怪物 AI 與玩家偵察查詢不致在 Lua 層形成效能瓶頸。

---

## 3. `grid` 空間索引模組（`0x001aa2a8`）

- **模組入口**：`_Z12luaopen_gridP9lua_State`（`0x001aa2a8`），方法表位於 `0x0041a400`（10 函式）。
- **職責**：維護場上所有角色與互動物件的 2D 空間索引（`world.grid`），提供 5 種空間查詢原語：
  - `QueryObjects` (`0x1a9f68`)：點／半徑物件查詢
  - `QueryNearestObjects` (`0x1a9430`)：依距離排序的最近物件
  - `QueryNearestObjectsPriority` (`0x1a7f68`)：帶優先權重排序（用於自動鎖敵與互動優先級）
  - `QueryNearestObjectsAABB` (`0x1a8828`)：矩形範圍查詢
  - `QueryNearestObjectsSector` (`0x1a9780`)：扇形範圍查詢（用於揮砍／錐形技能判定）
