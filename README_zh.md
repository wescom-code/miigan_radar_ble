# MIIGAN Radar BLE (Home Assistant 整合)

[English](README.md) | [繁體中文](README_zh.md)

本整合專為**覓感科技（MIIGAN）24GHz 毫米波人體存在傳感通斷器**（藍牙直連版本 `MS_BLE_*`）開發，相容 **Home Assistant 2024.12+** 最新架構規範，100% 本地離線透過 BLE 雙向通訊，支援藍牙自動探索（Bluetooth Discovery）、ESPHome 藍牙代理（Bluetooth Proxy）、離散距離門遮罩與模組化多設備擴充。

---

## 🌟 功能特點

1. **即時人體存在與運動狀態追蹤**：
   * **有人存在 (Occupancy)**：偵測到人體（運動或靜止呼吸）時即刻為 ON。
   * **運動偵測 (Motion)**：人體處於移動狀態時為 ON。
   * **詳細存在狀態 (Sensor)**：顯示「無人」、「運動」、「微動/靜止」。
   * **目標距離 (Distance)**：即時測距數值（單位：公分 `cm`）。當設備回報「無人 (`unoccupied`)」時會**立即將距離歸零**，避免等待設備延遲推送封包期間出現殘留距離。
   * **環境光敏狀態 (Sensor)**：黑暗、昏暗、明亮。

2. **核心設定開關 (Switches，位於 Configuration 分類)**：
   * **守候功能**：開啟或關閉燈滅後的守候微亮功能（對應協定 `0x72` / `0x77`）。
   * **雷達感應開關**：開啟或關閉雷達微波發射偵測。
   * **存在檢測開關**：開啟或關閉人體存在（微動/呼吸）檢測。

3. **10 門獨立距離門限（Range Gates）**：
   * 包含 `檢測範圍 0.8m` 到 `檢測範圍 8.0m`（每門間隔 `0.8m`）共 10 個獨立開關（位於 Configuration 分類中）。
   * **支援任意離散選擇與近距離屏蔽**：例如可關閉 `0.8m` 避免床邊或風扇誤報，僅開啟 `1.6m` ~ `3.2m` 區域。

4. **豐富的參數設定 (Selects & Numbers，位於 Configuration 分類)**：
   * **工作模式**：雷達感應、快速測試、常規燈控。
   * **常規燈控狀態**：常滅、常亮。
   * **有人亮燈時長**：`10s`、`20s`、`30s`、`60s`、`300s`、`600s`、`1800s`。
   * **守候時長**：`10s`、`30s`、`60s`、`300s`、`600s`、`1800s`。
   * **光敏功能設定**：黑暗、昏暗、明亮、不啟用。
   * **雷達靈敏度**：`1` ~ `10` 檔調節。
   * **守候亮度**：`0%` ~ `100%` 調節。

5. **維護與診斷功能 (Buttons & Diagnostics)**：
   * **尋燈定位**：觸發設備蜂鳴或閃燈以利現場識別（`Diagnostic`）。
   * **重新讀取設備參數**：手動發送 `0x6A` 強制同步設備完整暫存器狀態（`Diagnostic`）。
   * **恢復原廠設定**：重設為出廠預設值（`Configuration`）。
   * **藍牙連線狀態 (`connected`)**：連線狀態診斷實體（`Diagnostic`，預設停用），即使設備斷線也保持可用並顯示 `Off`。
   * **訊號強度 (`rssi`)**：BLE 廣播訊號強度（單位：`dBm`，`Diagnostic`，預設停用），只要收到 BLE 廣播即會持續更新。

6. **嚴格可用性 (Availability) 與高穩定度 BLE 連線**：
   * **真實連線狀態反映**：當藍牙連線中斷時，所有功能性實體（感測器、開關、參數與按鈕）會切換為 `unavailable`（不可用），確保自動化不會誤判過期狀態（僅 `藍牙連線狀態` 與 `訊號強度` 診斷實體除外）。
   * **ESPHome Bluetooth Proxy 強化支援**：整合 `bleak-retry-connector` 連線引擎，連線前自動清理過期連線（`close_stale_connections_by_address`）、停用 GATT 服務快取（`use_services_cache=False`）以解決 ESPHome Proxy 常見的 `status 133` 問題，並在連線後與訂閱通知後各加入 `0.5s` 穩定延遲以防止 GATT / MTU 協商衝突。
   * **主動掃描與快速重連**：採用 `BluetoothScanningMode.ACTIVE` 與 4 層 `BLEDevice` fallback 機制；偵測到新 BLE 廣播時會主動觸發背景重連，斷線或等待廣播時亦具備線性退避重試（5s / 10s / 15s）與重載/卸載競態防護。

