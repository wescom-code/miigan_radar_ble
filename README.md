# MIIGAN Radar BLE (Home Assistant Integration)

[English](README.md) | [繁體中文](README_zh.md)

<img src="https://github.com/wescom-code/miigan_radar_ble/blob/57a3260ecf0eb0e56d8f30b838b268bfccd89164/custom_components/miigan_radar_ble/brand/icon.png" style="height:128px;" />

A Home Assistant custom integration for **MIIGAN (覓感科技) 24GHz mmWave Human Presence Sensor Breakers** (BLE direct-connect version `MS_BLE_*`). Built for **Home Assistant 2024.12+**, it operates 100% locally over BLE with bidirectional real-time communication, Bluetooth auto-discovery, ESPHome Bluetooth Proxy support, discrete range gate masking, and a modular multi-device architecture.

<p>
  <img src="https://github.com/user-attachments/assets/07d6fb53-20a3-44c4-8a96-9d428beb9771" height="256" />
  <img src="https://github.com/user-attachments/assets/9432a283-4a56-4bc1-81e3-6113f6d792d8" height="256" />
</p>

---

## 🌟 Key Features

1. **Real-Time Presence & Motion Tracking**:
   * **Occupancy (`presence`)**: Immediately turns `ON` when human presence (motion or stationary breathing) is detected.
   * **Motion (`motion`)**: Turns `ON` when active movement is detected.
   * **Presence Detail (`sensor`)**: Reports `Unoccupied`, `Motion`, or `Stationary`.
   * **Target Distance (`distance`)**: Real-time distance measurement in centimeters (`cm`). Automatically resets to `0` immediately when `unoccupied` is reported, avoiding a stale non-zero window while waiting for the delayed distance packet.
   * **Ambient Light (`ambient_light`)**: Reports `Dark`, `Dim`, or `Bright`.

2. **Core Control Switches (`Configuration` category)**:
   * **Standby Function (`breaker_switch`)**: Enables or disables the post-off standby dim light function (protocol `0x72` / `0x77`).
   * **Radar Sensor Switch (`radar_switch`)**: Enables or disables mmWave radar detection.
   * **Presence Detection Switch (`storage_switch`)**: Enables or disables stationary/micro-motion presence detection.

3. **10 Independent Distance Range Gates**:
   * Provides 10 individual switches from `Detection Range 0.8m` to `Detection Range 8.0m` (`0.8m` per step, under the `Configuration` category).
   * **Discrete Selection & Near-Field Masking**: Independently toggle any distance zone—for example, disable `0.8m` to ignore bedside/fan interference while keeping `1.6m` – `3.2m` active.

4. **Comprehensive Parameter Configuration (`Selects` & `Numbers`, `Configuration` category)**:
   * **Working Mode**: `Radar Induction`, `Fast Test`, `Regular Control`.
   * **Regular Light Control State**: `Normally Off`, `Normally On`.
   * **Light Delay Duration**: `10s`, `20s`, `30s`, `60s`, `300s`, `600s`, `1800s`.
   * **Standby Duration**: `10s`, `30s`, `60s`, `300s`, `600s`, `1800s`.
   * **Photosensitive Threshold**: `Dark`, `Dim`, `Bright`, `Disabled`.
   * **Radar Sensitivity**: Adjustable from `1` to `10`.
   * **Standby Brightness**: Adjustable from `0%` to `100%`.

5. **Maintenance & Diagnostics (`Buttons` & Diagnostic Entities)**:
   * **Locate Device**: Triggers device visual/audible feedback for physical identification (`Diagnostic`).
   * **Refresh Device Data**: Manually sends `0x6A` to synchronize the full register state (`Diagnostic`).
   * **Factory Reset**: Restores the device to factory defaults (`Configuration`).
   * **Bluetooth Connection (`connected`)**: Diagnostic connectivity binary sensor (disabled by default); remains available even when disconnected and displays `Off`.
   * **Signal Strength (`rssi`)**: BLE advertisement RSSI in `dBm` (Diagnostic, disabled by default); stays available and updates whenever BLE advertisements are received.

6. **Strict Availability & Resilient BLE Connectivity**:
   * **Accurate Availability State**: When BLE disconnects, all functional entities (sensors, switches, selects, numbers, and buttons) transition to `unavailable` so automations never rely on stale values (only `connected` and `rssi` diagnostic entities remain available).
   * **ESPHome Bluetooth Proxy Ready**: Powered by `bleak-retry-connector`, clearing stale connections (`close_stale_connections_by_address`) before connecting, disabling GATT service caching (`use_services_cache=False`) to resolve ESPHome Proxy `status 133` errors, and applying `0.5s` settle delays after connection and notification subscription to avoid GATT/MTU collisions.
   * **Active Scanning & Fast Recovery**: Uses `BluetoothScanningMode.ACTIVE` with a 4-tier `BLEDevice` fallback lookup, triggers proactive reconnects on fresh BLE advertisements, and handles linear backoff retries (`5s` / `10s` / `15s`) plus unload/reload race protection.

