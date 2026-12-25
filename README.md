<!-- page:skip-start -->
**🇩🇪 Deutsch** · [🇬🇧 English](README.en.md)
<!-- page:skip-end -->

# THEA1200 per WLAN ins Internet · THEA1200 Wi-Fi Internet Guide

<!-- page:skip-start -->
*Schritt-für-Schritt-Anleitung (Deutsch) · [English version here](README.en.md)*

🌐 **Als Webseite lesen:** [schelter87.github.io/THEA1200-WIFI-Guide](https://schelter87.github.io/THEA1200-WIFI-Guide/)
<!-- page:skip-end -->

Diese Anleitung beschreibt, wie man den **THEA1200** von Retro Games Ltd. mit einem **ESP32-S3** als USB-WLAN-Adapter ins Internet bringt – inklusive aller Stolperfallen, die beim ersten Aufbau aufgetreten sind.

Grundlage ist das Open-Source-Projekt **[DIYTechnologist/thea1200_esp_wifi](https://github.com/DIYTechnologist/thea1200_esp_wifi)**. Diese Anleitung ergänzt es um eine ausführliche Beschreibung für Windows-Nutzer, die Einrichtung auf der Workbench und eine wichtige Abweichung bei bestimmten Boards (siehe [Schritt 5](#5-thea1200-serielle-schnittstelle-freischalten)).

> ⚠️ **Inoffiziell und auf eigenes Risiko.** Weder Retro Games Ltd. noch der Autor des ESP32-Projekts unterstützen diese Anleitung. Vor Änderungen immer Sicherungskopien anlegen.

---

## Inhalt

1. [So funktioniert es](#1-so-funktioniert-es)
2. [Benötigte Hardware](#2-benötigte-hardware)
3. [Firmware bauen und flashen (Windows + WSL)](#3-firmware-bauen-und-flashen-windows--wsl)
4. [WLAN-Zugangsdaten auf den ESP32 schreiben](#4-wlan-zugangsdaten-auf-den-esp32-schreiben)
5. [THEA1200: serielle Schnittstelle freischalten](#5-thea1200-serielle-schnittstelle-freischalten)
6. [Software für die Workbench besorgen](#6-software-für-die-workbench-besorgen)
7. [Auf dem Amiga entpacken und installieren](#7-auf-dem-amiga-entpacken-und-installieren)
8. [MiamiDX einrichten](#8-miamidx-einrichten)
9. [Verbindung testen](#9-verbindung-testen)
10. [Fehlersuche](#10-fehlersuche)
11. [Tipps zur Bedienung](#11-tipps-zur-bedienung)
12. [Extras: Browser, E-Mail, PNG-Bilder, Uhrzeit und Musik](#12-extras-browser-e-mail-png-bilder-uhrzeit-und-musik)

---

## 1. So funktioniert es

Der THEA1200 hat weder WLAN noch Ethernet. Intern läuft Linux mit einer angepassten Version des Amiga-Emulators Amiberry.

Der Trick: Ein ESP32-S3 wird per USB angeschlossen und meldet sich unter Linux als serielle Schnittstelle. Amiberry leitet die emulierte serielle Schnittstelle des Amiga (`serial.device`) dorthin weiter. Auf dem ESP32 läuft ein PPP-Server, der die Daten per WLAN ins Internet weiterreicht. Auf dem Amiga baut der TCP/IP-Stack **MiamiDX** die PPP-Verbindung auf.

```
Amiga (MiamiDX) → serial.device → Amiberry → USB → ESP32-S3 (PPP-Server) → WLAN → Internet
```

Der ESP32 vergibt per PPP automatisch die Adressen: Amiga `10.77.0.2`, ESP32 (Gateway) `10.77.0.1`.

---

## 2. Benötigte Hardware

### ESP32-S3-Board – auf den USB-Chip achten!

Der Linux-Kernel des THEA1200 erkennt nur bestimmte USB-Seriell-Chips.

| USB-Chip auf dem Board | Funktioniert am THEA1200? |
|---|---|
| **CH343** (CDC-ACM) | ✅ ja – empfohlen |
| FTDI (FT232 / FT231X) | ✅ laut Projekt ja |
| CP2102 / CP2104 | ❌ nein |
| CH340 | ❌ nein |
| nur nativer USB-Anschluss, ohne Wandler-Chip | ❌ derzeit nicht (im Projekt noch nicht umgesetzt) |

**Getestet und funktionierend:** Waveshare **ESP32-S3-DEV-KIT-N16R8** (WROOM-1-Modul, CH343 + CH334 auf der Platine). Die Variante **N8R8** ist baugleich bis auf den kleineren Flash-Speicher und sollte genauso funktionieren.

Nicht geeignet bzw. nicht empfohlen:
- **ESP32-S3-Nano** und ähnliche Mini-Boards: haben nur den nativen USB-Anschluss, keinen CH343.
- Varianten mit **WROOM-2-Modul** (z. B. „N32R16V“, 32 MB Flash): nutzen Octal-SPI-Flash und bräuchten eine angepasste Build-Konfiguration.

Bei günstigen „DevKitC-1“-Nachbauten unbedingt in der Artikelbeschreibung auf **CH343** achten – optisch gleiche Boards gibt es auch mit CP2102 oder CH340.

Ob das Board mit oder ohne aufgelötete Stiftleisten kommt, ist egal; die Pins werden nicht benutzt.

### Außerdem

- **USB-Kabel mit Datenleitungen** (kein reines Ladekabel), passend zum Board (meist USB-C auf USB-A).
- **2,4-GHz-WLAN** – der ESP32 kann kein 5 GHz.
- Ein **USB-Stick** für den Datenaustausch mit dem THEA1200.
- Ein PC zum Bauen der Firmware (hier beschrieben: Windows 10/11).

---

## 3. Firmware bauen und flashen (Windows + WSL)

Das Projekt stellt (Stand dieser Anleitung) **keine fertige Firmware** bereit; sie muss mit ESP-IDF gebaut werden. Die Build-Befehle sind für Linux gedacht. Unter Windows geht das am einfachsten mit **WSL** (Linux in Windows).

### 3.1 Virtualisierung aktivieren

WSL2 braucht die Hardware-Virtualisierung der CPU.

- Prüfen: Task-Manager → **Leistung → CPU** → „Virtualisierung: **Aktiviert**“?
- Falls deaktiviert: im BIOS/UEFI einschalten. Bei AMD heißt die Option meist **SVM Mode**, bei Intel **Intel Virtualization Technology / VT-x**.

### 3.2 WSL mit Ubuntu 24.04 installieren

> ⚠️ **Wichtig: Ubuntu 24.04 verwenden, nicht neuer.** Laut Projekt braucht der ESP-IDF-Installer **Python 3.9 bis 3.13**. Neuere Ubuntu-Versionen bringen ein zu neues Python mit.

In einer PowerShell **als Administrator**:

```powershell
wsl --install -d Ubuntu-24.04
```

Falls eine Fehlermeldung zur „VM-Plattform“ kommt:

```powershell
wsl.exe --install --no-distribution
```

… dann den PC neu starten und den ersten Befehl wiederholen. Beim ersten Start fragt Ubuntu nach einem Linux-Benutzernamen und Passwort.

Wichtig ist, später auch wirklich **diese** Ubuntu-Version zu öffnen:

```powershell
wsl -l -v                 # zeigt alle installierten Linux-Versionen
wsl -d Ubuntu-24.04       # startet gezielt Ubuntu 24.04
```

Im Ubuntu-Fenster kontrollieren: `python3 --version` sollte **3.12.x** zeigen.

> 💡 Die Befehle in Abschnitt 3.3 bis 4 gehören ins **Ubuntu-Fenster** (Eingabezeile `benutzer@rechner:~$`), nicht in die PowerShell (`PS C:\...>`). In der PowerShell funktionieren weder `~` noch `make` oder `.sh`-Skripte wie erwartet.

### 3.3 Werkzeuge, ESP-IDF und Projekt installieren (im Ubuntu-Fenster)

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

Am Ende von `install.sh` sollte „All done!“ stehen.

Danach einmal WSL neu starten, damit die `dialout`-Rechte greifen – in der PowerShell:

```powershell
wsl --shutdown
```

### 3.4 ESP32 an WSL durchreichen (usbipd)

WSL sieht USB-Geräte nicht von selbst. Dafür gibt es **usbipd-win**:

```powershell
winget install --exact dorssel.usbipd-win
```

Danach die PowerShell schließen und neu öffnen (als Administrator), ESP32 anstecken:

```powershell
usbipd list
```

Boards wie das Waveshare DEV-KIT erscheinen hier **zweimal**:

| Eintrag (Beispiel) | Was ist das? |
|---|---|
| `303a:1001` „USB JTAG/serial debug unit“ | nativer USB-Anschluss des ESP32 – **nicht** verwenden |
| `1a86:55d3` „USB-Enhanced-SERIAL CH343“ | der CH343 – **diesen** verwenden |

Mit der BUSID des **CH343** (ganz links in der Liste, z. B. `1-2`):

```powershell
usbipd bind --busid <BUSID>
usbipd attach --wsl --busid <BUSID>
```

Dabei muss ein Ubuntu-Fenster geöffnet sein. `bind` ist nur einmal nötig; `attach` muss nach jedem Neustart von Windows/WSL und nach jedem Abstecken wiederholt werden.

Im Ubuntu-Fenster prüfen:

```bash
ls /dev/ttyACM*
```

### 3.5 Bauen und flashen (im Ubuntu-Fenster)

```bash
. ~/esp/esp-idf/export.sh
cd ~/thea1200_esp_wifi
make set-target
make build
make flash PORT=/dev/ttyACM0
```

Erfolgreich, wenn am Ende mehrfach „Hash of data verified“ und „Hard resetting via RTS pin… Done“ steht. Die vielen `NOTE:`-Meldungen während des Builds sind nur Hinweise.

> 💡 In WSL ist der CH343 meist `/dev/ttyACM0`, weil nur dieser eine Anschluss an Ubuntu durchgereicht wird. `ttyACM1` spielt erst am THEA1200 eine Rolle (siehe [Schritt 5](#5-thea1200-serielle-schnittstelle-freischalten)).

---

## 4. WLAN-Zugangsdaten auf den ESP32 schreiben

```bash
cd ~/thea1200_esp_wifi
cp wifi_credentials.csv.example wifi_credentials.csv
cat wifi_credentials.csv      # Aufbau ansehen
nano wifi_credentials.csv     # bearbeiten
```

> ⚠️ **Stolperfalle:** Die Beispieldatei enthält Erklärzeilen mit `#` davor. Nicht einfach die Raute vor einer **Erklärzeile** löschen – sonst landet deren Text im WLAN-Namen. Die Datenzeile muss **direkt mit dem WLAN-Namen beginnen**, im Format, das die Beispielzeile vorgibt.

In nano: speichern mit **Strg+O**, Enter, beenden mit **Strg+X**.

```bash
make provision PORT=/dev/ttyACM0
```

Kontrolle: In der letzten Zeile muss exakt `Provisioned SSID '<dein WLAN-Name>'` stehen – ohne zusätzlichen Text.

Optionaler Test, ob der PPP-Server antwortet:

```bash
make probe PORT=/dev/ttyACM0
```

Erwartet: `PASS: ESP32 PPP server responded with PPP/LCP frames.`

Danach ist am PC nichts mehr zu tun. Den ESP32 an einen USB-Port des THEA1200 stecken.

---

## 5. THEA1200: serielle Schnittstelle freischalten

Der THEA1200 hat im Systemmanager keine Einstellung für die serielle Schnittstelle. Die Weiterleitung wird in der Amiberry-Konfigurationsdatei eingetragen.

Im getesteten Aufbau lagen die Workbench-Festplatten und die Konfiguration auf dem USB-Stick:

```
thea1200_system.uae   ← Amiberry-Konfiguration
thea1200_system.vhd   ← Laufwerk "System"
thea1200_work.vhd     ← Laufwerk "Work"
```

> ⚠️ **Vorher:** THEA1200 ausschalten, Stick an den PC, **Sicherungskopie dieser drei Dateien** anlegen. Die `.vhd`-Dateien niemals löschen, verschieben oder umbenennen.

`thea1200_system.uae` mit einem Texteditor öffnen und **ans Ende** anfügen:

```ini
serial_port=/dev/ttyACM1
serial_hardware_ctsrts=false
serial_translate=false
```

Jede Einstellung in einer eigenen Zeile, ohne Leerzeichen um das `=`. Als UTF-8 speichern.

### ⭐ Wichtig: `ttyACM1` statt `ttyACM0`

Die Projektdokumentation nennt `/dev/ttyACM0`. **Bei Boards mit zwei USB-Funktionen** (wie dem Waveshare ESP32-S3-DEV-KIT mit CH343 + CH334-Hub) meldet sich unter Linux zusätzlich der native USB-JTAG-Anschluss des ESP32 – ebenfalls als `ttyACM`. Dieser wird zuerst erkannt und belegt `ttyACM0`; der CH343, über den PPP läuft, wird dann **`ttyACM1`**.

Symptom bei falschem Port: MiamiDX hängt bei „Configuring PPP level LCP“ und meldet danach „unable to configure the link level protocol“.

**Faustregel:** Zuerst `ttyACM1` probieren; funktioniert es nicht, `ttyACM0`.

Stick in den **ausgeschalteten** THEA1200 stecken und einschalten.

---

## 6. Software für die Workbench besorgen

Alles kostenlos im [Aminet](https://aminet.net). Die Dateien **ungeöffnet** (als `.lha`) ins Hauptverzeichnis des USB-Sticks kopieren:

| Datei | Wozu | Download |
|---|---|---|
| `lha.run` | Entpacker für den Amiga (LhA 2.15, selbstentpackend) | https://aminet.net/util/arc/lha.run |
| `mui38usr.lha` | MUI 3.8 – Oberfläche, die MiamiDX braucht | https://aminet.net/util/libs/mui38usr.lha |
| `MiamiDx10cmain.lha` | MiamiDX Hauptarchiv (**ohne** Bindestrich im Namen!) | https://aminet.net/comm/tcp/MiamiDx10cmain.lha |
| `MiamiDx10c-MUI.lha` | MUI-Oberfläche für MiamiDX | https://aminet.net/comm/tcp/MiamiDx10c-MUI.lha |

Falls ein Aminet-Link nicht direkt lädt: Auf den Aminet-Paketseiten ist der Download die unscheinbare Zeile **„Download: …lha“** im Infokasten oben. Alternativ einen Spiegelserver verwenden, z. B. `https://ftp.fau.de/aminet/` + gleicher Pfad.

> ⚠️ **Nicht unter Windows (z. B. mit 7-Zip) entpacken!** Im Test liefen die Amiga-Installer mit unter Windows entpackten Dateien nicht durch (Fehler `COPYLIB: Kann Datei nicht öffnen`). Auf dem Amiga mit LhA entpackt, funktionierte alles.

> 💡 Den Stick mit den `.vhd`-Dateien nur bei **ausgeschaltetem** THEA1200 einstecken oder abziehen – System und Work laufen davon.

---

## 7. Auf dem Amiga entpacken und installieren

THEA1200 in die Workbench starten, **System → Shell** öffnen. Das Laufwerk des Sticks findet man mit:

```
info
```

Im Folgenden steht `STICK:` für den Gerätenamen des Sticks aus der `info`-Liste (z. B. `DH2:`). Gerätenamen haben den Vorteil, dass keine Anführungszeichen nötig sind (Volume-Namen wie „USB Fixed“ enthalten Leerzeichen).

### 7.1 LhA installieren

```
cd RAM:
copy STICK:lha.run RAM:
protect lha.run +e
lha.run
copy lha_68020 C:lha
protect C:lha +e
```

### 7.2 MUI installieren

```
lha x STICK:mui38usr.lha RAM:MUI38/
```

Auf der Workbench **Ram Disk → MUI38 → MUI → Install-MUI** starten, „Geübter Benutzer“ wählen.

> ⚠️ Beim Zielort **`Work:`** auswählen (ggf. über „Laufwerke anz.“), **nicht** den USB-Stick.

Danach **richtig neu starten** (Strg + linke Amiga + rechte Amiga) – erst dann ist MUI aktiv. Kontrolle in der Shell:

```
version muimaster.library
```

### 7.3 MiamiDX installieren

Beide Archive **in denselben Ordner** entpacken (so vorgesehen):

```
lha x STICK:MiamiDx10cmain.lha RAM:Miami/
lha x STICK:MiamiDx10c-MUI.lha RAM:Miami/
```

**Ram Disk → Miami → MiamiDx10_Install → Install** starten:
- Symbole: **standard**
- Oberfläche: **MUI**
- Zielort: **Work:** (nicht Ram Disk, nicht USB-Stick)

Danach neu starten. MiamiDX liegt anschließend in `Work:`.

> Hinweis: Ohne Registrierung läuft MiamiDX als „Evaluation Version“.

---

## 8. MiamiDX einrichten

`Work:MiamiDx` starten. In MiamiDX hängen drei Dinge zusammen: ein **Hardware**-Profil, ein **Dialer**-Profil und das **Interface**, das beide verwendet. Die Namen der Profile sind frei wählbar.

### 8.1 Hardware → New → Serial

| Feld | Wert |
|---|---|
| Name | z. B. `ESP32` |
| Type | serial device driver |
| Driver | `serial.device` (MiamiDX ergänzt `DEVS:` selbst) |
| Unit | `0` |
| Speed | **115200** |
| Flow control | **Xon/Xoff** (Pflicht laut Projekt) |
| MTU | `1500` |
| Use CD | **aus** (der ESP32 liefert kein Carrier-Detect) |
| EOF mode | auto |
| Serial mode | 8N1 |

> Achtung: Wenn das Feld **Driver** leer bleibt, meldet MiamiDX später „unable to open device '' unit 0“.

### 8.2 Dialer → New

| Feld | Wert |
|---|---|
| Name | z. B. `Nullmodem` |
| Dial script | **komplett leeren** (erste Zeile anklicken → Del, bis leer) |
| Phone numbers | leer |
| Login ID / Password | leer |

### 8.3 Interfaces → New

- Interface type: **PPP dial-out**, Interface: **Internet**
- Hardware: das eben angelegte Profil
- Dialer: das eben angelegte Profil
- **IP type: dynamic**
- **Gateway type: dynamic**

### 8.4 DNS-Server eintragen

**Database** → Umschalter oben auf **DNS servers** stellen → **Add** → `1.1.1.1`, nochmals **Add** → `1.0.0.1`.

### 8.5 Speichern!

> ⚠️ MiamiDX speichert **nicht automatisch**. Rechte Maustaste → Menü **Project → Save**. Ohne Speichern sind alle Einstellungen nach dem nächsten Neustart weg.

---

## 9. Verbindung testen

In MiamiDX **Interfaces → Online** klicken. Öffnet sich das Wähl-Fenster („Miami dial window“), dort **Online (F2)** drücken – das überspringt das Wählen.

Der Status in der Interface-Liste sollte auf **online** wechseln.

In der Shell testen (Abbruch mit **Strg+C**):

```
Work:MiamiPing 10.77.0.1     ; ESP32 erreichbar?
Work:MiamiPing 1.1.1.1       ; Internet erreichbar?
Work:MiamiPing aminet.net    ; Namensauflösung (DNS) ok?
```

Im Test: 0 % Paketverlust, Antwortzeiten um 50 ms.

---

## 10. Fehlersuche

| Problem | Ursache / Lösung |
|---|---|
| PowerShell: `install.sh`, `make` oder `~` funktionieren nicht | Befehle gehören ins **Ubuntu-Fenster**, nicht in die PowerShell. |
| `wsl --install` meldet fehlende Virtualisierung | `wsl.exe --install --no-distribution`, Neustart; ggf. SVM/VT-x im BIOS aktivieren. |
| ESP-IDF-Installer meckert über Python | Ubuntu-Version zu neu → Ubuntu **24.04** verwenden (`wsl -d Ubuntu-24.04`). |
| `usbipd` nicht gefunden | `winget install --exact dorssel.usbipd-win`, danach PowerShell neu öffnen. |
| `usbipd attach`: „no WSL 2 distribution running“ | Vorher ein Ubuntu-Fenster öffnen und offen lassen. |
| Kein `/dev/ttyACM*` in Ubuntu | `usbipd attach` wiederholen; Datenkabel prüfen. |
| `Provisioned SSID` enthält fremden Text | Erklärtext aus der CSV gelöscht statt nur Werte eingetragen – Datei korrigieren, erneut `make provision`. |
| Amiga-Installer: `COPYLIB: Kann Datei nicht öffnen` | Archiv auf dem Amiga mit LhA entpacken statt unter Windows; Ziel `Work:` statt USB-Stick. |
| MiamiDX-Installer: „You need to install MUI 3.8 …“ | MUI nicht (vollständig) installiert oder kein Neustart danach. Prüfen mit `version muimaster.library`. |
| MiamiDX: „No dialer definition exists yet“ | Erst unter **Dialer** ein Profil anlegen, dann das Interface. |
| MiamiDX: „unable to open device '' unit 0“ | Im Hardware-Profil fehlt `serial.device` im Feld Driver. |
| MiamiDX hängt bei „Configuring PPP level LCP“ → „unable to configure the link level protocol“ | Daten kommen nicht beim ESP32 an. `serial_port` in der `.uae` prüfen – **`ttyACM1` / `ttyACM0` tauschen** (siehe Schritt 5). Läuft noch ein anderes Programm, das die serielle Schnittstelle belegt (z. B. ein Terminalprogramm)? Dann neu starten. |
| MiamiDX-Einstellungen nach Neustart weg | Nicht gespeichert → **Project → Save**. |
| Bildschirm nach Start eines Programms schwarz | **Linke Amiga + N** holt die Workbench nach vorne; **Linke Amiga + M** blättert durch die Bildschirme. |

---

## 11. Tipps zur Bedienung

- **Tastatur:** Die Workbench nutzt anfangs ggf. das US-Layout. Dann gilt: `:` = Umschalt + Ö, `"` = Umschalt + Ä, `/` = Taste rechts neben dem Punkt, `-` = ß-Taste, **Y und Z vertauscht**. Umstellen über **Prefs → Input**.
- **Neustart:** Strg + linke Amiga + rechte Amiga. Vorher Programme schließen und ein paar Sekunden warten.
- **Ram Disk** wird bei jedem Neustart geleert – nichts Dauerhaftes dort installieren.
- **Workbench zeigt nur Dateien mit Symbol (.info).** Alles anzeigen: Fenster → Anzeigen → Alle Dateien.
- **Browser:** Klassische Amiga-Browser (z. B. AWeb, IBrowse) kommen mit modernen, HTTPS- und JavaScript-lastigen Webseiten kaum zurecht. Gut nutzbar sind einfache Seiten, Aminet, FTP, IRC und Mailboxen.

---

## 12. Extras: Browser, E-Mail, PNG-Bilder, Uhrzeit und Musik

Optional – wenn die Verbindung steht. Alles hier wurde auf dem THEA1200 (Workbench 3.1, 68020 **ohne FPU**) getestet. Archive wie in Schritt 6 ungeöffnet auf den Stick legen und auf dem Amiga mit LhA entpacken.

### 12.1 Zuerst: mehr Speicher geben

Die THEA1200-Workbench startet mit wenig Speicher. Mit AmiSSL und YAM reicht das nicht: Programme stürzen ab (z. B. Guru `80000008`) oder Verbindungen brechen mit leeren Antworten ab.

Der Speicher wird **im THEA-Menü** eingestellt, nicht in der `.uae`-Datei (Einträge wie `fastmem_size` werden ignoriert): **HOME-Taste 2 Sekunden halten** → Workbench-Einstellungen → Regler **Speicher** auf das Maximum (40 MB = 8 MB Chip + 32 MB Fast). Prüfen in der Shell mit `avail`.

### 12.2 HTTPS: AmiSSL

| Datei | Wozu |
|---|---|
| `AmiSSL-v5-OS3.lha` | AmiSSL 5 – braucht u. a. AWeb (Aminet `util/libs/`) |
| `AmiSSL-v6-OS3.lha` | AmiSSL 6 – braucht der aktuelle YAM (Aminet `util/libs/`) |

Beide mit ihrem Installer nach `Work:AmiSSL` installieren, **zuerst v5, dann v6**. Sie vertragen sich nebeneinander. Danach neu starten.

### 12.3 Browser: AWeb

- `ClassAct2Demo.lha` (Aminet `dev/gui/`) – Oberflächen-Klassen, die AWeb braucht. Installer starten, 68020-Version wählen.
- AWeb APL 3.5 (Aminet `comm/www/`) mit dem Installer nach `Work:` installieren.
- **Stürzt AWeb beim Start ab (Guru `8000000B`):** Die 68020-Version braucht eine FPU, die der THEA nicht hat (siehe 12.8). Aus `aweb_3_5_091.lha` die Datei `aweb.000` (68000-Version) nehmen und das Programm `AWeb` damit ersetzen. Das Original vorher umbenennen, z. B. in `AWeb.alt`.
- Fragt AWeb beim ersten HTTPS-Aufruf nach einem unbekannten Zertifikat, kann man es mit **Accept** annehmen.
- **Moderne Seiten über FrogFind öffnen:** Viele heutige Webseiten (viel JavaScript, nur HTTPS) kann AWeb nicht darstellen, manche bringen es sogar zum Absturz. [FrogFind](http://frogfind.com/) ist eine Suchmaschine für alte Computer: Sie läuft über einfaches HTTP und liefert gefundene Seiten in vereinfachter Form aus. Als Startseite eintragen unter **Einstellungen → Netzwerkeinstellungen → Optionen → Homepage**: `http://frogfind.com/`. Im Feld **Auto-Suche URL** darunter `http://frogfind.com/?q=%s` eintragen, dann sucht AWeb Begriffe aus der Adresszeile direkt über FrogFind. Mit **Speichern** bestätigen. Alternativ gibt es die deutsche Seite `http://frogfind.de/` (Suche: `http://frogfind.de/?q=%s`); sie sperrt bei bestimmten Suchbegriffen allerdings für eine Weile.

### 12.4 E-Mail: YAM

YAM 2.10 als Nightly-Build für AmigaOS 3 von [nightly.yam.ch](http://nightly.yam.ch/) laden (braucht AmiSSL 6.1 oder neuer). Den langen Dateinamen **am PC kürzen**, z. B. auf `YAM.lha` – die Workbench schneidet Namen ab etwa 30 Zeichen ab.

YAM braucht zusätzlich (alles Aminet): `codesets` und die MUI-Klassen `MCC_BetterString`, `MCC_NList`, `MCC_TextEditor` und `MCC_TheBar`. Aus jedem Archiv nur die AmigaOS-3-Dateien kopieren:

```
copy codesets/Libs/AmigaOS3/codesets.library LIBS:
copy codesets/Charsets LIBS:Charsets ALL QUIET
copy MCC_NList/Libs/MUI/AmigaOS3/#?.mc? MUI:Libs/mui/
```

(Die `copy`-Zeile für `MCC_NList` entsprechend für die anderen drei MCC-Pakete wiederholen.) Danach neu starten.

**YAM auf Deutsch:** Die deutsche Übersetzung liegt im Ordner `Catalogs/german`, die Workbench 3.1 sucht aber nach `deutsch`. Einmal kopieren, dann YAM neu starten:

```
makedir Work:YAM/Catalogs/deutsch
copy Work:YAM/Catalogs/german/YAM.catalog Work:YAM/Catalogs/deutsch/
```

Einzelne neuere Texte bleiben englisch, weil die Übersetzung etwas älter ist als der Nightly-Build.

**Konto einrichten** (Beispiel für einen Anbieter mit SSL-Ports):

| | Server | Port | Sicherheit |
|---|---|---|---|
| Empfang (POP3) | Mailserver des Anbieters | **995** | SSL/TLS |
| Versand (SMTP) | Mailserver des Anbieters | **465** | SSL/TLS, Authentifizierung an |

> 💡 **Passwort und US-Tastatur:** Mit dem US-Layout landen `y`/`z` und Sonderzeichen falsch im Passwortfeld – YAM meldet dann nur „Couldn't connect“. Am einfachsten ein Passwort **ohne y, z und Sonderzeichen** verwenden.

> 💡 **Zugangsdaten genau prüfen:** Die Angaben oben sind nur ein Beispiel. Vor dem ersten Abruf in den Hilfeseiten des eigenen Mailanbieters nachsehen und alles einzeln vergleichen: Servernamen für POP3 und SMTP, Ports, Verschlüsselung (SSL/TLS oder STARTTLS), Benutzername (oft die volle Mailadresse, manchmal ein eigener Kontoname) und Passwort. Manche Anbieter verlangen außerdem, dass POP3 in den Kontoeinstellungen erst freigeschaltet wird.

> 💡 **Fehler beim Befehl „USER“:** Meldet YAM, der Server habe auf `USER` falsch geantwortet, obwohl alles schon einmal funktioniert hat, sperrt der Server meist nur kurz – etwa nach einem abgebrochenen Abruf oder vielen Versuchen hintereinander. Dann 10–15 Minuten warten, statt mehrmals auf **Holen** zu klicken. Kommt der Fehler bei einer neuen Einrichtung, Benutzername, Passwort und Port prüfen (siehe oben) und sicherstellen, dass genug Speicher frei ist (12.1).

> 💡 **Fehlersuche bei YAM:** Es gibt eine Debug-Version (`YAM.debug`). Mit `setenv yamdebug net,stdout` und `YAM.debug >RAM:log.txt` landet ein genaues Protokoll der Verbindung in `RAM:log.txt`. Danach wieder löschen – die Datei ist über 40 MB groß.

### 12.5 PNG-Bilder: PNG-Datatype

Die Workbench 3.1 kann von sich aus kein PNG (YAM-Symbole fehlen dann). Andere PNG-Datatypes wie WarpPNG brauchen `picture.datatype` v43 und laufen hier nicht.

`PNG_dt.lha` (Aminet `util/dtype/`) entpacken und kopieren:

```
copy PNG_dt/Devs/DataTypes/PNG#? DEVS:DataTypes/
copy PNG_dt/Classes/DataTypes/png.datatype.020 SYS:Classes/DataTypes/png.datatype
AddDataTypes REFRESH
```

### 12.6 Uhrzeit automatisch stellen

Der THEA1200 vergisst beim Ausschalten die Uhrzeit (sie steht danach auf dem 1. Januar). Mails bekommen dann ein falsches Datum. Lösung: die Zeit bei jeder Verbindung aus dem Internet holen.

`sntp.lha` (Aminet `comm/net/`) entpacken, dann:

```
copy sntp/sntp C:
setenv TZONE CET-1
copy ENV:TZONE ENVARC:
```

`CET-1` ist die deutsche Winterzeit; im Sommer `CET-2`. Test (Miami online): `sntp pool.ntp.org`, dann `date`.

> ⚠️ **AveNTP** holt zwar die richtige Zeit, kann sie mit einer deutschen Workbench aber nicht setzen (Fehler `Bad args`), weil es den Befehl `date` mit englischen Monatsnamen aufruft.

Damit es automatisch läuft, eine Textdatei `S:ZeitSync` mit diesem Inhalt anlegen (z. B. mit `ed S:ZeitSync`):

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

und beim Start im Hintergrund aufrufen:

```
echo >>S:User-Startup "run >NIL: execute S:ZeitSync"
```

Das Skript versucht es alle 30 Sekunden, bis Miami online ist und der Zeitserver geantwortet hat. `failat 21` verhindert, dass das Skript abbricht, wenn `sntp` vor dem Start von Miami einen Fehler meldet (`Couldn't open bsdsocket.library`). Ob die Zeit gestellt wurde, erkennt das Skript am Wort „stratum“ in der Ausgabe. Ein Amiga-Forever-Update kann die User-Startup ersetzen – dann die `echo`-Zeile erneut eingeben.

### 12.7 Tipp: Befehle vom PC aus vorbereiten

Lange Befehlsfolgen am PC in eine Textdatei schreiben, auf den Stick kopieren und auf dem Amiga mit `execute STICK:datei.txt` ausführen. Das spart Tipparbeit und Tippfehler mit dem US-Layout. Wichtig: Die Datei braucht Unix-Zeilenenden (LF) – in einem Editor wie Notepad++ oder VS Code speichern, nicht im Windows-Editor.

**Eigene Abkürzungen:** Mit `echo >>S:Shell-Startup "alias name befehl []"` legt man Kurzbefehle an, die in jeder neuen Shell gelten (`alias` zeigt alle). Steht ein Name doppelt in der Datei, gilt die letzte Zeile. Beispiel für eine Notiz: `alias notiz ed Work:Notizen.txt`.

**Symbol für eine Textdatei:** Eine mit Ed angelegte Datei hat kein Symbol, und „fixieren“ legt bei Workbench 3.1 keins an. Einfach ein vorhandenes Projekt-Symbol kopieren (z. B. `copy Work:MiamiDx.guide.info Work:Notizen.txt.info`), dann unter **Piktogramm → Informationen** als Standardprogramm `C:Ed` eintragen. Mit **auslagern** liegt es dauerhaft auf der Workbench.

### 12.8 Musik: MP3 und Amiga-Module

**Ergebnis vorweg:** MP3 läuft flüssig, wenn die Dateien vorher am PC auf **22050 Hz** umgewandelt werden – in der Shell mit **MPEGA** sogar in Stereo. Mit 44,1 oder 48 kHz ist der THEA zu langsam. Video (MP4 & Co.) ist auf einem 68020 nicht machbar.

**Benötigte Pakete (Aminet):**

| Paket | Wozu |
|---|---|
| `mus/play/MPEGA35.lha` | MP3-Player für die Shell |
| `util/libs/mpega_library.lha` | MP3-Decoder, den alle Player brauchen |
| `mus/play/hippoplayer.lha` + `mus/play/hippoplayerupdate.lha` | Player mit Oberfläche; MP3 erst ab dem Update (2.67) |
| `driver/audio/ahiusr_4.18.lha` | AHI-Audiosystem (optional, siehe unten) |

**mpega.library:** Aus dem Archiv die Version **ohne FPU** nehmen und dabei umbenennen:

```
copy mpega_library/libs/mpega020.library LIBS:mpega.library
```

**MPEGA in der Shell:**

```
copy mpega/mpega C:
mpega -q 1 -p 10 -t 3000 STICK:lied.mp3
```

`-q 1` = mittlere Qualität, `-p 10` = höhere Priorität, `-t 3000` = 3 Sekunden Puffer, `-m` = Mono. Stoppen mit **Ctrl+C**. Bequemer mit Abkürzungen in der `S:Shell-Startup` (Leerzeichen vor `[]` nicht vergessen):

```
echo >>S:Shell-Startup "alias mp3 mpega -m -q 1 -p 10 -t 3000 []"
echo >>S:Shell-Startup "alias mp3st mpega -q 1 -p 10 -t 3000 []"
```

In jeder neuen Shell dann einfach `mp3st STICK:lied.mp3`.

**MP3s am PC vorbereiten** (z. B. mit Shotcut oder Audacity): **22050 Hz, 128 kbit/s, Stereo**. Die Abtastrate entscheidet, die Bitrate (128 oder 192) spielt kaum eine Rolle. Kurze Dateinamen ohne Umlaute.

**HippoPlayer:** Grundpaket entpacken, die Libraries aus `HippoSupport/Libs` nach `LIBS:` kopieren (die vorhandene `reqtools.library` nicht überschreiben), dann aus dem Update `HiP` über die alte Version, `HippoPlayer.group` nach `S:` und `playsid.library` nach `LIBS:` kopieren. MP3-Einstellungen unter **Pr → Play-2** (MPEGA quality, freq. div., Sample buffer). Für klassische Amiga-Module (MOD usw.) ist HippoPlayer ideal – die spielt der Soundchip direkt, ohne CPU-Last.

**Was nicht geklappt hat:**

| Versuch | Ergebnis | Grund / Ausweg |
|---|---|---|
| MP3 mit 48 kHz (oder 44,1 kHz) | Wiedergabe leiert wie eine zu langsame Schallplatte | CPU zu langsam. Am PC auf 22050 Hz umwandeln. |
| MPEGA mit `-q 2` (beste Qualität) | leiert | zu viel Rechenarbeit; `-q 1` nehmen |
| `mpega ?` für die Hilfe | „Unable to open MPEG Audio stream '?'“ | Hilfe zeigt `mpega` ohne Argumente |
| MPEGA ohne Library | „Can't find mpega.library“ | `mpega_library.lha` installieren (s. o.) |
| CPU-Geschwindigkeit / JIT im THEA-Menü erhöhen | keine Besserung | steht ab Werk schon auf Maximum, CPU JIT und FPU JIT sind an |
| HippoPlayer mit MP3 | läuft, knackt aber hörbar mehr als MPEGA in der Shell | Oberfläche kostet Rechenzeit; größerer Sample buffer und Priorität +1 helfen nur wenig |
| HippoPlayer über AHI (Paula 8 bit stereo++) | statt Knacken leichtes Rauschen | 8-Bit-Ausgabe; Master volume hochdrehen hilft etwas |
| **AmigaAMP 3** (`mus/play/AmigaAMP3-68k.lha`) | Absturz beim Start, Guru `8000000B` | braucht eine FPU – der THEA hat keine (s. u.) |
| AHI-Modus „Paula: DMA 8 bit stereo“ | keine Frequenz einstellbar | feste Rate; „8 bit stereo++“ mit 22050 Hz nehmen |

> ⚠️ **Der THEA1200 hat keine FPU.** Der Befehl `cpu` zeigt nur „68020“ – der Eintrag `fpu_model=68881` in der `.uae` wird ignoriert. Programme, die eine FPU brauchen, stürzen mit Guru `8000000B` ab (so AWeb in der 68020-Version und AmigaAMP 3). Deshalb immer die Versionen für **68000** oder **68020 ohne FPU** nehmen, bei Libraries z. B. `mpega020.library` statt `mpega020FPU.library`.

---

## Danksagung

Die eigentliche Arbeit – Firmware und Konzept – stammt von **DIYTechnologist**: [github.com/DIYTechnologist/thea1200_esp_wifi](https://github.com/DIYTechnologist/thea1200_esp_wifi). Diese Anleitung dokumentiert lediglich einen konkreten, erfolgreich getesteten Aufbau.

Software: MiamiDX (Holger Kruse / Nordic Global), MUI (Stefan Stuntz), LhA (Stefan Boberg u. a.), ESP-IDF (Espressif), usbipd-win (dorssel). Alle Rechte bei den jeweiligen Autoren.

## Lizenz

Diese Anleitung steht unter der [MIT-Lizenz](LICENSE).

<!-- page:skip-start -->
---

**Webseite aktualisieren:** Die Seite `index.html` wird aus `README.md` und `README.en.md` erzeugt. Nach Änderungen an einer README: `python3 tools/build_page.py` ausführen (Prüfen: `python3 tools/build_page.py --check`).
<!-- page:skip-end -->
