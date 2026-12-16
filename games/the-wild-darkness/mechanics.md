# The Wild Darkness 1.4.31 遊戲機制分析

本文件以 Android XAPK（`com.ctugames.km2` 1.4.31）的靜態分析為依據，整理核心回合與生存循環、地圖與地城生成、戰鬥與 AI、製作與物品經濟，以及職業／圖騰／跨局進度。各節保留可核對的腳本路徑、函式名稱、資料表欄位或精簡關鍵程式碼片段；無法由客戶端確定的規則集中列於文末。

- **樣本 SHA-256**：`4c9d0ae74dac44c856aea7e147b1cd74677d8904392bda21f9553a97732640ce`（Base APK：`c749c9d6cf293dffbfb146c1e07cfd857a5b028385f584abb93bc6abead2d068`）
- **分析方法**：靜態確認（詳見 [方法論](../../docs/methodology.md)）
- **相關文件**：[遊戲總覽](README.md) · [封包盤點](apk-inventory.md) · [內容與效果目錄](content-catalogue.md) · [難度模式差異](difficulty-modes.md) · [原生 C++ 演算法](native-algorithms.md)

| 想查的內容 | 位置 |
| :--- | :--- |
| 回合時間、日夜天氣、體溫／飢餓／口渴／疲勞／污染與復活 | [1. 核心回合與生存循環](#1-核心回合與生存循環) |
| 世界區域結構、野外與地城生成、房間模板與刷怪 | [2. 地圖與地城生成](#2-地圖與地城生成) |
| 命中／閃避／暴擊／傷害公式、怪物 FSM AI、技能與魔法 | [3. 戰鬥、AI、技能與魔法](#3-戰鬥ai技能與魔法) |
| 製作科技樹、烹飪、裝備詞條、強化修理與商人估價交易 | [4. 製作、烹飪、建築與經濟](#4-製作烹飪建築與經濟) |
| 職業解鎖、圖騰／藍圖跨局成長、多結局與存檔／伺服器界線 | [5. 職業、圖騰與跨局進度](#5-職業圖騰與跨局進度) |
| 未確認項目與重現方式 | [證據缺口與重現](#證據缺口與重現) |

---

## 1. 核心回合與生存循環

### 1.1 時間與行動點（AP）尺度（靜態確認）

本遊戲為**以 AP（Action Point）驅動時間推進的回合制生存 Roguelike**，每個動作消耗對應 AP，世界狀態與角色生存指標皆依消耗的 `AP` 累計結算：

- **基本單位**：`1 回合（한턴）= 10 AP`，`1 AP = 1 遊戲分鐘`（`consttable.lua`：`["한턴"]=10`、`["AP당분"]=1`）。
- **一天長度**：`1440 AP = 24 小時`（`GameData.lua:4930` `GetDay(T) = math.floor(T * const("AP당분") / 1440)`）。
- **月相週期**：每 5 天一個循環（`GameData.lua:4934` `GetMoonZone(T) = GetDay() % 5`）。
- **四段時區（`consttable.lua` `["시간대"] = {4, 6, 18, 21}`，`GameData.lua:4942` `GetTimeZone`）**：
  - `04:00–05:59`：早晨（zone 3）
  - `06:00–17:59`：白天（zone 4）
  - `18:00–20:59`：傍晚（zone 1）
  - `21:00–03:59`：夜晚（zone 2）
- **跨天與地圖等級追趕（`GameData.lua:3424–3463` `UpdateGameT` / `UpdateGame`）**：
  - 每次跨天會加計冒險分數、更新任務與職業解鎖天數（`_D["오픈직업"][job]`），並觸發 `CheckNewJob()` 與 `CheckAvatar()`。
  - 若當前地圖等級低於玩家等級，每經過 `맵레벨증가틱 = 28800 * max(1, 5*Lv/(8000+Lv))` AP（基準 **20 天**），地圖等級自動 +1（上限為玩家等級）。

```mermaid
flowchart TD
    A[玩家執行動作消耗 AP] --> B[UpdateGame: 推進 _S.T 與地圖等級/襲擊風險]
    B --> C[場上物件 onResetTurn / 野外 UpdateWeather]
    C --> D[MyPlayer:onResetTurn]
    D --> E[更新疾病 / 體感冷熱累計 / 兩階生存 Debuff]
    E --> F[結算體溫 / 污染與墮落 / 魔力不穩定]
    F --> G[結算 HP・EP 再生 / 飢餓・口渴・疲勞累計 / 冷卻扣減]
    G --> H{HP <= 0?}
    H -->|是| I[MyPlayer:die -> 復活彈窗或 Game Over]
    H -->|否| J[視野偵察 investigate -> 進入下一回合]
```

### 1.2 環境氣溫與天氣系統（靜態確認）

- **日夜氣溫曲線（`GameData.lua:4499–4538` `GetTemperature`、`consttable.lua` `["기온변화"]`）**：
  - 每張地圖有 `[min, max]` 氣溫區間，於 **04:00 達最低溫、16:00 達最高溫**，變化斜率為 `0.1 × (max - min) / 小時`，並限制在 `[min, max]`。
  - 玩家所在格會再疊加地形熱源（`world.ground:getTemperature(x, y)`）與火把加溫（`횃불기온증가 = 2 - (최저기온 - 30) / 15`）；若有「陰影（`그늘`）」則套用 `min(기온, 4 + 기온*3/4)`。
- **天氣更新（`GameData.lua:4540–4574` `UpdateWeather`）**：
  - 僅在野外地圖執行，每 `100 AP`（`날씨갱신주기`）依地圖藍圖 `mapBP["날씨"]` 權重抽取天氣與持續時間。
  - 當抽到「雨（`비`）」且當前氣溫 `< 0` 時，自動轉為「雪（`눈`）」。

### 1.3 兩階生存指標與疾病系統（靜態確認）

`MyPlayer:onResetTurn(AP)`（`media/script/actor/MyPlayer.lua:1037–1264`）統一結算所有生存指標，採用**「一般指標 → 一階 Debuff → 持續累積惡化為二階致命 Debuff／疾病」**的雙層壓力設計（數值來源：`media/script/data/evaltable.lua`、`consttable.lua`）：

| 生存指標 | 上限 / 區間 | 累積公式（基準） | 一階 Debuff（觸發條件與懲罰） | 二階惡化 / 疾病（觸發條件與懲罰） |
| :--- | :--- | :--- | :--- | :--- |
| **飢餓（`허기`）** | `0..120` | 每 `100 AP` 增加 `1.05^(防具力不足) - 活動性/100` | **飢餓（`배고픔`）**：`허기 >= 100`；HP 再生 -100%、EP 再生週期 +100% | **營養不良（`영양실조`）**：維持飢餓 `>= 800 AP`；攻擊力 -12%，每 `30 AP` 扣 `MaxHP / 60` |
| **口渴（`갈증`）** | `0..120` | 每 `100 AP` 增加 `1` | **口渴（`목마름`）**：`갈증 >= 100`；HP 再生 -100% | **脫水（`탈수`）**：維持口渴 `>= 800 AP`；EP 再生 -100%，每 `20 AP` 扣 `MaxHP / 60` |
| **疲勞（`피로도`）** | `0..120` | 每 `(10 + 體) × 5 AP` 增加 `2.4` | **疲勞（`피곤함`）**：`피로도 >= 100`；EP 再生週期 +100% | **力竭（`탈진`）**：維持疲勞 `>= 800 AP`；魔攻 -20%、EP 再生 -100%、命中/閃避 -20，每 `50 AP` 有 `30%` 機率強制昏睡 |
| **體溫（`체온`）** | `-100..+100` | 體感 `T_eff = 氣溫 + 保溫 - 清涼`；冷 `<= 10` / 熱 `>= 30` 時每 `30 AP` 偏移 | **寒冷（`추움`）**：`추운기간 > max(0, 50+(기온-10)*5)`（飢餓/疲勞 +10%）<br>**炎熱（`더움`）**：`더운기간 > max(0, 50+(30-기온)*7)`（口渴週期 -20、飢餓 +5%） | **失溫（`저체온`）**：`체온 <= -100`（每 `20 AP` 扣 `MaxHP / 120`）；維持 `>= 500 AP` 觸發**流感（`독감`）**<br>**高熱（`고열`）**：`체온 >= 100`；維持 `>= 500 AP` 觸發**中暑（`열사병`）** |
| **污染（`오염`）** | `0..100` | 依所在格 `getDarkforce(x,y)` 累加 | **墮落（`타락`）**：`오염 >= 100` 觸發，需降至 `<= 20` 才解除（磁滯設計） | 墮落期間每 `100 AP` 扣 `1% MaxHP`（`MyPlayer.lua:1144–1148`） |

- **HP 與 EP 自然再生（`evaltable.lua`）**：
  - `HP 再生量 = ((Lv/10)^2 / 2 + (Lv/10)*2 + 10) / 5`，每 `2000 / (體 + 10) AP` 觸發一次。
  - `EP 再生量 = min(1, 3/8 + Lv/230)`，每 `200 / (智 + 體) AP` 觸發一次。
- **生存本能（`생존 본능`）**：當 `허기 >= 90`、`피로도 >= 90`、`갈증 >= 90` 同時成立時，自動獲得 `+15 閃避`（`MyPlayer.lua:1123–1127`、`evaltable.lua`）。
- **疾病清單（`consttable.lua` `["질병 목록"]`）**：狂犬病（`광견병`）、流感（`독감`）、魔力中毒（`마력 중독`）、食物中毒（`식중독`）、中暑（`열사병`）。

> **關鍵證據片段**（`media/script/actor/MyPlayer.lua:1174–1186`，已還原 UTF-8 字串）：
> ```lua
> _S:add("오염", world.ground:getDarkforce(self.tile.x, self.tile.y), 0, ev("최대 오염"));
> _S:add("생명력", math.max(0, bf("생명력 재생")), 0, bf("최대 생명력"), bf("생명력 재생틱"), AP);
> _S:add("에너지", math.max(0, bf("에너지 재생")), 0, bf("최대 에너지"), bf("에너지 재생틱"), AP);
> _S:add("허기",   math.max(0, bf("배고픔 증가량")), 0, bf("최대 배고픔"), bf("배고픔 증가량틱"), AP);
> _S:add("갈증",   math.max(0, bf("목마름 증가량")), 0, bf("최대 목마름"), bf("목마름 증가량틱"), AP);
> _S:add("피로도", math.max(0, bf("피로도 증가량")), 0, bf("최대 피곤함"), bf("피로도 증가량틱"), AP);
> ```

### 1.4 死亡、復活與轉生（靜態確認）

- **死亡流程（`MyPlayer.lua:593–655` `MyPlayer:die`）**：HP 歸零時立即呼叫 `userDB.Save()` 鎖定死亡狀態並跳出復活彈窗（`부활팝업`）：
  - 選擇 **Game Over**：將 `_S.playing = 0`，進入 `world:gameOver()` 結算遺跡獎勵。
  - 選擇 **復活（Ankh / 星鑽）**：透過 `TryConnect()` 向伺服器驗證扣款，成功後 `_S["부활"] + 1` 並原地／回傳送點復活。
- **轉生（`MyPlayer.lua:553–591` `MyPlayer:reborn`）**：透過人類大砲／轉生機制結束當局時，將 `_S.playing = 2`、記錄轉生區域成就並進入 `world:reborn()`。

---

## 2. 地圖與地城生成

### 2.1 Lua 編排 + C++ Brogue 原生生成器架構（靜態確認）

地圖生成採**「Lua 策略編排（`MapGenerator.lua`）＋ C++ 原生 `brogue` 模組（`libgame.so` `luaopen_brogue`）」**的混合架構：

- **確定性種子**：入口 `GenerateMap(seed, oldMap)`（`MapGenerator.lua:1–20`）先呼叫 `brogue.init(seed, MAP_W, MAP_H)` 初始化地形畫布。
- **交易式重試迴圈（`MapGenerator.lua:2375–2428`）**：每次生成以 `brogue.beginDig()` 開始，在 `xpcall` 內依地圖類型執行對應挖掘器；若發生空間不足、關鍵物件或鑰匙無法放置等失敗，立即呼叫 `brogue.cancelDig(handle)` 並**回滾 `_S["아이템정보"]`、`_S["고유번호"]` 與 `_S["열쇠번호"]`**，最多重試 `_Z.GenerateDigCount` 次，成功才呼叫 `brogue.endDig(handle)` 與 `brogue.finishDig()`。

```mermaid
flowchart TD
    A[GenerateMap seed] --> B[brogue.init seed, W, H]
    B --> C[brogue.beginDig]
    C --> D{地圖類型分派}
    D -->|小屋/帳篷| E1[digHouse: 單房+門口+火把牆]
    D -->|地城/Boss層| E2[digDungeon: 入口房+上下樓梯+次級地城入口+房間與鎖門鑰匙]
    D -->|野外| E3[digField: 開放地形+遠距出入口+防死路破牆 addPath]
    D -->|大廳| E4[digLobby]
    E1 & E2 & E3 & E4 --> F{xpcall 成功?}
    F -->|失敗| G[brogue.cancelDig + 回滾物品/UID/鑰匙編號 -> 重試]
    F -->|成功| H[brogue.endDig / finishDig]
    H --> I[makeResourceObjects / makeExploreObjects 依 analyzeMap 瓶頸與距離圖配置資源與探索物]
    I --> J[依 spawntable 配置怪物與物件 -> brogue.getMap]
```

### 2.2 四類地圖與關鍵配置規則（靜態確認）

| 地圖類型 | 生成函式（`MapGenerator.lua`） | 關鍵結構與規則 |
| :--- | :--- | :--- |
| **地城** | `digDungeon`（L2186–2373） | 依藍圖 `bp["일반 방의 개수"]` 決定房間數（**Boss 層強制為 `0`**，僅生成入口／Boss 結構）；配置上層樓梯（或 `우회탈출` 脫出傳送門）、下層樓梯、隱藏次級地城入口（`작은 던전` / `레어 던전` / `에픽 던전`），再依機率為房間配置上鎖門與對應鑰匙（`const("문여는열쇠")`）。 |
| **野外** | `digField`（L1786–2149） | 以 `roomType=6` 建立開放基礎地形；使用 `brogue.distance()` 篩選遠距且靠牆的區域出入口（`choiceStair`）；最後呼叫 `brogue.addPath(handle, const("돌아가는지형 벽 뚫음"))` 打通繞路通道以減少死路。 |
| **資源與探索物** | `makeResourceObjects`（L2433）<br>`makeExploreObjects`（L2562） | 透過 `brogue.analyzeMap()` 辨識地形瓶頸點（`chokePoint`）與 `brogue.distanceMap(startx, starty)` 距離場，控制陷阱、寶箱、資源點與設施的分布位置。 |
| **世界區域與藍圖** | `maptable.lua`（118 筆含難度變體，**38 個基礎區域**）<br>`mapbptable.lua`（155 筆） | 涵蓋主線野外生態系（森林、草原、荒地 1–3、凍原 1–3、沙漠、熱帶、無光廢墟、沉默大地、遺忘大地、試煉之地等）、陌生之地（`낯선 ...`）與終局／特殊地城（無限地城、精靈王世界、墮落精靈王世界、冰封城堡、命運地城等）。 |

### 2.3 怪物重生與日夜睡眠分布（靜態確認）

- **重生週期（`consttable.lua`）**：依「野外／地城」與「敵對／中立／大型中立／小型中立」分開計時（例：地城敵對怪 `420–600 AP`、野外敵對怪 `480–720 AP`、中立大型怪 `1200–1680 AP`）。
- **日夜睡眠機率（`consttable.lua` `["몬스터잠자는상태"]`）**：
  - **白天**：野外敵對怪 `70%` 睡眠、地城敵對怪 `50%` 睡眠、中立怪 `30%` 睡眠。
  - **夜晚**：敵對怪降至 `30%` 睡眠、中立怪升至 `70%–80%` 睡眠（夜間敵對威脅顯著升高，且利於玩家潛行／偷襲）。

> **關鍵證據片段**（`media/script/MapGenerator.lua:2395–2426`，交易式生成與失敗回滾）：
> ```lua
> if houseObjId then
>   initHouseTileset(); s, r = xpcall(digHouse, errcb, handle)
> elseif isBossDepth or typeC == "던전" then
>   initDungeonTileset(); s, r = xpcall(digDungeon, errcb, handle)
> elseif typeC == "필드" then
>   initFieldTileset(); s, r = xpcall(digField, errcb, handle)
> end
> if not s then
>   brogue.cancelDig(handle)
>   for k in pairs(makeItems) do _S["아이템정보"][k] = nil end
>   _S["고유번호"] = uid; _S["열쇠번호"] = kid
> else
>   brogue.endDig(handle); break
> end
> ```

> **原生演算法詳解**：`brogue` 33 項 Lua 綁定、9 種房間形狀生成器（含 `designMazeDFS`、`designMazePrim`）、湖泊連通性保護與 `astar` / `astar2` / `grid` ELF 位址分析，見 [native-algorithms.md](native-algorithms.md)。

---

## 3. 戰鬥、AI、技能與魔法

### 3.1 攻擊結算管線（靜態確認）

傷害結算集中於 `Player:onDamage(from, ...)`（`media/script/actor/Player.lua:600+`）並呼叫 `evaltable.lua` 公式；戰鬥不是單純的「攻減防」，而是將**站位（周圍牆壁數、地形掩體、背刺朝向）與裝備力道不足懲罰**全部納入命中與閃避：

```mermaid
flowchart LR
    A[發起攻擊] --> B[幸運檢定 운 체크]
    B --> C[計算攻方 적중 / 守方 회피<br/>含力道懲罰、雙持-3%、地形/掩體/背刺/周圍牆壁數]
    C --> D{命中判定}
    D -->|閃避| E1[12% 觸發反擊]
    D -->|命中| F[檢定盾牌格擋 / 左右手武器招架]
    F -->|格擋或招架| E2[減傷 + 9%~15% 觸發反擊]
    F -->|未格擋| G[計算物理/魔法/奇襲傷害 + 暴擊與部位傷勢]
    G --> H[套用護甲固定減傷 + 比例吸收 / 魔抗減傷]
```

### 3.2 核心戰鬥公式一覽（靜態確認，`evaltable.lua` & `Player.lua`）

| 項目 | 公式 / 規則 | 來源 |
| :--- | :--- | :--- |
| **命中與閃避基礎** | `적중 = 90 + Lv×0.1 + STR×AGI/20 - 5`<br>`회피 = 15 + Lv×0.1 + 活動性 + AGI/2` | `evaltable.lua` |
| **裝備力量不足懲罰** | 武器不足：`적중 / max(0.85, 1.1^(要求힘 - 힘))`<br>防具不足：`회피 / 1.1^(방어구 부족힘)`；雙持武器額外 `적중 × 0.97` | `Player.lua:643–647, 707–709` |
| **站位與環境修正** | 統計守方周圍 3×3 牆壁數（`벽 개수`）＋異常狀態懲罰（暈眩/睡眠 +16、冰凍 +12、致盲 +6）套用 `블록회피보정`；加上掩體（`엄폐`）、地形修正與同向背刺命中加值 | `Player.lua:650–688` |
| **物理與魔法傷害** | 物理：`데미지 × 힘민첩보너스/20 + (Lv/30)^2`<br>魔法：`데미지 × (智보너스+10)/20 × (1 + 3×強化/(強化+100)) + (Lv/30)^2` | `evaltable.lua` |
| **護甲與魔抗減傷** | 護甲吸收率：`방어력 / max(1, 3×공격력 + 18×방어력)`（另扣固定減傷）<br>魔抗減傷區間：`[5×魔抗/(500+魔抗), 7×魔抗/(500+魔抗)]` | `evaltable.lua` |
| **格擋、招架與反擊** | 盾擋率 `min(90, 27 + 12×強化/(強化+10) + 보너스)%`；右手招架 `(連擊/2 + 敏-10 + 4×強化/(強化+10))%`；左手招架上限 `75%`。<br>反擊機率：盾擋 `9%`、武器招架 `15%`、閃避 `12%` | `evaltable.lua` |
| **暴擊與奇襲（偷襲）** | 暴擊率：`max(1, (3 + (AGI+LUK)/2 - 10) - 守方暴擊抗性)`。<br>奇襲：`적중 +15`、`暴擊 +10`，追加傷害 `0.5×AGI/10`（**短劍倍增為 `1.0×AGI/10`**）。暴擊與奇襲依武器類（劍／鈍器／遠程）觸發出血、手臂或腿部傷勢 | `evaltable.lua` |
| **魔力不穩定（施法反噬）** | 失敗率階梯 `{2%, 5%, 10%, 20%}`；反噬表：玩家受電擊 `56%`、3 格內瞬移 `24%`、周圍敵人電擊 `14%`、3 格以上瞬移 `6%` | `evaltable.lua` |

### 3.3 怪物 AI 有限狀態機與內容規模（靜態確認）

- **資料表規模**：基礎怪物 **414** 種（`monstertable.lua`）、主動武器／職業技能 **24** 種（`skilltable.lua`）、法術／道具效果 **303** 種（`spelltable.lua`）、Buff／Debuff **238** 種（`bufftable.lua`）；每名玩家同時最多記憶 **3** 個法術（`최대암기마법 = 3`）。
- **怪物 AI 狀態機（`media/script/data/fsmtable.lua`，共 48 組狀態定義）**：依陣營與性格拆分並驅動 `NPC.lua`：
  - **敵對系（`몬스터A`、`몬스터B`、`사명을 따르는 자`）**：`기본`（巡邏／待機）↔ `수면`（睡眠）↔ `경계`（警戒偵察）↔ `전투`（追擊戰鬥）↔ `도발`（受挑釁）。
  - **中立系（`중립A`–`중립D`）**：在敵對狀態外多出 `도망`（受擊逃跑），可依物種設定為被動反擊或直接逃離。
  - **友方系（`펫` 寵物、`짐꾼` 駝獸、`소환수` 召喚物）**：`기본`（跟隨）↔ `전투` ↔ `도망`。

> **關鍵證據片段**（`media/script/actor/Player.lua:650–680`，周圍牆壁與異常狀態壓縮閃避）：
> ```lua
> vars["벽 개수"] = 0
> for i = self.tile.x - 1, self.tile.x + 1 do
>   for j = self.tile.y - 1, self.tile.y + 1 do
>     if world.ground:isWall(i, j) then vars["벽 개수"] = vars["벽 개수"] + 1 end
>   end
> end
> for k, v in pairs(self:ev("디버프 회피 보정")) do
>   if self:hasBuff(k) then vars["벽 개수"] = vars["벽 개수"] + v end
> end
> b = b * self:ev("블록회피보정")
> ```

> **詳細目錄**：24 種主動技能、21 種（7 元素系）可學習魔法的能量／射程／作用，以及 Buff/Debuff 詳情，見 [content-catalogue.md §1–§2](content-catalogue.md#1-主動技能24-種)。

---

## 4. 製作、烹飪、建築與經濟

### 4.1 內容規模與資料表（靜態確認）

- 道具 **861** 種（`itemtable.lua`）、製作與建築配方 **484** 種（`recipetable.lua`）、料理配方 **84** 種（`cooktable.lua`）、裝備詞條 **186** 種（`optiontable.lua`）、世界建築與互動設施 **371** 種（`objecttable.lua`）、修理分類 **24** 種（`repairtable.lua`）、兩層掉落表 **60** 組分類 / **274** 項條目（`drop1table.lua`、`drop2table.lua`）。

### 4.2 裝備製作、藍圖等級與神話遺物（Artifact）規則（靜態確認）

製作與詞條邏輯位於 `media/script/item_util.lua` 與 `media/script/data/evaltable.lua`，核心設計是**以跨局藍圖等級（`recplv`）直接改善局內製作期望值**：

| 製作類別 | 稀有度／詞條規則 | 強化值與材料規則 |
| :--- | :--- | :--- |
| **一般裝備製作** | 稀有（Rare）機率 `(30 + Tier×3 + 2×(3 + (recplv - 1)))%` | 負強化機率隨藍圖等級下降：`(6 - recplv/15)%` |
| **史詩藍圖製作** | 稀有機率大幅拉高至 `(60 + Tier×6 + 2×(7 + 5×(recplv - 1)))%` | 有 `(5 + (7+5×(recplv-1))/3)%` 機率觸發材料減免，減少 `(21 + 2.5×(recplv-1))%` 材料消耗 |
| **遺物（Artifact）製作**<br>（`BuildArtifactOrNormalItem`） | **100%** 必帶詞條、**0%** 負強化 | 強化值採**兩次隨機取較大值（Advantage 擲骰）**：`floor(0.5 + max(rand(k1, k2), rand(k1, k2)))`；精煉額外追加 `+2..+5` |
| **祝福／詛咒與未鑑定** | 祝福機率 `(LUK + 5)%`、詛咒機率 `(10 - recplv)%`；未鑑定機率隨 Tier（`+5/階`）與稀有度（`+15/級`）提高，隨 `LUK` 降低 | **祝福詞條權重**：正面 `80%`／中性 `20%`／負面 `0%`（耐久 +2）。<br>**詛咒詞條權重**：負面 `40%`／中性 `35%`／正面 `25%`（耐久 -2，穿戴時 `20%` 機率 +10 污染） |
| **耐久與修理** | `item_util.lua` 分別管理武器、防具、工具與彈藥耐久消耗 | 修理錘回復 `70 / (1 + (Tier - 1)/10) × RRB`；修理套件再乘 `CRB` |

### 4.3 以物易物的商人經濟（靜態確認）

局內**沒有通用金幣**，與商人（`Merchant.lua`、`wnd/MerchantPopup.lua`）採純**交換價值（`교환 가치`）以物易物**：

- **裝備交換價值公式（`evaltable.lua`）**：
  - `裝備交換價值 = (10 + Tier × 5) × 等級倍率 + 基礎交換價值`
  - 等級倍率（`장비 아이템 등급 보너스`）：普通 `1.0`、稀有 `1.5`、遺物 `3.0`。
- **商人偏好與折扣（`MerchantPopup.lua:14–48`）**：不同商人依 `tb["종류"]` 對特定道具類別給予不同估價倍率，並套用角色折扣 Buff（`상인 구입 가격`）。
- **付費／伺服器操作**：使用星鑽直接購買或強制補貨（`btnRefill`）時呼叫 `TryConnect()` 向伺服器驗證。

> **關鍵證據片段**（`media/script/data/evaltable.lua`，遺物雙骰取高與交換價值公式）：
> ```lua
> ["아티팩트강화결정"] = "math.floor(0.5 + math.max(math.randrange(k1, k2), math.randrange(k1, k2)))",
> ["장비 아이템 교환 가치"] = "(10+티어*5)*(등급 보너스)+교환 가치",
> ["장비 아이템 등급 보너스"] = {["노말"]=1, ["레어"]=1.5, ["아티팩트"]=3},
> ```

> **詳細目錄**：186 種裝備詞條正／中／負向分類作用、861 道具、19 藥水、47 卷軸與 84 料理分類，見 [content-catalogue.md §3–§4](content-catalogue.md#3-裝備詞條效果186-種)。

---

## 5. 職業、圖騰與跨局進度

### 5.1 可選職業與解鎖條件（靜態確認，`jobtable.lua`）

共 **17 個可選職業**（`guid 1..17`），每個職業擁有獨立基礎屬性、初始裝備、3 個被動天賦（隨職業等級 1–9 階進階）、1 個主動／特色職業技，以及隨生存天數開放的圖騰槽位（`슬롯오픈날짜`：依分類於 `8 / 16 / 30 / 60 / 120 / 240 / 400 / 600` 天解鎖）：

| ID | 職業 | 解鎖條件（靜態確認） |
| ---: | :--- | :--- |
| 1 | 冒險家（Adventurer） | 初始開放 |
| 2 | 戰士（Warrior） | 修復／建造「光之遺跡 1（`빛의 유적1`）」 |
| 3 | 野蠻族（Barbarian） | 單局生存達 `30` 天 |
| 4 | 魔法師（Wizard） | 建造「鍊金術士之鍋（`연금술사의 솥`）」 |
| 5 | 獵人（Hunter） | 單局生存達 `100` 天 |
| 6 | 暗殺者（Assassin） | 單局生存達 `300` 天 |
| 7 | 鐵匠（Blacksmith） | 建造「古代秘銀鍛造台（`고대 미스릴 대장간`）」 |
| 8 | 光明戰士（Divine Warrior） | 擊敗「黑暗領主（`어둠의 군주`）」 |
| 9 | 修道士（Monk） | 使用冒險家擊敗「大地精靈王（`땅의 정령왕`）」 |
| 10 | 弓術師（Archer） | 使用獵人擊敗「完全體黑暗領主（`완전한 어둠의 군주`）」 |
| 11 | 野獸馴獸師（Beast Tamer） | 使用獵人馴服 `10` 隻野獸 |
| 12 | 通靈師（Necromancer） | 使用魔法師擊敗「冥界處刑者（`영계의 처형자`）」2 次 |
| 13 | 黑暗背叛者（Dark Traitor） | 使用光明戰士擊敗「大地精靈王」 |
| 14 | 狂戰士（Berserker） | 使用戰士達成指定結局 |
| 15 | 吟遊詩人（Bard） | 使用冒險家達成指定結局 |
| 16 | 守護者（Guardian） | 使用鐵匠將盾牌強化至 `+7` |
| 17 | 忍者（Ninja） | 使用暗殺者擊敗暴走機械並討伐巨魔盜賊團 `3` 次 |

### 5.2 圖騰、難度模式與多結局（靜態確認）

- **圖騰系統（`totemtable.lua`）**：共 **63 種圖騰**，分為 3 大類（生存 `24`、魔法 `20`、戰鬥 `19`）與 4 階稀有度（普通 `14`、稀有 `20`、史詩 `16`、傳說 `13`），屬跨局永久收集與升級項目，提供局內固定數值或機制加成。
- **三種難度模式（`wnd/DifficultPopup.lua:2,15`、`consttable.lua` `["난이도오픈조건"]`）**：
  - 簡單（`E`）：初始開放。
  - 普通（`N`）：需達成伺服器成就 `g2`。
  - 困難（`H`）：需達成伺服器成就 `g73 / g74 / g75 / g76` 之一。
  - 幾乎所有核心資料表（`consttable`、`evaltable`、`maptable`、`monstertable` 等）都支援 `/E`、`/H` 鍵值覆寫以調整不同難度的數值。
- **多結局紀錄（`wnd/Ending.lua:88–97`）**：通關後依 `_S["엔딩"]` 累加跨局帳號統計 `_D["엔딩"][e]` 與 `_D["난이도별엔딩"][diff][e]`，並解鎖對應職業與遺跡獎勵。

### 5.3 本機存檔與遠端伺服器界線（靜態確認）

- **本機雙層存檔（`media/script/userDB.lua:16–190`）**：
  - **帳號／跨局層（`_D`）**：存於 `<DocumentPath>/userDB1.json`（含 `userInfo`、`option`、`gameData = _D`），採先寫暫存檔再覆蓋的 `safeWriteJson` 防損毀機制。
  - **單局存檔槽（`_S`）**：依槽位存於 `<DocumentPath>/slotData<N>.json`，紀錄該局所有地圖、角色狀態、物品與任務，寫入後標記 `__dirtySlots[N] = 1` 供雲端同步。
- **伺服器端權威操作（`media/script/http.lua`）**：
  - 以下項目均透過 `TryConnect()` 呼叫遠端 HTTP API 驗證並寫回帳號資訊：遺跡開箱抽卡（`sendOpenBox`）、星鑽購買與內購憑證（`sendBuyGold`）、復活扣款（`sendRebirth`）、轉生（`sendReborn`）、圖騰升級／解鎖槽位（`sendTotemUpgrade` / `sendSlotOpen`）、職業解鎖與經驗（`sendJobOpen` / `sendJobExp`）、商人星鑽購買／補貨（`sendMerchantBuy` / `sendMerchantRefill`）、雲端存檔同步（`sendGameData` / `sendSlotDataAsync`）。

> **詳細目錄與難度對照**：17 職業初始五維與天賦、63 圖騰完整效果見 [content-catalogue.md §5–§6](content-catalogue.md#5-職業數值與技能對照17-種)；`/E`・`/N`・`/H` 完整數值與規則差異見 [difficulty-modes.md](difficulty-modes.md)。

---

## 證據缺口與重現

| 尚未完整還原 | 狀態與說明 |
| :--- | :--- |
| 遺跡開箱（`sendOpenBox`）實際掉率與保底演算法 | **無法由客戶端確認**（遠端伺服器邏輯，`http.lua:123`）；依研究範圍不另行處理。 |

> **已於本輪補齊的原缺口項目**：
> - `/E`・`/N`・`/H` 難度差異表 → [difficulty-modes.md](difficulty-modes.md) ＋ [evidence/difficulty-diff.json](evidence/difficulty-diff.json)
> - C++ 原生 `brogue` / `astar` / `astar2` / `grid` 演算法 → [native-algorithms.md](native-algorithms.md)
> - 技能／魔法／詞條／道具／職業／圖騰／各區域怪物目錄 → [content-catalogue.md](content-catalogue.md) ＋ [evidence/catalogue-summary.json](evidence/catalogue-summary.json)

### 重現方式

在自備相同 SHA-256（`4c9d0ae74dac44c856aea7e147b1cd74677d8904392bda21f9553a97732640ce`）的 `apks/the-wild-darkness.xapk` 環境下：

```powershell
# 1. 解包 XAPK（含 Base APK、config.arm64_v8a.apk 與 summary.json 雜湊驗證）
uv run scripts/extract_apk.py the-wild-darkness

# 2. 重現難度差異與內容目錄結構化證據 JSON
uv run games/the-wild-darkness/probes/difficulty_diff_probe.py
uv run games/the-wild-darkness/probes/catalogue_probe.py
```

以上所有章節的函式與常數皆可依本文件標註的 `media/script/...` 路徑與 `libgame.so` ELF 位址直接核對。
