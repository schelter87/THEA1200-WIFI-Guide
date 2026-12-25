<!-- page:skip-start -->
[🇩🇪 Deutsch](README.md) · **🇬🇧 English**
<!-- page:skip-end -->

# THEA1200 Wi-Fi Internet Guide · THEA1200 per WLAN ins Internet

<!-- page:skip-start -->
*Step-by-step guide (English) · [Deutsche Version hier](README.md)*

🌐 **Read as a web page:** [schelter87.github.io/THEA1200-WIFI-Guide/?lang=en](https://schelter87.github.io/THEA1200-WIFI-Guide/?lang=en)
<!-- page:skip-end -->

This guide explains how to get the **THEA1200** by Retro Games Ltd. onto the internet using an **ESP32-S3** as a USB Wi-Fi adapter – including every pitfall that came up during the first build.

It is based on the open-source project **[DIYTechnologist/thea1200_esp_wifi](https://github.com/DIYTechnologist/thea1200_esp_wifi)**. This guide adds a detailed walkthrough for Windows users, the Workbench setup, and an important difference for certain boards (see [step 5](#5-thea1200-enable-the-serial-port)).

> ⚠️ **Unofficial, use at your own risk.** Neither Retro Games Ltd. nor the author of the ESP32 project supports this guide. Always make backups before changing anything.

---

## Contents

1. [How it works](#1-how-it-works)
2. [Required hardware](#2-required-hardware)
3. [Build and flash the firmware (Windows + WSL)](#3-build-and-flash-the-firmware-windows--wsl)
4. [Write the Wi-Fi credentials to the ESP32](#4-write-the-wi-fi-credentials-to-the-esp32)
5. [THEA1200: enable the serial port](#5-thea1200-enable-the-serial-port)
6. [Get the software for the Workbench](#6-get-the-software-for-the-workbench)
7. [Unpack and install on the Amiga](#7-unpack-and-install-on-the-amiga)
8. [Set up MiamiDX](#8-set-up-miamidx)
9. [Test the connection](#9-test-the-connection)
10. [Troubleshooting](#10-troubleshooting)
11. [Usage tips](#11-usage-tips)
12. [Extras: browser, e-mail, PNG images, clock and music](#12-extras-browser-e-mail-png-images-clock-and-music)

---

## 1. How it works

The THEA1200 has neither Wi-Fi nor Ethernet. Internally it runs Linux with a customised version of the Amiga emulator Amiberry.

The trick: an ESP32-S3 is connected via USB and appears to Linux as a serial port. Amiberry routes the Amiga's emulated serial port (`serial.device`) to it. The ESP32 runs a PPP server that forwards the data to the internet over Wi-Fi. On the Amiga, the TCP/IP stack **MiamiDX** establishes the PPP connection.

```
Amiga (MiamiDX) → serial.device → Amiberry → USB → ESP32-S3 (PPP server) → Wi-Fi → Internet
```

The ESP32 assigns the addresses automatically via PPP: Amiga `10.77.0.2`, ESP32 (gateway) `10.77.0.1`.

---

## 2. Required hardware

### ESP32-S3 board – check the USB chip!

The THEA1200's Linux kernel only recognises certain USB-serial chips.

| USB chip on the board | Works with the THEA1200? |
|---|---|
| **CH343** (CDC-ACM) | ✅ yes – recommended |
| FTDI (FT232 / FT231X) | ✅ yes, according to the project |
| CP2102 / CP2104 | ❌ no |
| CH340 | ❌ no |
| native USB port only, no bridge chip | ❌ not currently (not yet implemented in the project) |

**Tested and working:** Waveshare **ESP32-S3-DEV-KIT-N16R8** (WROOM-1 module, CH343 + CH334 on board). The **N8R8** variant is identical apart from the smaller flash and should work the same.

Not suitable or not recommended:
- **ESP32-S3-Nano** and similar mini boards: only have the native USB port, no CH343.
- Variants with a **WROOM-2 module** (e.g. "N32R16V", 32 MB flash): use octal-SPI flash and would need an adjusted build configuration.

With cheap "DevKitC-1" clones, make sure the listing says **CH343** – identical-looking boards also exist with CP2102 or CH340.

Whether the board comes with or without soldered pin headers doesn't matter; the pins are not used.

### Also needed

- A **USB cable with data lines** (not a charge-only cable) matching the board (usually USB-C to USB-A).
- **2.4 GHz Wi-Fi** – the ESP32 can't do 5 GHz.
- A **USB stick** for transferring files to the THEA1200.
- A PC to build the firmware (described here: Windows 10/11).

---

## 3. Build and flash the firmware (Windows + WSL)

At the time of writing, the project provides **no prebuilt firmware**; it has to be built with ESP-IDF. The build commands are meant for Linux. On Windows the easiest way is **WSL** (Linux inside Windows).

### 3.1 Enable virtualisation

WSL2 needs the CPU's hardware virtualisation.

- Check: Task Manager → **Performance → CPU** → "Virtualization: **Enabled**"?
- If disabled: turn it on in the BIOS/UEFI. On AMD the option is usually called **SVM Mode**, on Intel **Intel Virtualization Technology / VT-x**.

### 3.2 Install WSL with Ubuntu 24.04

> ⚠️ **Important: use Ubuntu 24.04, not newer.** According to the project, the ESP-IDF installer needs **Python 3.9 to 3.13**. Newer Ubuntu releases ship a Python that is too new.

In a PowerShell window **run as administrator**:

```powershell
wsl --install -d Ubuntu-24.04
```

If you get an error about the "Virtual Machine Platform":

```powershell
wsl.exe --install --no-distribution
```

… then restart the PC and repeat the first command. On first start, Ubuntu asks for a Linux username and password.

Make sure you actually open **this** Ubuntu version later on:

```powershell
wsl -l -v                 # lists all installed Linux distributions
wsl -d Ubuntu-24.04       # starts Ubuntu 24.04 specifically
```

In the Ubuntu window, check: `python3 --version` should show **3.12.x**.

> 💡 The commands in sections 3.3 to 4 belong in the **Ubuntu window** (prompt `user@host:~$`), not in PowerShell (`PS C:\...>`). In PowerShell, `~`, `make` and `.sh` scripts don't work as expected.

### 3.3 Install tools, ESP-IDF and the project (in the Ubuntu window)

```bash
cd ~
sudo apt update
sudo apt install -y git wget flex bison gperf python3 python3-pip python3-venv cmake ninja-build ccache libffi-dev libssl-dev dfu-util libusb-1.0-0 make
sudo usermod -aG dialout $USER

mkdir -p ~/esp
git clone -b v6.0.1 --recursive https://github.com/espressif/esp-idf.git ~/esp/esp-idf
cd ~/esp/esp-idf && ./install.sh esp32s3

git clone https://github.com/DIYTechnologist/thea1200_esp_wifi.git ~/thea1200_esp_wifi
```

`install.sh` should end with "All done!".

Then restart WSL once so the `dialout` permission takes effect – in PowerShell:

```powershell
wsl --shutdown
```

### 3.4 Pass the ESP32 through to WSL (usbipd)

WSL doesn't see USB devices on its own. That's what **usbipd-win** is for:

```powershell
winget install --exact dorssel.usbipd-win
```

Then close and reopen PowerShell (as administrator) and plug in the ESP32:

```powershell
usbipd list
```

Boards like the Waveshare DEV-KIT show up **twice**:

| Entry (example) | What it is |
|---|---|
| `303a:1001` "USB JTAG/serial debug unit" | the ESP32's native USB port – do **not** use |
| `1a86:55d3` "USB-Enhanced-SERIAL CH343" | the CH343 – use **this one** |

With the BUSID of the **CH343** (far left in the list, e.g. `1-2`):

```powershell
usbipd bind --busid <BUSID>
usbipd attach --wsl --busid <BUSID>
```

An Ubuntu window must be open while you do this. `bind` is only needed once; `attach` has to be repeated after every Windows/WSL restart and every time you unplug the board.

Check in the Ubuntu window:

```bash
ls /dev/ttyACM*
```

### 3.5 Build and flash (in the Ubuntu window)

```bash
. ~/esp/esp-idf/export.sh
cd ~/thea1200_esp_wifi
make set-target
make build
make flash PORT=/dev/ttyACM0
```

Success looks like several "Hash of data verified" lines and "Hard resetting via RTS pin… Done" at the end. The many `NOTE:` messages during the build are informational only.

> 💡 In WSL the CH343 is usually `/dev/ttyACM0`, because only that one port is passed through to Ubuntu. `ttyACM1` only matters on the THEA1200 (see [step 5](#5-thea1200-enable-the-serial-port)).

---

## 4. Write the Wi-Fi credentials to the ESP32

```bash
cd ~/thea1200_esp_wifi
cp wifi_credentials.csv.example wifi_credentials.csv
cat wifi_credentials.csv      # look at the layout
nano wifi_credentials.csv     # edit
```

> ⚠️ **Pitfall:** the example file contains explanation lines starting with `#`. Don't just delete the hash in front of an **explanation line** – its text will end up in the Wi-Fi name. The data line must **start directly with the Wi-Fi name**, in the format the example line shows.

In nano: save with **Ctrl+O**, Enter, exit with **Ctrl+X**.

```bash
make provision PORT=/dev/ttyACM0
```

Check: the last line must read exactly `Provisioned SSID '<your Wi-Fi name>'` – with no extra text.

Optional test whether the PPP server responds:

```bash
make probe PORT=/dev/ttyACM0
```

Expected: `PASS: ESP32 PPP server responded with PPP/LCP frames.`

That's all for the PC. Plug the ESP32 into a USB port on the THEA1200.

---

## 5. THEA1200: enable the serial port

The THEA1200's system manager has no setting for the serial port. The routing is configured in the Amiberry configuration file instead.

In the tested setup, the Workbench hard drives and the configuration were on the USB stick:

```
thea1200_system.uae   ← Amiberry configuration
thea1200_system.vhd   ← "System" drive
thea1200_work.vhd     ← "Work" drive
```

> ⚠️ **First:** switch off the THEA1200, connect the stick to the PC and **back up these three files**. Never delete, move or rename the `.vhd` files.

Open `thea1200_system.uae` in a text editor and **append at the end**:

```ini
serial_port=/dev/ttyACM1
serial_hardware_ctsrts=false
serial_translate=false
```

One setting per line, no spaces around the `=`. Save as UTF-8.

### ⭐ Important: `ttyACM1` instead of `ttyACM0`

The project documentation says `/dev/ttyACM0`. **On boards with two USB functions** (like the Waveshare ESP32-S3-DEV-KIT with CH343 + CH334 hub), the ESP32's native USB-JTAG port also shows up in Linux – also as `ttyACM`. It is detected first and takes `ttyACM0`; the CH343, which carries the PPP traffic, then becomes **`ttyACM1`**.

Symptom of the wrong port: MiamiDX hangs at "Configuring PPP level LCP" and then reports "unable to configure the link level protocol".

**Rule of thumb:** try `ttyACM1` first; if it doesn't work, try `ttyACM0`.

Plug the stick into the **switched-off** THEA1200 and turn it on.

---

## 6. Get the software for the Workbench

All free on [Aminet](https://aminet.net). Copy the files **unopened** (as `.lha`) to the root of the USB stick:

| File | Purpose | Download |
|---|---|---|
| `lha.run` | Archiver for the Amiga (LhA 2.15, self-extracting) | https://aminet.net/util/arc/lha.run |
| `mui38usr.lha` | MUI 3.8 – the GUI system MiamiDX needs | https://aminet.net/util/libs/mui38usr.lha |
| `MiamiDx10cmain.lha` | MiamiDX main archive (**no** hyphen in the name!) | https://aminet.net/comm/tcp/MiamiDx10cmain.lha |
| `MiamiDx10c-MUI.lha` | MUI interface for MiamiDX | https://aminet.net/comm/tcp/MiamiDx10c-MUI.lha |

If an Aminet link doesn't download directly: on Aminet package pages, the download is the inconspicuous **"Download: …lha"** line in the info box at the top. Alternatively use a mirror, e.g. `https://ftp.fau.de/aminet/` + the same path.

> ⚠️ **Don't unpack on Windows (e.g. with 7-Zip)!** In testing, the Amiga installers failed with files unpacked on Windows (error `COPYLIB: can't open file`). Unpacked on the Amiga with LhA, everything worked.

> 💡 Only plug in or remove the stick holding the `.vhd` files while the THEA1200 is **switched off** – System and Work run from it.

---

## 7. Unpack and install on the Amiga

Boot the THEA1200 into the Workbench and open **System → Shell**. Find the stick's drive with:

```
info
```

Below, `STICK:` stands for the stick's device name from the `info` list (e.g. `DH2:`). Device names have the advantage that no quotes are needed (volume names such as "USB Fixed" contain spaces).

### 7.1 Install LhA

```
cd RAM:
copy STICK:lha.run RAM:
protect lha.run +e
lha.run
copy lha_68020 C:lha
protect C:lha +e
```

### 7.2 Install MUI

```
lha x STICK:mui38usr.lha RAM:MUI38/
```

On the Workbench, run **Ram Disk → MUI38 → MUI → Install-MUI** and choose the intermediate user level.

> ⚠️ As the destination choose **`Work:`** (use "Show drives" if needed), **not** the USB stick.

Then **do a proper reboot** (Ctrl + left Amiga + right Amiga) – only then is MUI active. Check in the Shell:

```
version muimaster.library
```

### 7.3 Install MiamiDX

Unpack both archives **into the same folder** (this is intended):

```
lha x STICK:MiamiDx10cmain.lha RAM:Miami/
lha x STICK:MiamiDx10c-MUI.lha RAM:Miami/
```

Run **Ram Disk → Miami → MiamiDx10_Install → Install**:
- Icons: **standard**
- Interface: **MUI**
- Destination: **Work:** (not Ram Disk, not the USB stick)

Reboot afterwards. MiamiDX will then be in `Work:`.

> Note: without registration, MiamiDX runs as an "Evaluation Version".

---

## 8. Set up MiamiDX

Start `Work:MiamiDx`. In MiamiDX three things belong together: a **Hardware** profile, a **Dialer** profile and the **Interface** that uses both. Profile names are up to you.

### 8.1 Hardware → New → Serial

| Field | Value |
|---|---|
| Name | e.g. `ESP32` |
| Type | serial device driver |
| Driver | `serial.device` (MiamiDX adds `DEVS:` itself) |
| Unit | `0` |
| Speed | **115200** |
| Flow control | **Xon/Xoff** (required according to the project) |
| MTU | `1500` |
| Use CD | **off** (the ESP32 provides no carrier detect) |
| EOF mode | auto |
| Serial mode | 8N1 |

> Watch out: if the **Driver** field stays empty, MiamiDX later reports "unable to open device '' unit 0".

### 8.2 Dialer → New

| Field | Value |
|---|---|
| Name | e.g. `Nullmodem` |
| Dial script | **clear completely** (click the first line → Del, until empty) |
| Phone numbers | empty |
| Login ID / Password | empty |

### 8.3 Interfaces → New

- Interface type: **PPP dial-out**, Interface: **Internet**
- Hardware: the profile you just created
- Dialer: the profile you just created
- **IP type: dynamic**
- **Gateway type: dynamic**

### 8.4 Add DNS servers

**Database** → set the selector at the top to **DNS servers** → **Add** → `1.1.1.1`, **Add** again → `1.0.0.1`.

### 8.5 Save!

> ⚠️ MiamiDX does **not** save automatically. Right mouse button → menu **Project → Save**. Without saving, all settings are gone after the next reboot.

---

## 9. Test the connection

In MiamiDX click **Interfaces → Online**. If the dial window ("Miami dial window") opens, press **Online (F2)** there – this skips dialling.

The status in the interface list should change to **online**.

Test in the Shell (stop with **Ctrl+C**):

```
Work:MiamiPing 10.77.0.1     ; ESP32 reachable?
Work:MiamiPing 1.1.1.1       ; internet reachable?
Work:MiamiPing aminet.net    ; name resolution (DNS) ok?
```

In testing: 0 % packet loss, round-trip times around 50 ms.

---

## 10. Troubleshooting

| Problem | Cause / solution |
|---|---|
| PowerShell: `install.sh`, `make` or `~` don't work | These commands belong in the **Ubuntu window**, not in PowerShell. |
| `wsl --install` reports missing virtualisation | `wsl.exe --install --no-distribution`, reboot; enable SVM/VT-x in the BIOS if needed. |
| ESP-IDF installer complains about Python | Ubuntu version too new → use Ubuntu **24.04** (`wsl -d Ubuntu-24.04`). |
| `usbipd` not found | `winget install --exact dorssel.usbipd-win`, then reopen PowerShell. |
| `usbipd attach`: "no WSL 2 distribution running" | Open an Ubuntu window first and keep it open. |
| No `/dev/ttyACM*` in Ubuntu | Repeat `usbipd attach`; check the data cable. |
| `Provisioned SSID` contains extra text | Explanation text from the CSV was kept instead of just entering values – fix the file, run `make provision` again. |
| Amiga installer: `COPYLIB: can't open file` | Unpack the archive on the Amiga with LhA instead of on Windows; destination `Work:` instead of the USB stick. |
| MiamiDX installer: "You need to install MUI 3.8 …" | MUI not (fully) installed or no reboot afterwards. Check with `version muimaster.library`. |
| MiamiDX: "No dialer definition exists yet" | Create a profile under **Dialer** first, then the interface. |
| MiamiDX: "unable to open device '' unit 0" | `serial.device` is missing in the Driver field of the hardware profile. |
| MiamiDX hangs at "Configuring PPP level LCP" → "unable to configure the link level protocol" | Data isn't reaching the ESP32. Check `serial_port` in the `.uae` – **swap `ttyACM1` / `ttyACM0`** (see step 5). Is another program holding the serial port (e.g. a terminal program)? Then reboot. |
| MiamiDX settings gone after reboot | Not saved → **Project → Save**. |
| Screen goes black after starting a program | **Left Amiga + N** brings the Workbench to the front; **Left Amiga + M** cycles through screens. |

---

## 11. Usage tips

- **Keyboard:** the Workbench may start with a US layout. On a German keyboard this means: `:` = Shift + Ö, `"` = Shift + Ä, `/` = key to the right of the full stop, `-` = ß key, **Y and Z swapped**. Change it via **Prefs → Input**.
- **Reboot:** Ctrl + left Amiga + right Amiga. Close programs first and wait a few seconds.
- **Ram Disk** is cleared on every reboot – don't install anything permanent there.
- **The Workbench only shows files that have an icon (.info).** To show everything: Window → Show → All Files.
- **Browsing:** classic Amiga browsers (e.g. AWeb, IBrowse) barely cope with modern HTTPS- and JavaScript-heavy websites. Simple sites, Aminet, FTP, IRC and BBSes work well.

---

## 12. Extras: browser, e-mail, PNG images, clock and music

Optional – once the connection works. Everything here was tested on the THEA1200 (Workbench 3.1, 68020 **without FPU**). Put archives on the stick unopened, as in step 6, and unpack them on the Amiga with LhA.

### 12.1 First: give it more memory

The THEA1200 Workbench starts with little memory. With AmiSSL and YAM that isn't enough: programs crash (e.g. Guru `80000008`) or connections fail with empty replies.

Memory is set **in the THEA menu**, not in the `.uae` file (entries like `fastmem_size` are ignored): **hold the HOME key for 2 seconds** → Workbench settings → move the **Memory** slider to the maximum (40 MB = 8 MB chip + 32 MB fast). Check in the Shell with `avail`.

### 12.2 HTTPS: AmiSSL

| File | Purpose |
|---|---|
| `AmiSSL-v5-OS3.lha` | AmiSSL 5 – needed by AWeb, among others (Aminet `util/libs/`) |
| `AmiSSL-v6-OS3.lha` | AmiSSL 6 – needed by the current YAM (Aminet `util/libs/`) |

Install both with their installers to `Work:AmiSSL`, **v5 first, then v6**. They coexist fine. Reboot afterwards.

### 12.3 Browser: AWeb

- `ClassAct2Demo.lha` (Aminet `dev/gui/`) – GUI classes AWeb needs. Run the installer and pick the 68020 version.
- Install AWeb APL 3.5 (Aminet `comm/www/`) to `Work:` with its installer.
- **If AWeb crashes on start (Guru `8000000B`):** the 68020 build needs an FPU, which the THEA doesn't have (see 12.8). Take `aweb.000` (68000 build) from `aweb_3_5_091.lha` and replace the `AWeb` program with it. Rename the original first, e.g. to `AWeb.alt`.
- If AWeb asks about an unknown certificate on the first HTTPS page, you can confirm it with **Accept**.
- **Open modern sites through FrogFind:** many of today's websites (heavy JavaScript, HTTPS only) can't be shown by AWeb, and some even crash it. [FrogFind](http://frogfind.com/) is a search engine for vintage computers: it runs over plain HTTP and serves the pages it finds in a simplified form. Set it as the start page under **Settings → Network settings → Options → Homepage**: `http://frogfind.com/`. Put `http://frogfind.com/?q=%s` in the **Auto-search URL** field below it, so AWeb searches terms typed into the address bar via FrogFind. Confirm with **Save**. There is also a German site, `http://frogfind.de/` (search: `http://frogfind.de/?q=%s`); it does block you for a while after certain search terms.

### 12.4 E-mail: YAM

Get the YAM 2.10 nightly build for AmigaOS 3 from [nightly.yam.ch](http://nightly.yam.ch/) (needs AmiSSL 6.1 or newer). **Shorten the long file name on the PC**, e.g. to `YAM.lha` – the Workbench cuts names off at about 30 characters.

YAM also needs (all on Aminet): `codesets` and the MUI classes `MCC_BetterString`, `MCC_NList`, `MCC_TextEditor` and `MCC_TheBar`. From each archive copy only the AmigaOS 3 files:

```
copy codesets/Libs/AmigaOS3/codesets.library LIBS:
copy codesets/Charsets LIBS:Charsets ALL QUIET
copy MCC_NList/Libs/MUI/AmigaOS3/#?.mc? MUI:Libs/mui/
```

(Repeat the `MCC_NList` copy line for the other three MCC packages.) Reboot afterwards.

**YAM in German:** the German translation is in `Catalogs/german`, but a German Workbench 3.1 looks for `deutsch`. Copy it once, then restart YAM:

```
makedir Work:YAM/Catalogs/deutsch
copy Work:YAM/Catalogs/german/YAM.catalog Work:YAM/Catalogs/deutsch/
```

A few newer texts stay in English because the translation is slightly older than the nightly build.

**Account setup** (example for a provider with SSL ports):

| | Server | Port | Security |
|---|---|---|---|
| Incoming (POP3) | provider's mail server | **995** | SSL/TLS |
| Outgoing (SMTP) | provider's mail server | **465** | SSL/TLS, authentication on |

> 💡 **Password and US keyboard:** with the US layout, `y`/`z` and special characters end up wrong in the password field – YAM then only says "Couldn't connect". Easiest fix: use a password **without y, z and special characters**.

> 💡 **Check the account details carefully:** the values above are only an example. Before the first fetch, look up your mail provider's help pages and compare everything one by one: server names for POP3 and SMTP, ports, encryption (SSL/TLS or STARTTLS), user name (often the full e-mail address, sometimes a separate account name) and password. Some providers also require POP3 to be enabled in the account settings first.

> 💡 **Error on the "USER" command:** if YAM says the server answered `USER` incorrectly although everything worked before, the server is usually blocking you briefly – for example after an aborted fetch or many attempts in a row. Wait 10–15 minutes instead of clicking **Get** repeatedly. If the error appears on a fresh setup, check user name, password and port (see above) and make sure enough memory is free (12.1).

> 💡 **Debugging YAM:** there is a debug build (`YAM.debug`). With `setenv yamdebug net,stdout` and `YAM.debug >RAM:log.txt` a detailed connection log goes to `RAM:log.txt`. Delete it afterwards – the file is over 40 MB.

### 12.5 PNG images: PNG datatype

Workbench 3.1 can't show PNG out of the box (YAM's icons are missing then). Other PNG datatypes such as WarpPNG need `picture.datatype` v43 and don't run here.

Unpack `PNG_dt.lha` (Aminet `util/dtype/`) and copy:

```
copy PNG_dt/Devs/DataTypes/PNG#? DEVS:DataTypes/
copy PNG_dt/Classes/DataTypes/png.datatype.020 SYS:Classes/DataTypes/png.datatype
AddDataTypes REFRESH
```

### 12.6 Set the clock automatically

The THEA1200 forgets the time when switched off (it then shows 1 January). Mails get a wrong date. Fix: fetch the time from the internet on every connection.

Unpack `sntp.lha` (Aminet `comm/net/`), then:

```
copy sntp/sntp C:
setenv TZONE CET-1
copy ENV:TZONE ENVARC:
```

`CET-1` is Central European winter time; `CET-2` in summer. For other time zones adjust the value. Test (Miami online): `sntp pool.ntp.org`, then `date`.

> ⚠️ **AveNTP** fetches the right time but can't set it on a German Workbench (error `Bad args`), because it calls the `date` command with English month names.

To run it automatically, create a text file `S:ZeitSync` with this content (e.g. with `ed S:ZeitSync`):

```
failat 21
lab nochmal
wait 30
C:sntp >T:sntp.log pool.ntp.org
search T:sntp.log stratum quiet
if warn
  skip nochmal back
endif
delete T:sntp.log quiet
```

and start it in the background at boot:

```
echo >>S:User-Startup "run >NIL: execute S:ZeitSync"
```

The script retries every 30 seconds until Miami is online and the time server has answered. `failat 21` keeps the script from aborting when `sntp` reports an error before Miami is running (`Couldn't open bsdsocket.library`). The script recognises success by the word "stratum" in the output. An Amiga Forever update may replace the User-Startup – then enter the `echo` line again.

### 12.7 Tip: prepare commands on the PC

Write long command sequences into a text file on the PC, copy it to the stick and run it on the Amiga with `execute STICK:file.txt`. That saves typing and typos with the US layout. Important: the file needs Unix line endings (LF) – save it in an editor such as Notepad++ or VS Code, not in Windows Notepad.

**Your own shortcuts:** `echo >>S:Shell-Startup "alias name command []"` creates short commands that work in every new Shell (`alias` lists them). If a name appears twice in the file, the last line wins. Example for a note: `alias notiz ed Work:Notizen.txt`.

**Icon for a text file:** a file created with Ed has no icon, and "Snapshot" doesn't create one on Workbench 3.1. Just copy an existing project icon (e.g. `copy Work:MiamiDx.guide.info Work:Notizen.txt.info`), then set `C:Ed` as default tool under **Icons → Information**. With **Leave Out** it stays on the Workbench permanently.

### 12.8 Music: MP3 and Amiga modules

**Result first:** MP3 plays smoothly if the files are converted to **22050 Hz** on the PC first – in the Shell with **MPEGA** even in stereo. At 44.1 or 48 kHz the THEA is too slow. Video (MP4 etc.) isn't feasible on a 68020.

**Packages needed (Aminet):**

| Package | Purpose |
|---|---|
| `mus/play/MPEGA35.lha` | MP3 player for the Shell |
| `util/libs/mpega_library.lha` | MP3 decoder needed by all players |
| `mus/play/hippoplayer.lha` + `mus/play/hippoplayerupdate.lha` | player with GUI; MP3 only from the update (2.67) |
| `driver/audio/ahiusr_4.18.lha` | AHI audio system (optional, see below) |

**mpega.library:** take the version **without FPU** from the archive and rename it while copying:

```
copy mpega_library/libs/mpega020.library LIBS:mpega.library
```

**MPEGA in the Shell:**

```
copy mpega/mpega C:
mpega -q 1 -p 10 -t 3000 STICK:song.mp3
```

`-q 1` = medium quality, `-p 10` = higher priority, `-t 3000` = 3-second buffer, `-m` = mono. Stop with **Ctrl+C**. More convenient with aliases in `S:Shell-Startup` (don't forget the space before `[]`):

```
echo >>S:Shell-Startup "alias mp3 mpega -m -q 1 -p 10 -t 3000 []"
echo >>S:Shell-Startup "alias mp3st mpega -q 1 -p 10 -t 3000 []"
```

In every new Shell just type `mp3st STICK:song.mp3`.

**Prepare MP3s on the PC** (e.g. with Shotcut or Audacity): **22050 Hz, 128 kbit/s, stereo**. The sample rate is what matters; the bitrate (128 or 192) makes little difference. Short file names without special characters.

**HippoPlayer:** unpack the base package, copy the libraries from `HippoSupport/Libs` to `LIBS:` (don't overwrite the existing `reqtools.library`), then from the update copy `HiP` over the old version, `HippoPlayer.group` to `S:` and `playsid.library` to `LIBS:`. MP3 settings are under **Pr → Play-2** (MPEGA quality, freq. div., sample buffer). For classic Amiga modules (MOD etc.) HippoPlayer is ideal – the sound chip plays them directly, with no CPU load.

**What didn't work:**

| Attempt | Result | Reason / workaround |
|---|---|---|
| MP3 at 48 kHz (or 44.1 kHz) | playback drags like a slow record | CPU too slow. Convert to 22050 Hz on the PC. |
| MPEGA with `-q 2` (best quality) | drags | too much work; use `-q 1` |
| `mpega ?` for help | "Unable to open MPEG Audio stream '?'" | `mpega` without arguments shows the help |
| MPEGA without the library | "Can't find mpega.library" | install `mpega_library.lha` (see above) |
| Raising CPU speed / JIT in the THEA menu | no improvement | already at maximum by default, CPU JIT and FPU JIT are on |
| HippoPlayer with MP3 | plays, but crackles noticeably more than MPEGA in the Shell | the GUI costs CPU time; a larger sample buffer and priority +1 help only a little |
| HippoPlayer via AHI (Paula 8 bit stereo++) | slight hiss instead of crackle | 8-bit output; raising master volume helps a bit |
| **AmigaAMP 3** (`mus/play/AmigaAMP3-68k.lha`) | crash on start, Guru `8000000B` | needs an FPU – the THEA has none (see below) |
| AHI mode "Paula: DMA 8 bit stereo" | no frequency setting | fixed rate; use "8 bit stereo++" at 22050 Hz |

> ⚠️ **The THEA1200 has no FPU.** The `cpu` command shows only "68020" – the `fpu_model=68881` entry in the `.uae` is ignored. Programs that need an FPU crash with Guru `8000000B` (e.g. AWeb's 68020 build and AmigaAMP 3). So always use the builds for **68000** or **68020 without FPU**, for libraries e.g. `mpega020.library` instead of `mpega020FPU.library`.

---

## Credits

The real work – firmware and concept – is by **DIYTechnologist**: [github.com/DIYTechnologist/thea1200_esp_wifi](https://github.com/DIYTechnologist/thea1200_esp_wifi). This guide merely documents one specific, successfully tested setup.

Software: MiamiDX (Holger Kruse / Nordic Global), MUI (Stefan Stuntz), LhA (Stefan Boberg et al.), ESP-IDF (Espressif), usbipd-win (dorssel). All rights belong to their respective authors.

## License

This guide is released under the [MIT License](LICENSE).

<!-- page:skip-start -->
---

**Updating the web page:** `index.html` is generated from `README.md` and `README.en.md`. After changing a README, run `python3 tools/build_page.py` (check only: `python3 tools/build_page.py --check`).
<!-- page:skip-end -->
