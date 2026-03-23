# RuView — Complete Setup Guide
> WiFi-Based Human Body Sensing for Your Home

---

## Table of Contents
1. [How It Works (Plain English)](#how-it-works)
2. [What Civilians Can Do With It](#what-civilians-can-do-with-it)
3. [System Requirements](#system-requirements)
4. [Hardware Requirements & Where to Buy](#hardware-requirements--where-to-buy)
5. [Software Requirements](#software-requirements)
6. [Step-by-Step Setup](#step-by-step-setup)
7. [How the Signal Works Through Your Home](#how-the-signal-works-through-your-home)
8. [Privacy & Safety](#privacy--safety)

---

## How It Works

Your home WiFi router is constantly sending invisible radio waves through every room, wall, and object in your house. When a human body enters a room, it **disturbs those waves** — like dropping a stone into still water creates ripples.

RuView places small sensor nodes (ESP32-S3 boards) around your home that **listen to those disturbances** at a very fine-grained level, called **Channel State Information (CSI)**. By analyzing exactly how the WiFi waves were bent, reflected, and absorbed, the system can reconstruct:

- Where your body is in the room
- Your full body pose (17 joint positions)
- Your breathing rate
- Your heart rate
- Whether someone is present or absent

**No camera. No wearable. No internet required. Just the WiFi signal already in your home.**

```
                 📡 WiFi Router
                 (already in your home)
                      │
          ┌───────────┼───────────┐
          ↓           ↓           ↓
    [ESP32 Node]  [ESP32 Node]  [ESP32 Node]
     Living Rm     Bedroom       Hallway
          │           │           │
          └───────────┼───────────┘
                      ↓
              [Your Computer]
              running RuView
                      ↓
              ┌───────────────┐
              │  Dashboard UI  │
              │  • Body pose   │
              │  • Heart rate  │
              │  • Breathing   │
              │  • Presence    │
              └───────────────┘
```

---

## What Civilians Can Do With It

RuView is designed for **everyday people at home** — not just researchers or engineers. Here are real practical uses:

### 🏥 Health Monitoring
- Monitor **elderly family members** for falls, without a camera in their bedroom
- Track **breathing and heart rate** during sleep — detect sleep apnea, irregular heartbeat
- Get alerted if a family member with a medical condition **stops moving** for too long
- Monitor a **baby's breathing** in the nursery, no wearable needed

### 🏠 Smart Home & Security
- **Presence detection** — lights, AC, heating automatically adjust when someone enters or leaves a room
- Know if your **home is empty or occupied** while you're away
- Detect **intruders through walls** — someone moving in a room triggers an alert
- Know **exactly which room** family members are in without cameras

### 🧓 Elder Care
- Detect if an elderly person has **fallen and not gotten up**
- Monitor if they are **still breathing normally** at night
- Get alerts if they leave their bed at unusual hours
- All without the **privacy invasion of a camera**

### 🏋️ Wellness & Fitness
- Track your **resting heart rate** trends over time
- Monitor your **breathing patterns** during meditation or yoga
- See your **body posture** in real time without a mirror

### 🔒 Why It's Better Than Cameras
| Feature | Camera | RuView WiFi Sensing |
|---------|--------|---------------------|
| Works through walls | ❌ | ✅ |
| Privacy preserving | ❌ Recorded video | ✅ Only signal data |
| Works in the dark | ❌ | ✅ |
| Detects vital signs | ❌ | ✅ |
| Needs internet | Often | ❌ Fully offline |
| Can be hacked for video | ✅ Risk | ❌ No video exists |

---

## System Requirements

### Minimum Setup (1 room, presence detection only)
- 1× ESP32-S3 node
- 1× WiFi router (any standard home router)
- 1× Computer or Raspberry Pi to run RuView

### Recommended Setup (full body pose + vital signs)
- 3–6× ESP32-S3 nodes placed around the room
- 1× WiFi router (2.4 GHz band)
- 1× Computer running RuView (any modern laptop or desktop)

### Full Home Coverage
- 1–2 nodes per room you want to monitor
- 1 central computer running RuView (can be a Raspberry Pi 4)

---

## Hardware Requirements & Where to Buy

### Primary Sensor: ESP32-S3 DevKitC-1

This is the **heart of the system** — a small WiFi sensor board that reads the raw signal distortions your body creates.

**Physical description:**
- Size: roughly 70mm × 28mm (smaller than a credit card)
- Has two USB ports, an RGB LED, Reset and Boot buttons
- Runs on USB power (phone charger, power bank, or wall adapter)
- No moving parts — completely silent

```
        [  USB-C  ] [  Micro-USB  ]
        ┌─────────────────────────┐
   I/O ─┤                         ├─ I/O
   I/O ─┤    ESP32-S3             ├─ I/O
   I/O ─┤    DevKitC-1            ├─ I/O
   I/O ─┤                    🔵 LED├─ I/O
   I/O ─┤  [RESET]  [BOOT]       ├─ I/O
        └─────────────────────────┘
```

**Recommended model:** `ESP32-S3-DevKitC-1-N8R8`
- N8 = 8MB Flash storage
- R8 = 8MB RAM
- Best performance for CSI WiFi sensing

### Purchase Links

| Retailer | Model | Price | Link |
|----------|-------|-------|------|
| **Adafruit** (US) | ESP32-S3-DevKitC-1-N8 | $15.95 | https://www.adafruit.com/product/5312 |
| **Adafruit** (US, more RAM) | ESP32-S3-DevKitC-1-N8R8 | $19.95 | https://www.adafruit.com/product/5336 |
| **Amazon** (US) | ESP32-S3-DevKitC-1-N8R8 | ~$15–25 | https://www.amazon.com/Espressif-ESP32-S3-DevKitC-1-N8R8-Development-Board/dp/B09MHP42LY |
| **DFRobot** (worldwide) | ESP32-S3-DevKitC-1 | $29.00 | https://www.dfrobot.com/product-2587.html |
| **Espressif Official** | All DevKit variants | varies | https://www.espressif.com/en/products/devkits |
| **DigiKey** (professional) | ESP32-S3-DevKitC-1-N8R8 | ~$20 | https://www.digikey.com/en/products/detail/espressif-systems/ESP32-S3-DEVKITC-1-N8R8/15295894 |
| **AliExpress** (budget, ships from China) | ESP32-S3 DevKit | $5–10 | Search: "ESP32-S3-DevKitC-1" on aliexpress.com |

> **Tip:** Buy from Adafruit or Amazon for fast shipping and guaranteed authentic boards.
> AliExpress is cheapest but takes 2–4 weeks to arrive.

---

### Supporting Hardware

| Item | Purpose | Estimated Cost | Where to Buy |
|------|---------|----------------|--------------|
| **USB-A to Micro-USB cable** | Flash firmware + power the board | ~$5 | Amazon, any electronics store |
| **USB power adapter** (5V 1A) | Power the ESP32 after setup | ~$5–10 | Amazon, phone charger works |
| **USB power bank** | Wireless/portable power for nodes | ~$15–20 | Amazon |
| **WiFi router** (2.4 GHz) | Already in your home | $0 | — |
| **Raspberry Pi 4** *(optional)* | Run RuView 24/7 without a PC | ~$35–55 | https://www.raspberrypi.com/products/raspberry-pi-4-model-b/ |

### Total Cost Estimate

| Setup | Hardware Needed | Estimated Total |
|-------|----------------|-----------------|
| **Starter** (1 room, basic) | 1× ESP32-S3 + USB cable | ~$20 |
| **Standard** (1 room, full pose) | 3× ESP32-S3 + cables + power | ~$60 |
| **Whole Home** (3–4 rooms) | 8× ESP32-S3 + Raspberry Pi | ~$130–160 |

---

## Software Requirements

### Your Computer
- **OS:** macOS, Windows, or Linux
- **RAM:** 4GB minimum, 8GB recommended
- **Storage:** 5GB free space
- **Docker:** Required for easiest setup — download at https://www.docker.com/products/docker-desktop/

### Optional (if not using Docker)
- Python 3.10 or higher
- Rust 1.85 or higher
- Node.js 18+ (for UI development only)

---

## Step-by-Step Setup

### Step 1 — Order Your Hardware
Buy at least 1× ESP32-S3-DevKitC-1-N8R8 from any link above.

### Step 2 — Install Docker
Download and install Docker Desktop from https://www.docker.com/products/docker-desktop/

### Step 3 — Run RuView (Simulation Mode, while waiting for hardware)
```bash
# Pull and run the pre-built image
docker pull ruvnet/wifi-densepose:latest
docker run -d --name ruview \
  -p 3000:3000 \
  -p 3001:3001 \
  ruvnet/wifi-densepose:latest

# Open the dashboard
open http://localhost:3000/ui/index.html
```

### Step 4 — Flash Firmware to ESP32-S3 (when hardware arrives)
```bash
# Clone the repo
git clone https://github.com/ruvnet/RuView
cd RuView/firmware

# Install ESP-IDF flash tool
pip install esptool

# Flash the firmware (replace /dev/ttyUSB0 with your port)
esptool.py --port /dev/ttyUSB0 write_flash 0x0 firmware.bin
```

### Step 5 — Connect ESP32 to Your WiFi
Edit the firmware config before flashing with your WiFi credentials:
```
WIFI_SSID=YourHomeWiFiName
WIFI_PASSWORD=YourWiFiPassword
RUVIEW_SERVER=192.168.1.X  # your computer's local IP
```

### Step 6 — RuView Auto-Detects the Hardware
Once your ESP32 is powered and on the same WiFi network, RuView will automatically switch from simulation to live sensing. You'll see in the logs:
```
Data source: esp32   ← real hardware detected
```

---

## How the Signal Works Through Your Home

### The Physics (Simple Version)

WiFi is a radio wave, just like light — except it passes through walls. When these waves travel through your home, your body **absorbs and reflects** some of them, creating tiny but measurable distortions.

```
Router sends signal →→→→→→→→→→→→→→ ESP32 Node receives signal
                    →→→→[WALL]→→→→
                    →→→[BODY]→→→→  ← Body absorbs/reflects waves
                    →→→→[SOFA]→→→→
```

The ESP32 measures exactly **which frequencies** were disturbed, **by how much**, and **at what time**. This data (called CSI — Channel State Information) contains 56 measurements per packet, at up to 100 packets per second — **5,600 measurements per second** flowing from each node.

### How Breathing is Detected

Your chest moves 0.3–0.5 cm with each breath. That tiny movement shifts the WiFi phase slightly. RuView applies a **bandpass filter (0.1–0.5 Hz)** to isolate breathing-speed movements and finds the dominant frequency — that's your breathing rate in BPM.

```
Raw WiFi signal:  ~~~∿∿∿~~~∿∿∿~~~∿∿∿~~~
Filter (0.1-0.5Hz):      ↑ ↑ ↑ ↑ ↑ ↑
                    (breathing peaks)
Result: 12 peaks per minute = 12 BPM breathing rate
```

### How Heart Rate is Detected

Your heart pumps blood causing your chest wall to vibrate at ~1–2 Hz. RuView uses a **tighter bandpass filter (0.8–2.0 Hz)** to isolate this faster vibration and extracts your heart rate.

### How Body Pose is Detected

With 3+ nodes, each one receives the signal from a slightly different angle. The system triangulates where your body parts are in 3D space using **Fresnel zone geometry** — the same physics used in sonar and radar, just with WiFi frequencies.

```
Node A (living room corner)  →  sees your left side
Node B (opposite wall)       →  sees your right side
Node C (ceiling/shelf)       →  sees your top

Combined → Full 3D body position with 17 keypoints
```

### Through-Wall Capability

WiFi at 2.4 GHz passes through standard building materials:

| Material | Signal Loss | Can Sense Through? |
|----------|-------------|-------------------|
| Drywall / plasterboard | Low | ✅ Yes, easily |
| Wood doors | Low | ✅ Yes |
| Glass | Very low | ✅ Yes |
| Brick wall | Medium | ✅ Yes, up to 5m |
| Concrete | High | ⚠️ Partial, reduced accuracy |
| Metal / foil insulation | Very high | ❌ Blocks signal |

---

## Privacy & Safety

### Is It Safe?
Yes. The ESP32-S3 only **listens** to WiFi signals already present in your home. It does not:
- Emit any new radiation
- Interfere with your WiFi speed or devices
- Require internet access
- Store video or audio of any kind

The radio exposure from the ESP32 is far below legal safety limits and comparable to a standard WiFi router.

### Is It Private?
RuView runs **100% locally** on your home network. No data leaves your house. The system processes raw signal numbers — it never captures images, video, or audio. Even if someone intercepted the data stream, they would only see numbers like:

```json
{ "breathing_rate_bpm": 14.2, "heart_rate_bpm": 68, "presence": true }
```

### Can Neighbors Sense Into My Home?
No. The ESP32 nodes only receive signals from **your router** on **your network**. A neighbor's system would be listening to their own router's signals, not yours.

---

## Official Resources

| Resource | Link |
|----------|------|
| GitHub Repository | https://github.com/ruvnet/RuView |
| Live Demo (no hardware needed) | https://ruvnet.github.io/RuView/ |
| Observatory Demo | https://ruvnet.github.io/RuView/ui/observatory.html |
| Pose Fusion Demo | https://ruvnet.github.io/RuView/pose-fusion.html |
| ESP32-S3 Official Docs | https://docs.espressif.com/projects/esp-dev-kits/en/latest/esp32s3/esp32-s3-devkitc-1/index.html |
| ESP CSI Official Repo | https://github.com/espressif/esp-csi |
| User Guide (detailed) | docs/user-guide.md (in this repo) |

---

*Generated for RuView — WiFi DensePose Human Sensing System*
*Hardware cost as low as $8 per node | Fully offline | No cameras | No wearables*
