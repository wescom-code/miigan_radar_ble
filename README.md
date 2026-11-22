# MIIGAN Radar BLE (Home Assistant 整合)

本整合專為**覓感科技（MIIGAN）24GHz 毫米波人體存在傳感通斷器**（藍牙直連版本）開發，相容 Home Assistant 2024.12+ 最新架構規範，支援藍牙自動探索（Bluetooth Discovery）、雙向即時通訊、離散距離門遮罩與模組化多設備擴充。

---

## 🌟 功能特點

1. **即時人體存在與運動狀態追蹤**：
   * **有人存在 (Occupancy)**：偵測到人體（運動或靜止呼吸）時即刻為 ON。
   * **運動偵測 (Motion)**：人體處於移動狀態時為 ON。
   * **詳細存在狀態 (Sensor)**：顯示「無人」、「運動」、「微動/靜止」。
   * **目標距離 (Distance)**：即時測距數值（單位：公分）。
   * **環境光敏狀態 (Sensor)**：黑暗、昏暗、明亮。

2. **核心開關控制 (Switches)**：
   * **通斷器開關**：直接控制主迴路繼電器通斷（對應小程式 `expectSwitch`）。
   * **雷達開關**：開啟或關閉雷達微波發射偵測。
   * **斷電記憶開關**：記憶斷電前的通斷狀態。

3. **10 門獨立距離門限（Range Gates）**：
   * 包含 `檢測範圍 0.8m` 到 `檢測範圍 8.0m` 共 10 個獨立開關（位於 Configuration 分類中）。
   * **支援任意離散選擇與近距離屏蔽**：例如可關閉 0.8m 避免床邊或風扇誤報，只開啟 1.6m ~ 3.2m 區域。

4. **豐富的參數設定 (Selects & Numbers)**：
   * **工作模式**：雷達感應、快速測試、常規燈控。
   * **常規燈控狀態**：常滅、常亮。
   * **有人亮燈時長**：10s、20s、30s、60s、300s、600s、1800s。
   * **守候時長**：10s、30s、60s、300s、600s、1800s。
   * **光敏功能設定**：黑暗、昏暗、明亮、不啟用。
   * **雷達靈敏度**：1 ~ 10 檔調節。
   * **守候亮度**：0% ~ 100% 調節。

5. **維護與診斷按鈕 (Buttons)**：
   * **尋燈定位**：觸發設備蜂鳴或閃燈以利現場識別。
   * **重新讀取設備參數**：手動發送 `0x6A` 強制同步設備完整暫存器狀態。
   * **恢復原廠設定**：重設為出廠預設值。

---

## 📦 安裝步驟

1. 將本目錄中的 `custom_components/miigan_radar_ble` 資料夾複製到 Home Assistant 配置目錄中的 `custom_components` 下：
   ```
   /config/custom_components/miigan_radar_ble/
   ```
2. 重啟 Home Assistant。
3. 進入 **設定 (Settings)** -> **裝置與服務 (Devices & Services)** -> **新增整合 (Add Integration)**。
4. 搜尋並點擊 **MIIGAN Radar BLE**：
   * 若藍牙訊號良好，系統將會透過 Bluetooth Discovery 自動發現周邊的 `MS_BLE_*` 設備，點擊「提交」即可完成配對。
   * 或手動輸入設備的藍牙 MAC 地址完成綁定。

---

## 🏗️ 模組化多型號擴充架構 (Multi-Device Extensibility)

整合採用分層設計：
* `protocol/`：獨立的二進制封包與 16-bit 累加和校驗碼（Little-Endian）編解碼引擎。
* `devices/`：設備設定檔抽象層：
  * `devices/base.py`：定義設備通用介面與平台支援能力。
  * `devices/radar_breaker.py`：專為本次 24G 毫米波雷達通斷器定義的實體屬性與行為。
  * `devices/__init__.py`：設備型號註冊工廠，未來若有新雷達型號或吸頂燈型號，只需在該目錄新增 profile 檔案並註冊即可無縫擴充。