7. **Multilingual Localization**:
   * Built-in translations for English (`en`), Traditional Chinese (`zh-Hant`), and Simplified Chinese (`zh-Hans`).

<div>
  <img src="https://github.com/user-attachments/assets/db2569cc-f133-4768-8b67-94ad086e568e" alt="HA Screenshot 1" height="720" />
</div>

---

## 📊 Entities Overview

| Entity | Platform | Category | Description |
| :--- | :--- | :---: | :--- |
| **Occupancy** | `binary_sensor` | - | Human presence detected (motion or stationary) |
| **Motion** | `binary_sensor` | - | Active movement detected |
| **Bluetooth Connection** | `binary_sensor` | Diagnostic *(Disabled by default)* | Active BLE GATT connection status |
| **Presence Detail** | `sensor` | - | `Unoccupied` / `Motion` / `Stationary` |
| **Target Distance** | `sensor` | - | Real-time distance (`cm`), resets to `0` on unoccupied |
| **Ambient Light** | `sensor` | - | `Dark` / `Dim` / `Bright` |
| **Signal Strength** | `sensor` | Diagnostic *(Disabled by default)* | BLE advertisement RSSI (`dBm`) |
| **Standby Function** | `switch` | Configuration | Enable/disable standby dim light behavior |
| **Radar Sensor Switch** | `switch` | Configuration | Enable/disable mmWave radar sensing |
| **Presence Detection Switch** | `switch` | Configuration | Enable/disable presence detection |
| **Detection Range 0.8m – 8.0m** | `switch` × 10 | Configuration | 10 independent distance gate switches |
| **Working Mode** | `select` | Configuration | `Radar Induction` / `Fast Test` / `Regular Control` |
| **Regular Light Control State** | `select` | Configuration | `Normally Off` / `Normally On` |
| **Light Delay Duration** | `select` | Configuration | `10s` – `1800s` preset delay |
| **Standby Duration** | `select` | Configuration | `10s` – `1800s` preset duration |
| **Photosensitive Threshold** | `select` | Configuration | `Dark` / `Dim` / `Bright` / `Disabled` |
| **Radar Sensitivity** | `number` | Configuration | `1` – `10` |
| **Standby Brightness** | `number` | Configuration | `0%` – `100%` |
| **Locate Device** | `button` | Diagnostic | Trigger device identification signal |
| **Refresh Device Data** | `button` | Diagnostic | Send `0x6A` to sync full device state |
| **Factory Reset** | `button` | Configuration | Reset device to factory defaults |

---

## 📦 Installation

1. Copy the `custom_components/miigan_radar_ble` folder into your Home Assistant `custom_components` directory:
   ```text
   /config/custom_components/miigan_radar_ble/
   ```
   > Home Assistant will automatically install required dependencies from `manifest.json` (`bleak>=0.20.0` and `bleak-retry-connector>=3.5.0`).
2. Restart Home Assistant.
3. Navigate to **Settings** -> **Devices & Services** -> **Add Integration**.
4. Search for and select **MIIGAN Radar BLE**:
   * Nearby `MS_BLE_*` devices (advertising Service UUID `0000fee0-0000-1000-8000-00805f9b34fb`) will appear automatically via Bluetooth Discovery—click **Submit** to pair.
   * Alternatively, choose a discovered device from the dropdown or enter the Bluetooth MAC address manually.

---

## ⚙️ Options

After pairing, click **Configure** on the integration card at any time to customize:
* **Full status sync interval (`poll_interval`)**: Interval in seconds for periodic `0x6A` full-state verification (`10` – `300` seconds; default: `60` seconds).

---

## 🏗️ Multi-Device Extensibility

The integration uses a clean layered architecture:
* `protocol/`: Independent `0x58` / `0x59` binary packet codec with 16-bit little-endian cumulative checksum validation.
* `devices/`: Device profile abstraction layer:
  * `devices/base.py`: Defines common device interfaces and supported platforms.
  * `devices/radar_breaker.py`: Entity mapping and state handling for the 24GHz mmWave Radar Breaker.
  * `devices/__init__.py`: Device profile factory for seamlessly adding new radar or ceiling-light models in the future.
* `coordinator.py`: Manages BLE connection lifecycle, GATT notification subscriptions, ESPHome Proxy reconnect resilience, advertisement RSSI tracking, and state synchronization.
