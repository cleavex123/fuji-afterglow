OUTPUT_FORMAT("elf32-littlearm")
OUTPUT_ARCH(arm)
ENTRY(patch_mode4)
MEMORY { FLASH (rx) : ORIGIN = 0x08000000, LENGTH = 0x00020000 }
PHDRS { flash PT_LOAD FLAGS(5); }
SECTIONS
{
  .patch.mode11 0x08008e30 : { KEEP(*(.patch.mode11)) } > FLASH :flash
  .text.custom_release 0x08008e34 : { KEEP(*(.text.custom_release)) } > FLASH :flash
  .patch.mode10 0x08008e78 : { KEEP(*(.patch.mode10)) } > FLASH :flash
  .text.custom_wave 0x08008e7c : { KEEP(*(.text.custom_wave)) } > FLASH :flash
  .text.custom_smooth 0x08008eda : { KEEP(*(.text.custom_smooth)) } > FLASH :flash
  .patch.mode9 0x08008f24 : { KEEP(*(.patch.mode9)) } > FLASH :flash
  .text.custom_tick 0x08008f28 : { KEEP(*(.text.custom_tick)) } > FLASH :flash
  .patch.mode8 0x08008f6c : { KEEP(*(.patch.mode8)) } > FLASH :flash

  .patch.mode4 0x08009134 : { KEEP(*(.patch.mode4)) } > FLASH :flash
  .patch.mode12 0x08009144 : { KEEP(*(.patch.mode12)) } > FLASH :flash
  .patch.speed_base 0x0800923e : { KEEP(*(.patch.speed_base)) } > FLASH :flash

  .text.custom_draw 0x0800aa68 : { KEEP(*(.text.custom_draw)) } > FLASH :flash
  .text.custom_color 0x0800b5ac : { KEEP(*(.text.custom_color)) } > FLASH :flash
  .text.custom_constellation 0x0800b62e : { KEEP(*(.text.custom_constellation)) } > FLASH :flash
  .rodata.CUSTOM_X 0x0800b69c : { KEEP(*(.rodata.CUSTOM_X)) } > FLASH :flash
  .rodata.CUSTOM_Y 0x0800b944 : { KEEP(*(.rodata.CUSTOM_Y)) } > FLASH :flash

  .text.custom_drop 0x0800b9fc : { KEEP(*(.text.custom_drop)) } > FLASH :flash
  .text.custom_input 0x0800bcac : { KEEP(*(.text.custom_input)) } > FLASH :flash
  .text.custom_frame 0x0800bdd0 : { KEEP(*(.text.custom_frame)) } > FLASH :flash

  .patch.release 0x0800ca10 : { KEEP(*(.patch.release)) } > FLASH :flash
  .patch.input 0x0800ca64 : { KEEP(*(.patch.input)) } > FLASH :flash

  .patch.tick_entry 0x0800ce38 : { KEEP(*(.patch.tick_entry)) } > FLASH :flash
  .patch.tick_read 0x0800cfd6 : { KEEP(*(.patch.tick_read)) } > FLASH :flash
  .patch.tick_clear 0x0800cfde : { KEEP(*(.patch.tick_clear)) } > FLASH :flash
  stock_tick_continue = 0x0800ce3e;
  .patch.brightness 0x080094c4 : { KEEP(*(.patch.brightness)) } > FLASH :flash
  .text.custom_brightness 0x0800b9a4 : { KEEP(*(.text.custom_brightness)) } > FLASH :flash
  stock_brightness_continue = 0x080094c8;
  .patch.wave_cadence 0x08009498 : { KEEP(*(.patch.wave_cadence)) } > FLASH :flash
  .text.custom_wave_cadence 0x08008f38 : { KEEP(*(.text.custom_wave_cadence)) } > FLASH :flash
  stock_cadence_continue = 0x0800949c;
  /DISCARD/ : { *(.ARM.exidx*) *(.comment*) *(.ARM.attributes*) *(.note*) }
}