7. **多語系支援**：
   * 內建繁體中文 (`zh-Hant`)、簡體中文 (`zh-Hans`) 與英文 (`en`) 完整翻譯。

---

## 📊 實體清單總覽

| 實體名稱 | 平台 | 分類 | 說明 |
| :--- | :--- | :---: | :--- |
| **有人存在** | `binary_sensor` | - | 是否偵測到人體存在（運動或靜止） |
| **運動偵測** | `binary_sensor` | - | 是否處於移動狀態 |
| **藍牙連線狀態** | `binary_sensor` | Diagnostic *(預設停用)* | BLE GATT 是否處於已連線狀態 |
| **詳細存在狀態** | `sensor` | - | `無人` / `運動` / `微動/靜止` |
| **目標距離** | `sensor` | - | 即時目標距離（`cm`），無人時立即歸零 |
| **環境光敏狀態** | `sensor` | - | `黑暗` / `昏暗` / `明亮` |
| **訊號強度** | `sensor` | Diagnostic *(預設停用)* | BLE 廣播 RSSI（`dBm`） |
| **守候功能** | `switch` | Configuration | 啟用或關閉守候微亮功能 |
| **雷達感應開關** | `switch` | Configuration | 啟用或關閉雷達感應 |
| **存在檢測開關** | `switch` | Configuration | 啟用或關閉存在檢測 |
| **檢測範圍 0.8m ~ 8.0m** | `switch` × 10 | Configuration | 10 段獨立距離門開關 |
| **工作模式** | `select` | Configuration | `雷達感應` / `快速測試` / `常規燈控` |
| **常規燈控狀態** | `select` | Configuration | `常滅` / `常亮` |
| **有人亮燈時長** | `select` | Configuration | `10s` ~ `1800s` 預設檔位 |
| **守候時長** | `select` | Configuration | `10s` ~ `1800s` 預設檔位 |
| **光敏功能設定** | `select` | Configuration | `黑暗` / `昏暗` / `明亮` / `不啟用` |
| **雷達靈敏度** | `number` | Configuration | `1` ~ `10` |
| **守候亮度** | `number` | Configuration | `0%` ~ `100%` |
| **尋燈定位** | `button` | Diagnostic | 觸發設備尋燈提示 |
| **重新讀取設備參數** | `button` | Diagnostic | 發送 `0x6A` 同步完整狀態 |
| **恢復原廠設定** | `button` | Configuration | 重設設備為出廠預設值 |

---

## 📦 安裝步驟

1. 將本目錄中的 `custom_components/miigan_radar_ble` 資料夾複製到 Home Assistant 配置目錄中的 `custom_components` 下：
   ```text
   /config/custom_components/miigan_radar_ble/
   ```
   > Home Assistant 會依據 `manifest.json` 自動安裝所需相依套件（`bleak>=0.20.0` 與 `bleak-retry-connector>=3.5.0`）。
2. 重啟 Home Assistant。
3. 進入 **設定 (Settings)** -> **裝置與服務 (Devices & Services)** -> **新增整合 (Add Integration)**。
4. 搜尋並點擊 **MIIGAN Radar BLE**：
   * 若藍牙訊號良好，系統將會透過 Bluetooth Discovery 自動發現周邊的 `MS_BLE_*`（Service UUID `0000fee0-0000-1000-8000-00805f9b34fb`）設備，點擊「提交」即可完成配對。
   * 或從下拉清單選擇設備／手動輸入設備的藍牙 MAC 地址完成綁定。

---

## ⚙️ 選項設定 (Options)

配對完成後，可隨時於整合卡片點擊 **設定 (Configure)** 調整以下參數：
* **全量狀態校驗週期 (`poll_interval`)**：設定背景定期發送 `0x6A` 校驗完整參數的間隔時間，可設定範圍為 `10` ~ `300` 秒（預設為 `60` 秒）。

---

## 🏗️ 模組化多型號擴充架構 (Multi-Device Extensibility)

整合採用分層設計：
* `protocol/`：獨立的 `0x58` / `0x59` 二進制封包與 16-bit 累加和校驗碼（Little-Endian）編解碼引擎。
* `devices/`：設備設定檔抽象層：
  * `devices/base.py`：定義設備通用介面與平台支援能力。
  * `devices/radar_breaker.py`：專為本次 24G 毫米波雷達通斷器定義的實體屬性與行為。
  * `devices/__init__.py`：設備型號註冊工廠，未來若有新雷達型號或吸頂燈型號，只需在該目錄新增 profile 檔案並註冊即可無縫擴充。
* `coordinator.py`：負責 BLE 連線生命週期、通知訂閱、ESPHome Proxy 重連容錯、廣播 RSSI 追蹤與狀態同步。
