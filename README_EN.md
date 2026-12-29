<h1 align="center">ASUS Router Icon Completion Project</h1>
  
<p align="center">
<img src="https://raw.githubusercontent.com/Rabbit-Spec/ASUS_Router_Icon/main/Spec/IMG_1327.JPG" width="800" alt="Project Banner"></img>
</p>

---

<p align="center">
  <a href="./README.md">简体中文</a> | <b>English</b>
</p>

---

> **🚀 5,460+ High-Resolution Icons across 23 brands & 96 subcategories — Constantly Growing...**

This project provides a curated set of high-resolution, visually consistent device icons for **ASUS Router** users (`512×512` on native `#F3F3F5` light-gray or transparent backgrounds) to replace the generic default blocks in Web UI and ASUS Router App.

Coverage spans **Apple** (iPhone, iPad, Mac, Apple Watch, HomePod, Apple TV, Vision Pro), **Xiaomi**, **HUAWEI**, **HONOR**, **OPPO**, **OnePlus**, **vivo**, **iQOO**, **Lenovo** (ThinkPad, Xiaoxin, Legion, Yoga, tablets, handhelds), **Samsung** (phones, tablets, watches, TVs, audio, Wi-Fi monitors, smart appliances), **LG** (TVs, monitors, laptops, audio, smart appliances), **Google** (Pixel & Nest), **Microsoft** (Surface & Xbox), **20+ smart home IoT brands**, **NAS & Managed Switches** (Synology, QNAP, UGREEN, Zspace, TP-Link, XikeStor), **consoles**, and **Docker / VM** workloads.

---

## 🌟 Visual Preview
<p align="center">
<img src="https://raw.githubusercontent.com/Rabbit-Spec/ASUS_Router_Icon/main/Spec/IMG_1330.PNG" width="800"></img>
</p>

Transform your dashboard from cluttered to curated with custom icons tailored for modern hardware.

---

## 🚀 Getting Started

### Option 1: One-Click Sync via KoolCenter Plugin (Recommended)
Install the companion open-source plugin **[IconHub-ASUSGO](https://github.com/Rabbit-Spec/IconHub-ASUSGO)** on your ASUS router:

- Automatically syncs categories, subcategories, and `dist/icons.json` directly from this repository with Chinese/English/Pinyin instant search.
- Applies custom icons (plus device renaming & DHCP static binding) through the firmware's native `/applyapp.cgi` endpoint so both Web UI and the ASUS Router mobile app stay in sync.

### Option 2: Manual Upload in ASUS Router App
1. Browse [`ICON/`](./ICON) (or [Google Drive](https://drive.google.com/drive/folders/1w6zYouPUOP0G1IR9nDEX0qy0XRvB1mlw?usp=sharing)) and save the icons you need to your phone's photo library.
2. Open the **ASUS Router App** → **Devices** tab → tap your target device's default icon → **Choose from Album**, crop if needed, and save.

---

## 🛠️ Contribution

Pull requests for missing devices or colorways are welcome:

* **1. Fork this repository**
* **2. Place in `ICON/`**: Follow existing brand/subcategory folders or add a new English brand directory (avoid `# ? & % " ' \` in paths).
* **3. Icon & Naming Standard**: Prefer `512×512` `.jpg` on `#F3F3F5` background (or clean transparent `.png`), and name multi-color hardware as `<Model> (<Color>)` (e.g., `iPhone 17 Pro (星宇橙).jpg`).
* **4. Push & PR**: Once merged, GitHub Actions automatically detects nested folders and rebuilds `dist/`.

---

> **Disclaimer** > All brand logos and trademarks are the property of their respective owners. These icons are provided for personal use and community exchange only. Commercial use is strictly prohibited.

---
