<!-- =============================================================================
URTC-VISION-TOOL
Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
GPL-3.0-or-later - see LICENSE
============================================================================= -->

<p align="center">
  <img src="/images/URTC_VISION_TOOL_BANNER.svg" alt="URTC Visión Tool Logo" width="100%">
</p>

# 👁️ URTC-VISION-TOOL

<p align="center"><a href="README.md">🇺🇸 English</a> | <a href="README_spa.md">🇪🇸 Español</a> | <a href="README_fra.md">🇫🇷 Français</a> | <a href="README_ita.md">🇮🇹 Italiano</a> | 🇩🇪 <b>Deutsch</b> | <a href="README_zho.md">🇨🇳 简体中文</a> | <a href="README_jpn.md">🇯🇵 日本語</a> | <a href="README_por.md">🇵🇹 Português</a></p>

### 🔬 Integrierter Werkzeugkopf mit Thermal- und RGB-Wahrnehmung

<p align="center">
  <img src="https://img.shields.io/badge/License-GPL%203.0-blue.svg" alt="GPL 3.0">
  <img src="https://img.shields.io/badge/Sensors-Thermal%20%2B%20RGB-orange.svg" alt="Sensors">
  <img src="https://img.shields.io/badge/Platform-URTC%20%2F%20CAN-blue.svg" alt="Platform">
  <img src="https://img.shields.io/badge/Stack-C%20%2F%20Python-3776AB.svg" alt="C/Python">
</p>

---

**Ehrlicher Zwischenstand: Was heute wirklich funktioniert:** das firmwareseitige Sensorprotokoll (`sensor_frame.c`, `sensor_reading.c`, `rate_limiter.c`, `sensor_freshness.c`, `sensor_diagnostics.c`, `vision_sensor_link.c`) ist echtes, reines C, abgesichert durch 217 bestandene `TEST_ASSERT`-Prüfungen (`tests/test_*.c`, mit dem C-Compiler des Hosts kompiliert und ausgeführt), und die CI dieses Repositorys führt sie wirklich aus: der Firmware-Schritt von `.github/workflows/ci.yml` ruft `build_firmware.sh` auf, dessen Schritt 2 immer `tests/` kompiliert und ausführt, bevor der Build für den STM32 beginnt. Das hostseitige Paket `vision_companion` (`alignment.py`, `cli.py`) ist ebenfalls echt und durch 294 bestandene pytest-Fälle abgesichert, und die CI führt auch diese Suite aus (ein eigener Schritt installiert `src/vision_companion/requirements.txt` und führt dort `pytest tests/` aus), sodass eine Regression in einer der beiden Hälften den Build scheitern lässt. Wie die Einleitung des READMEs schon sagt: Für diese Platine gibt es noch keine Leiterplatte und keinen Schaltplan, daher hat nichts hiervon je einen echten MLX9064x-Sensor oder eine RGB-Kamera gelesen oder einen echten CAN-Transceiver angesteuert - `main.c` und `startup_stm32_minimal.c` belegen nur, dass Cross-Kompilieren und Linken für Cortex-M4F mit einem vorläufigen Linker-Skript gelingen. Den genauen Stand zeigt `CHANGELOG.md`.

---

