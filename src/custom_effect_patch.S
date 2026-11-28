.syntax unified
.thumb

.extern custom_effect_frame
.extern custom_input_event
.extern custom_key_release

.section .patch.mode4,"ax",%progbits
.global patch_mode4
patch_mode4:
    b.w custom_effect_frame

.section .patch.mode8,"ax",%progbits
.global patch_mode8
patch_mode8:
    b.w custom_effect_frame

.section .patch.mode9,"ax",%progbits
.global patch_mode9
patch_mode9:
    b.w custom_effect_frame

.section .patch.mode10,"ax",%progbits
.global patch_mode10
patch_mode10:
    b.w custom_effect_frame

.section .patch.mode11,"ax",%progbits
.global patch_mode11
patch_mode11:
    b.w custom_effect_frame

.section .patch.mode12,"ax",%progbits
.global patch_mode12
patch_mode12:
    b.w custom_effect_frame

.section .patch.input,"ax",%progbits
.global patch_input
patch_input:
    b.w custom_input_event

.section .patch.release,"ax",%progbits
.global patch_release
patch_release:
    b.w custom_key_release

/* Reduce only the native cadence bases for the repurposed modes 4 and 12. */
.section .patch.speed_base,"ax",%progbits
.global patch_speed_base
patch_speed_base:
    mov.w r10, #2

/* Low half is elapsed milliseconds. High half signals a pending stock tick. */
.section .patch.tick_entry,"ax",%progbits
    b.w custom_tick
.section .text.custom_tick,"ax",%progbits
.thumb_func
custom_tick:
    ldrh r0,[r4,#0x2c]
    adds r0,#1
    uxth r0,r0
    orr.w r0,r0,#0x10000
    str r0,[r4,#0x2c]
    b.w stock_tick_continue
.section .patch.tick_read,"ax",%progbits
    ldrh r0,[r5,#0x2e]
.section .patch.tick_clear,"ax",%progbits
    strh r0,[r5,#0x2e]

/* Expand the four profile levels for the six custom modes. */
.section .patch.brightness,"ax",%progbits
    b.w custom_brightness
.section .text.custom_brightness,"ax",%progbits
.thumb_func
custom_brightness:
    mov r10,r7
    ldrb r6,[r0,r6]
    cmp r0,#12
    bhi 1f
    movw r3,#0x1f10
    lsr.w r3,r3,r0
    lsls r3,r3,#31
    beq 1f
    cbz r6,1f
    cmp r6,#4
    ite hs
    movhs r6,#7
    lsllo r6,r6,#1
    it lo
    sublo r6,r6,#1
1:  b.w stock_brightness_continue

/* Cap both Wave and both Drops modes at a 16 ms frame interval. */
.section .patch.wave_cadence,"ax",%progbits
    b.w custom_wave_cadence
.section .text.custom_wave_cadence,"ax",%progbits
.thumb_func
custom_wave_cadence:
    cbnz r1,1f
    ldrb r5,[r6,#4]
    cmp r5,#12
    bhi 1f
    movw r12,#0x1310
    lsr.w r12,r12,r5
    lsls.w r12,r12,#31
    beq 1f
    cmp r0,#16
    it hi
    movhi r0,#16
1:  ldr r3,3f
    ldr r5,[r3]
    b.w stock_cadence_continue
    .p2align 2
3:  .word 0x2000009c
