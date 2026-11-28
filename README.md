![Fuji Afterglow — reactive RGB firmware for the 87 Fuji V2 ANSI](docs/afterglow.png)

**Six reactive RGB effects for the Dark Project 87 Fuji V2 ANSI**

| Firmware base | Build | Compatible model |
| --- | --- | --- |
| V28 | R3 | DPKB_FUJI_87_ANSI (USB 342D:E40F) |

[Download R3](firmware/fuji-afterglow-r3.bin) · [SHA-256](firmware/SHA256SUMS) · [Build manifest](firmware/manifest.json)

Fuji Afterglow is an unofficial lighting mod. The effects run on the keyboard after installation and keep the existing mode names in the Dark Project configurator.

## Effects

| Choose in the configurator | Fuji Afterglow effect |
| --- | --- |
| River | Wave |
| Footprint | Rainbow Wave |
| Sine wave | Drops |
| Ripples | Rainbow Drops |
| Color Discharge | Constellations |
| Trigger | Rainbow Constellations |

Waves are five keys wide and travel at about eight key positions per second at the default speed. Drops spread in 65 ms steps and blend from dim gray into color over 40 ms. Constellations reveal their points in stages. Repeated presses can overlap. Fn controls still adjust brightness and speed.

## Install on Windows

The maintainer tested R3 on one Fuji V2 ANSI. **Emergency recovery remains unverified.** If the keyboard stops enumerating after an update, the usual updater may be unable to reach it. The vendor package lists bootloader USB ID 2442:B071, but we have not verified an independent way to enter it. Use only the exact ANSI model above.

1. Obtain the **original V28 updater package for DPKB_FUJI_87_ANSI** from [Dark Project support](https://www.darkproject.eu/contact-us). Keep the extracted factory package intact. The project uses the updater and companion files from your own copy of the vendor package.
2. Download or clone this repo. Run the following from its root, using a **new** destination folder:

       powershell -NoProfile -File .\tools\prepare-update.ps1 -VendorPackage "C:\path\to\extracted-v28" -Destination "C:\path\to\fuji-afterglow-update"

3. Open FWUpdate.exe **from the prepared folder** and follow the vendor updater. Keep USB connected during the write. The preparation script copies files and checks hashes.
4. After restart, check typing first. Select Ripples and press Space twice to check the start position and overlapping animations. To reinstall stock V28 while the keyboard is working, use the untouched factory package.

## Rebuild and verify

Install Python dependencies with **python -m pip install -r requirements.txt**. With LLVM/Clang 22.1.8 and LLD on PATH, run the following. Substitute the original V28 firmware.bin referenced in the manifest.

    mkdir build
    clang --target=armv7m-none-eabi -mthumb -Oz -ffreestanding -fno-builtin -fno-unwind-tables -fno-asynchronous-unwind-tables -fdata-sections -ffunction-sections -c src/custom_effect_engine.c -o build/engine.o
    clang --target=armv7m-none-eabi -mthumb -c src/custom_effect_patch.S -o build/hooks.o
    ld.lld -T src/custom_effects_linker.ld build/hooks.o build/engine.o -o build/afterglow.elf
    python tools/build_image.py path/to/original/firmware.bin build/afterglow.elf build/fuji-afterglow-r3.bin
    python tools/verify_image.py path/to/original/firmware.bin --image build/fuji-afterglow-r3.bin

The test harness runs the ARM code with simulated RAM and checks key positions, repeated presses, timing, color transitions and the brightness pipeline. USB hardware, on-device frame rate and emergency recovery are outside its scope.

**Кратко по-русски:** патч только для Fuji V2 ANSI. Сохрани заводской пакет V28, подготовь отдельную папку скриптом выше и запускай FWUpdate.exe оттуда. Способ аварийного отката пока не подтверждён.
