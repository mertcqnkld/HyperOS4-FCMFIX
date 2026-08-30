# HyperOS FCM Notification Fix (Cloud & Automated Patcher)

<div align="center">

[![GitHub Workflow](https://img.shields.io/badge/GitHub%20Actions-Automated%20Patcher-blue?logo=githubactions&logoColor=white)](#-github-actions-ile-otomatik-yamalama)
[![Magisk Module](https://img.shields.io/badge/Magisk%20%2F%20KernelSU%20%2F%20APatch-Supported-success?logo=android&logoColor=white)](#-kurulum-rehberi)
[![Supported OS](https://img.shields.io/badge/HyperOS%201.0--3.0%20%2F%20MIUI%2014-Compatible-orange)](#)
[![Zero Battery Drain](https://img.shields.io/badge/Battery%20Drain-0%25%20%28Native%20Bytecode%29-brightgreen)](#)

**Xiaomi, Redmi ve POCO HyperOS / MIUI cihazlar için Google FCM (Push Bildirim) Otomatik GitHub Yamalama Reposu**

[Türkçe Kılavuz](#-türkçe-kılavuz) | [English Guide](#-english-guide)

</div>

---

<a name="türkçe-kılavuz"></a>
## 🇹🇷 Türkçe Kılavuz

### 📌 Bu Proje Ne İşe Yarar?
Xiaomi HyperOS ve MIUI ROM'larda (özellikle China ROM ve agresif pil optimizasyonuna sahip sürümlerde), arka planda durdurulan uygulamalar Google Play Hizmetleri (GMS) üzerinden gelen **FCM (Firebase Cloud Messaging) bildirimlerini alamaz veya gecikmeli alır**. 

Bu repo, sistemin `services.jar` ve `miui-services.jar` dosyalarına bayt kodu düzeyinde (bytecode patching) 4 kritik düzeltme (vektör) uygular:
1. **Dinamik FCM Wake Filtresi**: FCM push bildirimi geldiğinde uygulamanın arka planda güvenle uyanmasını sağlar.
2. **Greeze Screen-OFF Thaw**: Ekran kapalıyken dondurulan (frozen) mesajlaşma uygulamalarını bildirim anında çözer.
3. **GMS Doze & Quick-Freeze Koruması**: Google Play Hizmetleri'nin derin uykuya alınarak bağlantısının kesilmesini önler.
4. **AutoStart C2DM İzin Baypası**: Otomatik başlatma izni kapalı olsa bile FCM push tetikleyicilerinin hedefine ulaşmasını sağlar.

Bu işlem **0 arka plan servisi**, **0 daemon** ve **%0 CPU tüketimi** ile tamamen saf Android framework düzeyinde çalışır.

---

### 🚀 GitHub Actions ile 1-Tıkla Otomatik Yamalama

Kendi cihazınız için modülü bilgisayarınıza hiçbir şey yüklemeden GitHub üzerinde oluşturabilirsiniz:

1. Bu depoyu kendi GitHub hesabınıza **Fork** edin veya depoya gidin.
2. Üst menüden **Actions** sekmesine tıklayın.
3. Sol tarafta yer alan **HyperOS FCM Automated Patcher** iş akışını seçin.
4. **Run workflow** butonuna tıklayın ve ayarları girin:
   - **`services_url`**: Cihazınızın `services.jar` dosyasının indirme bağlantısı (Google Drive, GitHub Raw, Catbox, Dropbox, doğrudan link vb.).
   - **`miui_services_url`**: Cihazınızın `miui-services.jar` dosyasının indirme bağlantısı.
   - **`sdk`**: Android SDK seviyeniz:
     - `36` ➔ Android 16 (HyperOS 3.0)
     - `35` ➔ Android 15 (HyperOS 2.0)
     - `34` ➔ Android 14 (HyperOS 1.0)
     - `33` ➔ Android 13 (MIUI 14)
   - **`os`**: `hyperos` veya `miui14`
   - **`region`**: `cn` (Çin) veya `global`
   - **`create_release`**: `true` seçilirse hazır dosyalar GitHub **Releases** bölümüne yüklenir.
5. **Run workflow** diyerek işlemi başlatın. Yaklaşık 15-30 saniye içinde yamalama bitecektir.
6. İş akışı tamamlandığında **Artifacts** veya **Releases** kısmından `HyperOS-FCM-Fix-Patched-v1.2.zip` dosyasını indirin!

---

### 📱 Gerekli JAR Dosyalarını Cihazdan Nasıl Alırım?

#### Yöntem 1: Root Yetkisi ile (Termux / MT Manager / ADB)
Cihazınızda root varsa, dosyaları doğrudan kopyalayabilirsiniz:
```bash
# services.jar
/system/framework/services.jar

# miui-services.jar (ROM'a göre aşağıdaki konumlardan birindedir)
/system_ext/framework/miui-services.jar
# veya /system/system_ext/framework/miui-services.jar
```
ADB ile bilgisayara çekmek için:
```bash
adb pull /system/framework/services.jar
adb pull /system_ext/framework/miui-services.jar
```

#### Yöntem 2: ROM Zip Dosyasından
İndirdiğiniz Fastboot / Recovery ROM içerisinden `payload.bin` (veya `system.img` ve `system_ext.img`) dosyalarını ayıklayarak yukarıdaki yollardan temin edebilirsiniz.

---

### 📲 Kurulum Rehberi
1. Üretilen `HyperOS-FCM-Fix-Patched-v1.2.zip` dosyasını telefonunuza atın.
2. **Magisk Manager**, **KernelSU** veya **APatch** uygulamasını açın.
3. **Modüller (Modules)** ➔ **Dahili Depolamadan Yükle (Install from storage)** seçeneğiyle zip'i seçip flaşlayın.
4. Cihazınızı **Yeniden Başlatın (Reboot)**.

---

### 💻 Yerel Bilgisayarda Çalıştırma (Offline)

Repoyu klonlayıp kendi bilgisayarınızda da yamalama yapabilirsiniz:
- **Gereksinimler:** Java (JDK 17+) ve Python 3.x

```bash
# Girdileri URL ile belirtme:
python scripts/patch.py --services "https://link-to/services.jar" --miui-services "https://link-to/miui-services.jar" --sdk 36 --os hyperos --region cn

# Veya dosyaları doğrudan input/ klasörüne atıp çalıştırma:
# input/services.jar ve input/miui-services.jar
python scripts/patch.py --sdk 36
```
Oluşturulan flaşlanabilir modül `output/` dizininde hazır olacaktır.

---

<a name="english-guide"></a>
## 🇬🇧 English Guide

### 📌 Overview
On Xiaomi HyperOS and MIUI ROMs, background applications frequently fail to wake up or receive **Google Cloud Messaging / Firebase (FCM) push notifications** in a timely manner.

This repository provides an automated GitHub Actions CI workflow to patch `services.jar` and `miui-services.jar` with 4 surgical bytecode vectors:
1. **Dynamic FCM Wake Filter**: Safely wakes up target apps on incoming push intents.
2. **Greeze Screen-OFF Thaw Engine**: Unfreezes cached messaging processes during screen-off sleep.
3. **GMS Quick-Freeze Neutralizer**: Exempts Google Play Services from aggressive battery doze sleep.
4. **AutoStart C2DM Permission Bypass**: Bypasses Xiaomi autostart restrictions for critical notification intents.

Runs with **0 background daemons** and **0% extra CPU/battery overhead**.

### 🚀 How to Use via GitHub Actions
1. **Fork** this repository.
2. Navigate to the **Actions** tab.
3. Select **HyperOS FCM Automated Patcher**.
4. Click **Run workflow**, paste your download URLs for `services.jar` and `miui-services.jar`, select your target SDK/Region, and run!
5. Download your ready-to-flash `HyperOS-FCM-Fix-Patched-v1.2.zip` module from **Releases** or **Artifacts**.

### 📄 License
Open source and released under the MIT License.