> **Stand von Sicherheit (Safety) und Security:** Dieses Ökosystem ist kein zertifiziertes Sicherheitssystem, und es existiert noch keine bestückte URTC-Platine. Der Haupt-Bootloader prüft Firmware-Images mit CRC32 und einem Ed25519-Eintrag gegen eine Tabelle öffentlicher Schlüssel und speichert kein Geheimnis; offizielle Releases sind mit dem Image-Signaturschlüssel der Releases signiert, Bench-Builds vertrauen dagegen einem öffentlichen Entwicklungsschlüssel (`signing_key_kind: dev`), sodass jeder ein von einem Bench-Bootloader akzeptiertes Image erzeugen kann; an eine echte Platine wurde noch nichts gesendet. Lesen Sie die [Sicherheitsbasis](https://github.com/JuanenRac/URTC-DOCS/blob/main/docs/SECURITY_BASELINE.md) und das [Bedrohungsmodell](https://github.com/JuanenRac/URTC-DOCS/blob/main/docs/THREAT_MODEL.md), bevor Sie sich bei der Sicherheit einer Person auf eine Aussage in diesem Repository verlassen.

## 📋 Auf einen Blick

| | |
|---|---|
| Version | `0.2.6` |
| Reifegrad | Funktionsfähig |
| Tests | 294 (`pytest`) |
| Technik | C / STM32 / Python vision companion |
| Ziel | Eine Mikrocontroller-Platine (die Firmware); wird auf einem PC gebaut |
| Auf echter Hardware | Noch nicht: für diese Version ist kein Lauf auf echter Hardware vermerkt |

**Weiter zu:** [Überblick](#-überblick) · [Architektur](#-architektur) · [Funktionen](#-funktionen) · [Sicherheit](#-sicherheit-und-schutz) · [Schnittstellen](#-schnittstellen) · [Schnellstart](#-schnellstart) · [Tests](#-tests) · [Struktur](#-struktur-des-repositorys) · [Verwandte](#-verwandte-projekte)

<!-- urtc-section:status_vision_tool -->
## 🚦 Projektstatus

🟢 fertig und überprüft · 🟡 funktioniert, mit bekannten Grenzen · 🟠 halb fertig oder nicht überprüft · 🔴 nicht gemacht oder funktioniert nicht. Nichts ist grün, wenn es nie auf echter Hardware lief.

| Teil | Status | Was das Repository belegen kann |
| --- | :---: | --- |
| Software | 🟡 | Läuft am PC und gegen den Simulator; nie an einer echten Platine ausgeführt. |
| Tests | 🟢 | Die Testsuite besteht bei jedem Push in der CI. |
| Echte Hardware | 🟠 | Noch kein Lauf an einer echten Platine: der Bankversuch steht noch aus. |
| Schnittstelle und Protokolle | 🟡 | Die angebotenen Routen oder Nachrichten sind dokumentiert und mit einem Client getestet; noch nicht jeder Client hat sie benutzt |
| Dokumentation | 🟡 | README in acht Sprachen und Referenzdokumente; die Übersetzungen wurden nicht von Muttersprachlern geprüft. |

<!-- /urtc-section:status_vision_tool -->

## 🎯 Überblick

**URTC-VISION-TOOL** ist ein spezialisierter Roboter-Werkzeugkopf, der visuelle und thermische Wahrnehmung in einem einzigen URTC-kompatiblen Effektor vereint. Er ist für die fortgeschrittene Qualitätssicherung, die thermische PCB-Inspektion und die hochpräzise Ausrichtung beim Pick-and-Place gedacht.

Ausgestattet mit einer RGB-Global-Shutter-Kamera und einem Thermosensor der MLX9064x-Familie liefert er dem KI-Bildverarbeitungsknoten Daten zweierlei Art und ermöglicht es, nicht nur die Anwesenheit eines Bauteils, sondern auch dessen Betriebstemperatur oder die Wärmeabfuhr einer Lötstelle zu erkennen.

Für diese Platine existiert noch keine PCB/kein Schaltplan (siehe `hardware/`), also kann nichts davon echte Thermal- oder RGB-Sensoren ansteuern - aber die Firmware-Toolchain und die hostseitige Bildverarbeitungskette (synthetische Frame-Erzeugung, Falschfarben-Rendering, RGB->Thermal-ROI-Ausrichtung und Auswertung der Temperaturstatistik, alles mit pytest abgedeckt) sind real und funktionieren heute.

### Hauptmerkmale:
* 🔬 **Bimodale Wahrnehmung** — synchronisierte Thermal- und RGB-Bildaufnahme. *(die Verarbeitungskette, die beide Frames speist, ist real, siehe unten; die echte synchronisierte Erfassung benötigt die PCB und die Sensoren.)*
* 🌡️ **Hochpräzise Thermik** — integrierte Unterstützung für MLX90640/41/42-Sensoren. *(das Falschfarben-Rendering und die Statistik je Region sind real, siehe unten; einen echten MLX9064x über I2C auszulesen benötigt die PCB.)*
* 🎯 **Eye-in-Hand-Ausrichtung** — submillimetergenaues PnP und AOI (automatische optische Inspektion). *(die Koordinatenzuordnung der RGB->Thermal-ROI und die Temperaturstatistik sind real und getestet, siehe `vision_companion/alignment.py` unten; submillimetergenaue Präzision benötigt eine echte, kalibrierte Kamera.)*
* 📡 **URTC-Integration** — entschieden: Dieser Kopf ist ein URTC-Werkzeugkopf und nutzt das Werkzeug für thermische Inspektion von URTC (Werkzeugprofil 22, MLX90640/90641/90642) mit seinen CAN-Nachrichten `0x250`-`0x255` (Auslöser, Status, Roh- und kalibrierte Pixelblöcke, dokumentiert in `docs/CANBUS.TXT` von URTC) statt eines zweiten Protokolls. Die Hostseite dieses Austauschs ist real und ohne Hardware getestet (`urtc_thermal.py`, mit einem simulierten Kopf); die Firmware des Kopfes, ein CAN-Transceiver und eine bestückte Platine gibt es noch nicht, daher lief nichts davon auf einem Bus. *(Das sensorseitige Frame-Protokoll dieses Repositorys, siehe unten, ist ein eigener, auf dem Host getesteter Baustein; es transportiert nicht das Wärmebild.)*
* 🔒 **Bereichsprüfungen des Sensorprotokolls** — versionierte Frames mit CRC8-Prüfsumme, Prüfung des Messbereichs, Ratenbegrenzung, Aktualitätsprüfung der Frames (Sequenz und Zeitstempel) und eigene Diagnosezähler für Fehler, Latenz und Bus-Resets. Frame-Version 2: Jeder Mehrbytewert (Zeitstempel und Wärmemesswert) ist Big-Endian wie beim Bus, und ein Frame der Version 1 wird abgelehnt. *(als reines C implementiert und nur auf einem PC getestet; nie auf einer Platine oder mit einem echten Sensor ausgeführt und keine Sicherheitsfunktion)*
* ✅ **Cortex-M4F-Firmware-Toolchain** — ein echtes Bare-Metal-Image, das mit `arm-none-eabi-gcc` wirklich kompiliert und gelinkt wird, dieselbe Toolchain wie die der Schwester-Repositories URTC und URTC-SMART-RACK. *(implementiert, siehe „Build und Veröffentlichung“ unten)*
* ✅ **Verarbeitungskette `vision_companion`** — ein echtes, funktionierendes Python-Paket: synthetische Thermal- und RGB-Frames, thermisches Falschfarben-Rendering, RGB->Thermal-ROI-Ausrichtung, Auswertung der Temperaturstatistik und Statistikbericht, alles abgedeckt durch 294 echte pytest-Fälle, und es läuft durchgängig ohne angeschlossene Hardware. *(implementiert, siehe „Vision-Companion“ unten)*

## 🧩 Rolle in URTC

URTC-VISION-TOOL ist ein Werkzeugkopf, der eine RGB-Kamera und einen thermischen MLX9064x-Sensor vereint, für die Qualitätsprüfung, die thermische Prüfung von Leiterplatten und die Ausrichtung eines Bestückkopfes. Er ist ein URTC-Werkzeugkopf: Er nutzt das Werkzeug für thermische Inspektion von URTC und dessen CAN-Nachrichten `0x250` bis `0x255` statt eines zweiten Protokolls und liefert dem Bildverarbeitungsknoten (Hailo-8) und der HYDRA-UMC-Steuerung Daten zweierlei Art, sodass ein Bauteil nicht nur nach seiner Anwesenheit, sondern auch nach seiner Temperatur beurteilt werden kann. Real ist heute das Sensorprotokoll der Firmware und der hostseitige Vision-Companion, beide auf einem Computer getestet; eine Platine gibt es noch nicht. Er ist ein ergänzendes Werkzeug, kein Kind von URTC.

## 🏛️ Architektur

<p align="center">
  <img src="images/architecture.svg" alt="Architektur von URTC-VISION-TOOL: wer es nutzt, was es enthält und wovon es abhängt" width="100%">
</p>

Wie die Teile dieses Repositorys zusammenpassen: wer es nutzt, was es enthält und wovon es abhängt. Das Bild wird aus `docs/architecture.json` gezeichnet und gegen den Code geprüft.

<details>
<summary>Textversion des Diagramms (Mermaid)</summary>

```mermaid
flowchart LR
    TOOL["URTC-VISION-TOOL"] --> RGB["RGB-Kamera (USB 3.0)"]
    TOOL --> THRM["Thermosensor (CAN / I2C)"]
    RGB --> VISION["VISION-NODE (Hailo-8)"]
    THRM --> CORE["HYDRA-UMC-Kern (STM32)"]
    VISION --> SYNC["Multimodale Fusion"]
    CORE --> SYNC
    SYNC --> DASH["Studio-Dashboard"]
```

</details>

### Architektur und Designentscheidungen

* **Warum dieses Projekt zwei unabhängige Versionslinien hat.** `src/firmware_common.h` (die STM32-seitige Firmware) und `src/vision_companion/vision_companion/__init__.py` (ein separates hostseitiges Python-Paket) werden unabhängig versioniert: Sie laufen auf unterschiedlicher Hardware (MCU gegenüber Host-CM5 oder PC) und werden nach unterschiedlichen Zeitplänen ausgeliefert.
* **Warum es kein Kind von URTC ist.** Es ist derselbe Grund wie im README von URTC-SMART-RACK: ein ergänzendes Werkzeug, das die Firmware-Konventionen von URTC teilt, ohne Teil seiner Integrationshierarchie zu sein.
* **Warum überhaupt ein hostseitiges Companion-Paket.** Die doppelte thermische und RGB-Erfassung benötigt echte Bildverarbeitung (numpy und Pillow), die auf dem STM32 selbst keinen Platz hat - das Companion-Paket ist der Ort, an dem das tatsächlich geschieht. Es hat keinen eigenen Buszugang, spricht aber die Nachrichten der thermischen Inspektion von URTC (`urtc_thermal.py`): Es erstellt die Anfragen, setzt die 16-Pixel-Blöcke wieder zu einem Bild zusammen und gibt die Nachrichten an das weiter, was den Bus befördert.
* **Warum `alignment.py` ein gemeinsames Sichtfeld annimmt statt einer echten Homografie.** Beide Sensoren sitzen auf demselben starren Werkzeugkopf, daher ist eine achsenweise lineare Neuskalierung zwischen Pixelkoordinaten im RGB-Raum und im Thermal-Raum eine vernünftige Näherung für Version 0 - eine echte pixelgenaue Kalibrierung (Schachbrett, Objektivverzerrung) benötigt echte Kameras, mit denen kalibriert werden kann, und die gibt es noch nicht.
* **Wie sich das ins restliche Ökosystem einfügt.** Es ist ein URTC-Werkzeugkopf (es nutzt das Werkzeug für thermische Inspektion von URTC und dessen CAN-Nachrichten, siehe oben) und bildet ein natürliches Paar mit HYDRA-UMC-DETECTION-HEF für dieselbe visuelle Erkennungsrolle, die auch URTC-SMART-RACK erfüllt.
* **Warum das Sensor-Frame-Protokoll ein eigenes Zeitstempelfeld trägt.** Ein echter sensorseitiger Zeitstempel in Millisekunden lässt einen Aufrufer wissen, *wann* eine Messung tatsächlich vorgenommen wurde, unabhängig davon, wann die MCU dazu kommt, den Frame auszuwerten - ein echter Wert für Verlauf und Diagnose, den die bloße Annahme „gerade eben angekommen“ verlieren würde.
* **Warum Diagnosezähler (`sensor_diagnostics.c`) niemals selbst eine Annahme- oder Ablehnungsentscheidung treffen.** Nur `sensor_frame.c` (Frames), `sensor_reading.c` (Bereich) und `rate_limiter.c` (Ratenbegrenzung) entscheiden, ob einem Frame vertraut wird - die Diagnose zeichnet nur auf, was sie entschieden haben. Diese Grenze strikt einzuhalten bedeutet, dass ein Fehler in der Diagnose niemals versehentlich schlechte Daten durchlassen kann; die Diagnosenotizen nennen das „Diagnose von der Steuerausgabe trennen“.

## ✨ Funktionen

**Thermische Inspektion nach Region, Serienexport, Sensordrift und Rack-Prüfung (nur auf dem Host getestet):** `inspect` beurteilt jedes Bauteil eines Plans nach der Temperaturregel seiner Art und kann Minimum, Maximum und Mittelwert jeder Region als Messwerte für den HYDRA-UMC-Datalake exportieren, als JSON-Zeilen oder als OPC-UA-Knotenwerte; `drift-check` vergleicht Bilder einer Referenzszene mit einer Basislinie (tote Pixel, Offset-Drift) und kann eine Kalibrierdatei schreiben; `rack-check` beurteilt die Spitzen des Werkzeug-Racks anhand eines Wärmebildes. `rack-watch` verfolgt die Spitzen, während das Rack aufheizt, und zeigt, wann jedes Fach sein Ziel erreicht hat und ob das Werkzeug gewechselt werden darf; `rack-simulate` schreibt die Bilder eines simulierten Racks (gesund oder mit einem Fehler), um es ohne Kamera auszuprobieren; die Rack-Befehle geben ihre Texte in acht Sprachen aus (`--lang`). Siehe [die CLI-Referenz](docs/CLI_REFERENCE.md). Nur mit synthetischen Bildern ausgeführt; weder Kamera noch Platine wurden benutzt.

**Thermische Aufnahme über einen seriellen CAN-Adapter (neu, nur gegen einen simulierten Adapter und Kopf getestet):** `capture --port PORT` liest ein kalibriertes Bild von einem URTC-Kopf mit dem Werkzeug für thermische Inspektion durch einen SLCAN-Adapter (eine serielle Schnittstelle oder eine pyserial-URL) mit dem Austausch von `0x250` bis `0x255` und speichert es als `.npy` und Falschfarben-PNG, bereit für `inspect`, `drift-check` und `rack-check`. Ein Kopf, der einen Fehler meldet, nie bereit wird oder einen Block unbeantwortet lässt, beendet den Befehl mit einer klaren Meldung (Exit-Code 1); ein Port, der sich nicht öffnen lässt, beendet ihn mit Code 2. Mit einem echten Adapter, Bus oder Kopf wurde es nicht ausgeführt.

## 🔒 Sicherheit und Schutz

| Bedrohung | Abwehr |
|---|---|
| Ein beschädigter oder alter Frame vom Sensor | Ein Frame mit Version und CRC-8 (`sensor_frame.c`); in Version 2 ist jeder Mehrbytewert, auch Zeitstempel und Wärmemesswert, Big-Endian wie der Bus, und ein Frame der Version 1 wird abgelehnt |
| Ein Messwert, den der Sensor nicht haben kann | `sensor_reading.c` dekodiert den Wärmemesswert und lehnt ab, was außerhalb des Bereichs liegt |
| Eine Flut von Frames | `rate_limiter.c` hält Frames mit einem Mindestabstand zurück |
| Ein wiederholter Frame oder ein hängender Sensor | `sensor_freshness.c` prüft die Sequenz und den eigenen Zeitstempel des Sensors |
| Ein Fehler in den Zählern, der schlechte Daten durchlässt | `sensor_diagnostics.c` zeichnet nur auf, was die anderen Module entschieden haben (Fehler, Latenz, Bus-Resets); es nimmt nie einen Frame an oder lehnt ihn ab |

All das ist reines C, auf einem Computer getestet; es lief nie auf einer Platine oder mit einem echten Sensor und ist keine Sicherheitsfunktion.

## 🔌 Schnittstellen

* **Die Nachrichten der thermischen Inspektion von URTC** (`0x250` bis `0x255`: Auslöser, Status, rohe und kalibrierte Pixelblöcke, dokumentiert in `docs/CANBUS.TXT` von URTC): Die Host-Seite dieses Austauschs ist `urtc_thermal.py`, ohne Hardware gegen einen simulierten Kopf getestet. `capture --port PORT` führt ihn über einen SLCAN-Adapter aus (ein serieller Port oder eine pyserial-URL) und speichert das Bild als `.npy` und als Falschfarben-PNG; ein Kopf, der einen Fehler meldet, nie bereit wird oder einen Block unbeantwortet lässt, beendet den Befehl mit Exit-Code 1, ein Port, der sich nicht öffnen lässt, mit Code 2.
* **Der Sensor-Frame der Firmware:** Version 2, Big-Endian, CRC-8 (`sensor_frame.c`); er ist ein eigener, auf dem Host getesteter Baustein und trägt nicht das Wärmebild.
* **Die Befehlszeile `vision-companion`:** `version`, `selftest`, `analyze-roi`, `capture`, `inspect`, `drift-check`, `rack-check`, `rack-watch` und `rack-simulate`, mit jeder Option und jedem Exit-Code in [docs/CLI_REFERENCE.md](docs/CLI_REFERENCE.md).
* **Exporte:** die Messwerte von `inspect` als JSON Lines, als OPC-UA-Knotenwerte oder als Messwerte für den HYDRA-UMC-Datalake.

## 🚀 Schnellstart

Erfordert die ARM-GNU-Toolchain (`arm-none-eabi-gcc`, `arm-none-eabi-objcopy`, `arm-none-eabi-size`) und Python 3.

```bash
# Linux/macOS
chmod +x build_firmware.sh   # einmalig
./build_firmware.sh

# Windows
build_firmware.bat
```

### Vision-Companion (Python, hostseitig)

Dieser Teil funktioniert heute vollständig, ohne jegliche angeschlossene Hardware:

```bash
cd src/vision_companion
python3 -m venv .venv
# Linux/macOS:
.venv/bin/pip install -r requirements.txt
.venv/bin/python -m vision_companion selftest

# Windows:
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\python -m vision_companion selftest
```

`selftest` erzeugt einen synthetischen, MLX9064x-förmigen Thermal-Frame (32x24, mit einem lötspitzenartigen Hotspot) und ein synthetisches RGB-Farbbalken-Testmuster, rendert und speichert beide als echte Dateien und gibt deren Statistiken aus - ein Beweis dafür, dass die Verarbeitungskette mit numpy und Pillow wirklich funktioniert, unabhängig von der Erfassung mit dem echten Sensor, die kommt, sobald Hardware existiert.

`analyze-roi X0 Y0 X1 Y1` bildet einen Begrenzungsrahmen im RGB-Raum auf den Thermal-Raum ab und liefert echte Temperaturstatistiken für diesen Bereich - die Ausrichtungslogik hinter der Funktion Eye-in-Hand-Ausrichtung des READMEs, heute real:

```bash
.venv/bin/python -m vision_companion analyze-roi 280 210 360 270
```

Echte Beispielausgabe:

```text
RGB ROI (280,210)-(360,270) in a 640x480 frame
  -> thermal stats: min=75.67C max=78.97C mean=77.69C p95=78.70C (16 thermal px)
```

294 echte pytest-Fälle decken `cli.py`, `alignment.py` und die übrigen Module des Pakets ab:

```bash
pip install -e ".[dev]"
pytest
```

Die vollständige Companion-Dokumentation steht in `src/vision_companion/README.md`, und [`docs/CLI_REFERENCE.md`](docs/CLI_REFERENCE.md) enthält jeden Befehl, jede Option und jeden Exit-Code mit real erfasster Ausgabe.

<!-- urtc-section:compatibility -->
### Voraussetzungen und Kompatibilität

Welche Versionen der URTC-Programme zusammenarbeiten und welche Protokollversion jede spricht, steht in der Kompatibilitätstabelle, die URTC-COMMON erzeugt: [docs/COMPATIBILITY.md](https://github.com/JuanenRac/URTC/blob/main/docs/COMPATIBILITY.md). Die Notizen einer Version der Repositories, die `tools/changelog_section.py` mitführen (die Firmware, der Flasher, der Tester und der Updater), sind der Abschnitt des CHANGELOG dieser Version, gefolgt von dieser Tabelle: `python tools/changelog_section.py VERSION --compat`.
<!-- /urtc-section:compatibility -->

## 🧪 Tests

Es gibt zwei Suiten. Die Firmware-Seite ist C in `tests/` (217 `TEST_ASSERT`-Prüfungen): der Sensor-Frame, der Messwert, der Ratenbegrenzer, die Diagnose, die Aktualität, die Szenarien der ganzen Verbindung, Robustheit gegen fehlerhafte Eingaben und die gemeinsamen Vektoren von URTC-COMMON, kompiliert und ausgeführt mit dem C-Compiler des Rechners selbst und in der CI mit AddressSanitizer, UBSan und einer Abdeckungsschwelle. Die Host-Seite ist das Paket `vision_companion` mit 294 pytest-Fällen (`cd src/vision_companion && pytest`), die die ganze Verarbeitungskette ohne Hardware ausführen: synthetische Bilder, Falschfarben, Ausrichtung, Kalibrierung, die thermische Aufnahme gegen einen simulierten Kopf, die Prüfung, die Drift und die Rack-Prüfung. 10 Python-Testdateien prüfen die Build-Skripte, die Release-Anhänge und die Versionsdateien. `bash build_firmware.sh` führt die C-Tests vor dem Cross-Kompilieren aus und bricht ab, wenn eine Prüfung fehlschlägt. Auch der Empfangsweg, den ein Interrupt nutzen wird (`sensor_rx.c`: der Interrupt legt das Byte nur in einen Ringpuffer, die Hauptschleife findet die Frames, synchronisiert sich nach einem beschädigten neu und verwirft einen halben Frame, der zu lange wartete), ist reine Logik und wird in den Tests Byte für Byte abgespielt.

## 🏗️ Build und Veröffentlichung

Der Build kompiliert und führt zuerst `tests/` mit dem C-Compiler *des Rechners selbst* aus (nie `arm-none-eabi-gcc`: Es sind reine Logiktests ohne MCU-Register) und bricht ganz ab, wenn eine Prüfung fehlschlägt. Erst danach kompiliert er `main.c` und `startup_stm32_minimal.c` für Cortex-M4F, linkt sie gegen die vorläufige Speicherbelegung `STM32_MINIMAL.ld` und legt versionierte `.elf`/`.bin`/`.hex`-Dateien in `firmware/` ab. Das Bauen ändert nie die Version.

Jedes Modul unter `src/` wird auch für Cortex-M4F kompiliert und alle werden als Prüfung zusammengelinkt (auf dem Ziel gibt es keine C-Bibliothek), obwohl das Image heute nur `main.c` und die Startdatei enthält. Mit `URTC_CI=1` wird keine versionierte Datei angefasst.

Es gibt noch nichts, was auf echte Hardware geflasht werden könnte: Es existiert keine PCB, die das Ziel-STM32-Modell, die Pinbelegung, die MLX9064x-Verkabelung oder die RGB-Kameraschnittstelle bestätigt.

Die Firmware-Images (`.bin`, `.hex`, `.elf`) werden nicht in git versioniert: ein Release-Build schreibt `firmware/URTC_VISION_TOOL_FIRMWARE_v<Version>.*` (von git ignoriert; `build/firmware` im CI-Modus, `URTC_CI=1`), und sie werden nur als Anhänge des GitHub-Releases der jeweiligen Version veröffentlicht. `python tools/publish_release_assets.py` prüft die Dateien, schreibt die fehlende `.sha256`-Datei und gibt den genauen `gh release create`-Befehl mit den anzuhängenden Dateien aus.

Den vollständigen Versionsverlauf finden Sie in [`CHANGELOG.md`](CHANGELOG.md); jede Version hat dort ihren eigenen Eintrag.

## 📂 Struktur des Repositorys

<p align="center">
  <img src="images/repository-structure.svg" alt="Struktur des Repositorys URTC-VISION-TOOL" width="100%">
</p>

<details>
<summary>Textversion des Baums</summary>

```text
URTC-VISION-TOOL/
├── src/                                               die Firmware (reines C-Sensorprotokoll, geprüfte Kopien von URTC-COMMON, Einstiegspunkt, vorläufiges Linker-Skript) und der Python-Companion
├── tests/                                             C-Host-Tests (217 Prüfungen) und Python-Prüfungen der Build-Skripte
├── docs/                                              CLI_REFERENCE.md: jeder Befehl und Exit-Code
├── hardware/                                          noch kein Schaltplan, keine Leiterplatte
├── third_party/                                       Melexis-Bibliotheken
├── tools/                                             Build-, Abdeckungs- und Release-Werkzeuge
├── images/                                            Banner und Bilder dieses READMEs
├── .github/                                           CI-Workflow sowie Vorlagen für Issues und Pull Requests
├── build-test.sh build-test.bat                       Build- und Testskripte, die im Repository nichts ändern
├── test.sh test.bat                                   führen die Tests aus
├── urtc.project.json                                  Manifest: Version, Rolle, Reifegrad und Build-Befehl
├── CHANGELOG.md                                       was sich in jeder Version geändert hat
├── SECURITY.md SUPPORT.md LICENSE                     Sicherheitsrichtlinie, Support und Lizenz
├── CONTRIBUTING.md CODE_OF_CONDUCT.md                 wie man mitwirkt, und der Verhaltenskodex
├── .gitattributes .gitignore                          Git-Einstellungen
├── build_firmware.sh build_firmware.bat               Host-Tests, Cross-Kompilierung, Veröffentlichung
├── bump.py bump_version.py bump_manifest_version.py   Skripte, die die Version erhöhen
└── LICENSE.md ruff.toml                               Dokumentationslizenz und Lint-Einstellungen
```

</details>

Die kommentierte Liste jeder Quelldatei, eine Zeile je Datei, steht in [docs/SOURCE_MAP.md](docs/SOURCE_MAP.md).

## 🗺️ Roadmap und bekannte Grenzen

**Bekannte Grenzen heute**

* Für diese Platine gibt es noch keine Leiterplatte und keinen Schaltplan (siehe `hardware/`): Nichts davon hat je einen echten MLX9064x über I2C, eine RGB-Kamera oder einen CAN-Transceiver gelesen. `main.c` und die Startdatei beweisen nur, dass Cross-Kompilieren und Linken für Cortex-M4F mit einem vorläufigen Linker-Skript gelingen.
* Die Firmware des Kopfes gibt es noch nicht: Die Host-Seite des Austauschs der thermischen Inspektion ist nur gegen einen simulierten Kopf und einen simulierten SLCAN-Adapter getestet.
* `alignment.py` nimmt ein gemeinsames Sichtfeld an und skaliert jede Achse linear; eine echte pixelweise Kalibrierung (Schachbrett, Linsenverzerrung) braucht echte Kameras.
* Submillimetergenauigkeit, synchronisierte echte Aufnahme und die thermischen Grenzen der Prüfregeln sind an echten Teilen nicht erprobt.

**Als Nächstes**

* Die Platine entwerfen, das STM32-Bauteil und die Kameraschnittstelle festlegen, die Sensor- und Kameratreiber schreiben und die thermische Aufnahme auf einem Prüfstand gegen einen echten Kopf ausführen.

## 🌍 Sprachen

README und Texte gibt es auf Englisch, Spanisch, Französisch, Italienisch, Deutsch, Chinesisch, Japanisch und europäischem Portugiesisch.

## 🔗 Verwandte Projekte

URTC besteht aus unabhängigen Repositories mit jeweils eigener Version, eigenen Tests und eigenem README. Das ist die Familie, nach Gruppen:

* **URTC Tool Platform:**
  * [URTC](https://github.com/JuanenRac/URTC) - Firmware der Werkzeugkopf-Platine (25 Werkzeugprofile, CAN-Bootloader) und die Referenz des CAN-Protokolls.
  * [URTC-COMMON](https://github.com/JuanenRac/URTC-COMMON) - das CAN-Protokoll einmal als Daten geschrieben (Spezifikation, erzeugte Tabellen, Konformitätsvektoren) und der Code, den die Programme teilen.
  * [URTC-FLASHER](https://github.com/JuanenRac/URTC-FLASHER) - Desktop-Werkzeug, das die Platinen-Firmware über CAN oder über SWD/JTAG aktualisiert.
  * [URTC-GATEWAY](https://github.com/JuanenRac/URTC-GATEWAY) - Gateway vor dem CAN-Bus: lässt nur gelistete Kennungen durch, begrenzt ihre Rate und verlangt einen Sitzungsschlüssel.
  * [URTC-SMART-RACK](https://github.com/JuanenRac/URTC-SMART-RACK) - hardwareunabhängige C-Logik und Befehlsprotokoll für eine Werkzeugablage mit Vorheizen und Lebenszyklusverfolgung.
  * [URTC-TESTER](https://github.com/JuanenRac/URTC-TESTER) - Desktop-Live-Tester für den CAN-Bus, der die Bedienelemente und die Telemetrie des von einer Platine gemeldeten Werkzeugprofils zeigt.
  * **URTC-VISION-TOOL** (dieses Repository) - Sensor-Frame-Protokoll in C und ein Python-Thermo-/RGB-Begleiter für einen Inspektions-Werkzeugkopf.
  * [URTC-WEB-STUDIO](https://github.com/JuanenRac/URTC-WEB-STUDIO) - Browser-App, die die Platine über Web Serial und SLCAN flasht und testet, ohne Installation.
* **Ecosystem Operations:**
  * [URTC-DEVTOOLS](https://github.com/JuanenRac/URTC-DEVTOOLS) - die gemeinsamen Repository-Werkzeuge der Familie als versionierter Satz, mit einer Sperrdatei, die eine bearbeitete von einer veralteten Kopie unterscheidet.
  * [URTC-DOCS](https://github.com/JuanenRac/URTC-DOCS) - Architektur, Schnittstellen, Sicherheitsbasis und erzeugter Katalog des Ökosystems sowie die Werkzeuge, die alle Repositories vergleichen.
  * [URTC-UPDATER](https://github.com/JuanenRac/URTC-UPDATER) - Desktop-Werkzeug, das die Repositories der URTC-Familie erkennt, installiert und aktualisiert, jeweils eine ausdrückliche Aktion.

**Schwesterprojekte (unabhängig, mit derselben Basis und denselben Werkzeugen):**

* **[HYDRA-UMC-DOCS](https://github.com/JuanenRac/HYDRA-UMC-DOCS)** - Schwesterprojekt: das Dokumentationszentrum von HYDRA-UMC, einem unabhängigen Ökosystem, das Basis und Werkzeuge mit diesem teilt
* **[ARMOR-DOCS](https://github.com/JuanenRac/ARMOR-DOCS)** - Schwesterprojekt: das Dokumentationszentrum von A.R.M.O.R., dem Sicherheits-Ökosystem, ebenfalls unabhängig und auf derselben Basis
* **[JuanenRac](https://github.com/JuanenRac/JuanenRac)** - das Profil und das Status-Dashboard aller Ökosysteme

## 📚 Dokumentation

- **[CONTRIBUTING.md](CONTRIBUTING.md)** — Technologie-Stack und Programmierrichtlinien für einen Pull Request.
- **[CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md)** — die in dieser Community erwarteten Verhaltensregeln.
- **[SECURITY.md](SECURITY.md)** — wie man eine Schwachstelle meldet, und die tatsächlichen Sicherheitsschwerpunkte dieses Projekts.
- **[SUPPORT.md](SUPPORT.md)** — wo man Fragen stellt und Fehler meldet.
- **[LICENSE.md](LICENSE.md)** — die eigene Lizenz dieses Projekts.

## 🤝 Mitwirken und Community

* Führen Sie vor einem Pull Request `URTC_CI=1 python tools/ci_validate.py` aus: Es muss bestehen. Siehe [CONTRIBUTING.md](CONTRIBUTING.md) und den [Verhaltenskodex](CODE_OF_CONDUCT.md).
* Das README gibt es in acht Sprachen: Eine Textänderung wird in allen acht Dateien vorgenommen, und die mit anderen Repositories geteilten Abschnitte schreibt `tools/readme_sections.py` von URTC-COMMON.
* Eine Änderung am CAN-Protokoll beginnt in URTC-COMMON (`spec/can_protocol.json`) und gelangt über die geprüfte Kopie in dieses Repository.
* Beschreiben Sie nichts als auf einer Platine funktionierend, was nur gebaut wurde.
* Melden Sie eine Schwachstelle privat: [SECURITY.md](SECURITY.md). Fragen, Ideen und Meldungen: electrohobby3d@gmail.com ([SUPPORT.md](SUPPORT.md)).

## 👤 AUTOR

**JuanenRac** (Electro Hobby 3D)
📧 electrohobby3d@gmail.com
📺 [youtube.com/@electrohobby3d](https://youtube.com/@electrohobby3d)

## 📜 LIZENZ

GPL-3.0-or-later - Siehe LICENSE für Details.
