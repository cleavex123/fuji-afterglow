![Fuji Afterglow — reactive RGB firmware for the 87 Fuji V2 ANSI](docs/afterglow.png)

**Six reactive RGB effects for the Dark Project 87 Fuji V2 ANSI**

| Firmware base | Build | Compatible model |
| --- | --- | --- |
| V28 | R3 | DPKB_FUJI_87_ANSI (USB 342D:E40F) |

> [!WARNING]
> **Unofficial firmware. Flash at your own risk.** R3 worked on my own 87 Fuji V2 ANSI, but it could brick yours. Only flash it on **DPKB_FUJI_87_ANSI**. Compatibility with other models or hardware revisions has not been verified.
>
> **Emergency recovery is unverified.** If the keyboard stops showing up over USB, the updater may be unable to restore it. Keep an untouched copy of the original V28 package before you start. Do not disconnect USB or interrupt power while the updater is writing.

## Downloads

| Windows package | Firmware |
| --- | --- |
| [Fuji Afterglow R3 ZIP](https://github.com/cleavex123/fuji-afterglow/releases/download/r3/fuji-afterglow-r3-windows.zip) | Custom RGB effects |
| [Dark Project stock V28 ZIP](https://github.com/cleavex123/fuji-afterglow/releases/download/r3/dark-project-fuji-v2-ansi-stock-v28-windows.zip) | Original factory firmware |

Both ZIPs include the matching Dark Project updater, its companion files, and the selected firmware under the filename `firmware.bin`. Extract the entire ZIP before running the updater.

[All release files](https://github.com/cleavex123/fuji-afterglow/releases/tag/r3) · [ZIP checksums](https://github.com/cleavex123/fuji-afterglow/releases/download/r3/ZIP-SHA256SUMS) · [Raw firmware checksums](firmware/SHA256SUMS) · [Build manifest](firmware/manifest.json)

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

The vendor package lists bootloader USB ID 2442:B071. I have not verified how to enter it if the main firmware fails to start.

1. Download and extract the R3 ZIP into a new folder. Keep the stock V28 ZIP separately in case you want to return to factory firmware.
2. Open `FWUpdate.exe` from the extracted R3 folder and follow the prompts. Keep USB connected during the write.
3. After restart, check typing first. Select Ripples and press Space twice to check the start position and overlapping animations.
4. To reinstall factory firmware while the keyboard still enumerates, extract the stock V28 ZIP into its own folder and open the updater from there.

If you already have your own factory V28 package from [Dark Project support](https://www.darkproject.eu/contact-us), you can also prepare a separate R3 folder with the included script:

    powershell -NoProfile -File .\tools\prepare-update.ps1 -VendorPackage "C:\path\to\extracted-v28" -Destination "C:\path\to\fuji-afterglow-update"

## Rebuild and verify

Install Python dependencies with **python -m pip install -r requirements.txt**. With LLVM/Clang 22.1.8 and LLD on PATH, run the following. Substitute the original V28 firmware.bin referenced in the manifest.

    mkdir build
    clang --target=armv7m-none-eabi -mthumb -Oz -ffreestanding -fno-builtin -fno-unwind-tables -fno-asynchronous-unwind-tables -fdata-sections -ffunction-sections -c src/custom_effect_engine.c -o build/engine.o
    clang --target=armv7m-none-eabi -mthumb -c src/custom_effect_patch.S -o build/hooks.o
    ld.lld -T src/custom_effects_linker.ld build/hooks.o build/engine.o -o build/afterglow.elf
    python tools/build_image.py path/to/original/firmware.bin build/afterglow.elf build/fuji-afterglow-r3.bin
    python tools/verify_image.py path/to/original/firmware.bin --image build/fuji-afterglow-r3.bin

The test harness runs the ARM code with simulated RAM and checks key positions, repeated presses, timing, color transitions and the brightness pipeline. USB hardware, on-device frame rate and emergency recovery are outside its scope.
