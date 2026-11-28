"""Exercise the relocated V28 handlers from the actual binary with synthetic SRAM."""
from pathlib import Path
import hashlib
import argparse
root = Path(__file__).resolve().parents[1]
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_THUMB, UC_MODE_MCLASS, UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_SP, UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R4, UC_ARM_REG_R5
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("stock", type=Path, help="Original V28 firmware.bin")
parser.add_argument("--image", type=Path, default=root / "firmware/fuji-afterglow-r3.bin")
args = parser.parse_args()
image = args.image.read_bytes()
print(hashlib.sha256(image).hexdigest())
def setup(firmware=image):
    em = Uc(UC_ARCH_ARM, UC_MODE_THUMB | UC_MODE_MCLASS)
    em.mem_map(0x08000000,0x20000)
    em.mem_write(0x08007000,firmware)
    em.mem_map(0x20000000,0x10000)
    em.reg_write(UC_ARM_REG_SP,0x20008000)
    def call(address, stop=0x08000100):
        em.reg_write(UC_ARM_REG_LR,0x08000101)
        em.emu_start(0x08000001+address,stop,count=3000000)
        assert em.reg_read(UC_ARM_REG_PC)==stop
        if stop==0x08000100:
            assert em.reg_read(UC_ARM_REG_SP)==0x20008000
    return em, call

for mode,entry in {4:0x9134,8:0x8f6c,9:0x8f24,10:0x8e78,11:0x8e30,12:0x9144}.items():
    em, call = setup()
    em.mem_write(0x20000200,bytes([mode]))
    em.mem_write(0x2000020f+mode,b'\x02')
    em.mem_write(0x20000232,b'\xff')
    leds=set(image[0x9d35:0x9d35+102])-{255}
    def lit():
        return {i for i in leds if any(em.mem_read(0x20000974+off+i,1)[0]!=16 for off in (0x120,0x180,0x1e0))}
    call(entry)
    assert not lit()
    for reg in (UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2): em.reg_write(reg,0)
    call(0xca64)
    seen=set()
    em.reg_write(UC_ARM_REG_R4,0x20000000)
    em.reg_write(UC_ARM_REG_R5,0x20000000)
    for t in range(0,3051,25):
        if t:
            for _ in range(25):
                em.emu_start(0x0800ce39,0x0800ce3e,count=16)
                em.emu_start(0x0800cfd7,0x0800cfe0,count=8)
            assert int.from_bytes(em.mem_read(0x2000002c,4),'little')==t
        call(entry)
        seen.update(lit())
    assert 0 in seen and not lit()
    if mode in (4,8,9,12): assert seen==leds
    print(mode,len(seen),'LEDs reached, returned to gray, SP restored')

# LED 6 is two key pitches from LED 0.
for speed in (0, 2, 5):
    em, call = setup()
    em.mem_write(0x20000200,bytes([12]))
    em.mem_write(0x2000021b,bytes([speed]))
    call(0xca64)
    den=speed*3+2
    arrival=(130*den+7)//8
    def red_at(time, pixel):
        em.mem_write(0x2000002c,time.to_bytes(4,'little'))
        call(0x9144)
        return em.mem_read(0x20000a94+pixel,1)[0]
    assert red_at(arrival-1,6)==16
    assert red_at(arrival,6)==16
    rising=[red_at((t*den+7)//8,6) for t in (130,140,150,160,170)]
    assert rising==sorted(set(rising),reverse=True) and rising[-1]==0
    fading=[red_at((t*den+7)//8,6) for t in (175,340,505,670,835)]
    assert red_at((174*den+7)//8,6)==fading[0]==0
    assert fading==sorted(set(fading)) and fading[-1]==16
    print(f"Speed {speed}: second ring starts at {arrival} ms, attack samples {rising}, fade samples {fading}")

# Stop before the stock renderer writes to hardware.
for mode in (4, 8, 9, 10, 11, 12):
    scores = []
    for brightness, scale in enumerate((0, 1, 3, 5, 7, 7, 7, 7)):
        em, call = setup()
        em.mem_write(0x20000200,bytes([mode]))
        em.mem_write(0x20000201+mode,bytes([brightness]))
        em.mem_write(0x20000149,bytes([2]))
        em.mem_write(0x2000009c,(1000).to_bytes(4,'little'))
        call(0x9410,0x0800cb7c)
        output=em.mem_read(0x20000974+0x240,1)[0]
        assert output==16*scale//7
        scores.append(output)
    print(f"Mode {mode}: scaled gray levels {scores}")

# Exhaust the mode selector at the renderer hook. Stock modes retain their value.
for mode in range(19):
    em, call = setup()
    em.mem_write(0x20000201+mode,b"\x04")
    em.reg_write(UC_ARM_REG_R0,mode)
    from unicorn.arm_const import UC_ARM_REG_R6
    em.reg_write(UC_ARM_REG_R6,0x20000201)
    call(0x94c4,0x080094c8)
    assert em.reg_read(UC_ARM_REG_R6)==(7 if mode in (4,8,9,10,11,12) else 4)
print("Brightness remap applies to exactly the six custom modes")


# Compare a chord crossing the timer wrap with the same chord at startup.
def chord_frames(start):
    em, call = setup()
    em.mem_write(0x20000200,b"\x0c")
    em.mem_write(0x2000021b,b"\x02")

    def clock(elapsed):
        em.mem_write(0x2000002c,((start+elapsed)&0xffff).to_bytes(4,"little"))

    def key(fn, row, col, led):
        for reg, v in ((UC_ARM_REG_R0,row),(UC_ARM_REG_R1,col),(UC_ARM_REG_R2,led)):
            em.reg_write(reg,v)
        call(fn)

    frames = []
    for elapsed in (0, 30, 35, 50, 60, 90, 130, 655, 820, 1000, 1900):
        clock(elapsed)
        if elapsed==0:
            key(0xca64,0,0,0)
        if elapsed==30:
            key(0xca64,1,0,2)
        if elapsed==35:
            key(0xca10,0,0,0)
        if elapsed==50:
            key(0xca10,1,0,2)
        call(0x9144)
        frames.append(bytes(em.mem_read(0x20000a94,96)))
    assert frames[0][0]==16 and frames[0][6]==16
    assert frames[3][0]==0 and 0<frames[3][6]<16
    assert frames[-1][0]==16 and frames[-1][6]==16
    return frames

assert chord_frames(0)==chord_frames(32740)==chord_frames(65508)
print("Overlapping Drops and key releases match across both time counter wraps")

# Two presses use independent colors in rainbow modes and the selected palette
# entry in solid modes. Sample each center before the first effect reaches it.
for mode, entry in {4:0x9134,8:0x8f6c,9:0x8f24,10:0x8e78,11:0x8e30,12:0x9144}.items():
    em, call = setup()
    em.mem_write(0x20000200,bytes([mode]))
    em.mem_write(0x200001fc+0x21+mode,b"\x03")
    ink=(51, 102, 153)
    for offset, value in zip((0x36,0x3e,0x46),ink):
        em.mem_write(0x200001fc+3+offset,bytes([value]))
    em.mem_write(0x2000020f+mode,b"\x02")
    colors=[]
    for slot in (0, 72):
        em.mem_write(0x2000002c,(16 if slot else 0).to_bytes(4,"little"))
        pixel=slot
        assert pixel in leds
        for reg,value in zip((UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2),(*divmod(slot,6),pixel)):
            em.reg_write(reg,value)
        call(0xca64)
        if mode in (9,12):
            em.mem_write(0x2000002c,((16 if slot else 0)+40).to_bytes(4,"little"))
        call(entry)
        colors.append(tuple(em.mem_read(0x20000974+offset+pixel,1)[0]
                            for offset in (0x120,0x180,0x1e0)))
    if mode in (4,9,10):
        assert colors[0]!=colors[1] and all(max(c)==255 for c in colors)
    else:
        assert colors==[ink,ink]
    print(f"Mode {mode}: event center colors {colors}")

# Instruction counts check how cost scales. They do not model MCU clock or I/O.
for event_count in (1, 12, 87):
    em, call = setup()
    em.mem_write(0x20000200,b"\x0c")
    em.mem_write(0x2000021b,b"\x02")
    keys=[(pixel,image[0x9d35+pixel]) for pixel in sorted(leds)]
    for slot,pixel in keys[:event_count]:
        for reg,value in zip((UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2),(*divmod(slot,6),pixel)):
            em.reg_write(reg,value)
        call(0xca64)
    em.mem_write(0x2000002c,(700).to_bytes(4,"little"))
    instructions=[0]
    def count(*args):
        instructions[0]+=1
    em.hook_add(UC_HOOK_CODE,count)
    call(0x9144)
    print(f"Drops with {event_count} active events: {instructions[0]:,} ARM instructions per frame")


# Run the real factory profile initializer, then pass each custom mode
# through the scheduler and the brightness conversion.
em, call = setup()
call(0xa468)
profile = bytes(em.mem_read(0x200001fc,0x56))
for mode in (4, 8, 9, 10, 11, 12):
    assert profile[0x05+mode]==4 and profile[0x13+mode]==2
    em, call = setup()
    call(0xa468)
    em.mem_write(0x20000200,bytes([mode]))
    em.mem_write(0x2000009c,(1000).to_bytes(4,"little"))
    call(0x9410,0x0800cb7c)
    assert em.mem_read(0x20000bb4,1)[0]==16
print("Factory profile defaults to full renderer brightness and speed 2 for all six custom slots")


# Trigger the pending flags consumed by the stock brightness and speed handlers.
# Stub the hardware notification only, keeping the profile writes and renderer.
for mode in (4, 8, 9, 10, 11, 12):
    em, call = setup()
    call(0xa468)
    em.mem_write(0x20000200,bytes([mode]))
    em.mem_write(0x0800ca54,b"\x70\x47")
    brightness_addr=0x20000201+mode
    speed_addr=0x2000020f+mode
    for flag, expected in (
        (0x20000113,3),(0x20000113,2),(0x20000113,1),(0x20000113,0),
        (0x20000112,1),(0x20000112,2),(0x20000112,3),(0x20000112,4),
        (0x20000112,4),
    ):
        em.mem_write(0x20000112,b"\x00\x00")
        em.mem_write(flag,b"\x01")
        call(0x8c28)
        assert em.mem_read(brightness_addr,1)[0]==expected
        em.reg_write(UC_ARM_REG_SP,0x20008000)
        em.mem_write(0x2000009c,(1000).to_bytes(4,"little"))
        call(0x9410,0x0800cb7c)
        assert em.mem_read(0x20000bb4,1)[0]==(0,2,6,11,16)[expected]
        em.reg_write(UC_ARM_REG_SP,0x20008000)
    for flag, expected in (
        (0x20000115,1),(0x20000115,1),(0x20000114,2),(0x20000114,3),
        (0x20000114,4),(0x20000114,5),(0x20000114,5),
    ):
        em.mem_write(0x20000114,b"\x00\x00")
        em.mem_write(flag,b"\x01")
        call(0x8c94)
        assert em.mem_read(speed_addr,1)[0]==expected
print("Stock Fn handlers and patched RGB output agree for all six slots")

# Compare full stock timer routines with the patched binary. Hardware
# notification functions are stubbed in both images.
from build_image import EXPECTED_SHA256
original = args.stock.read_bytes()
assert hashlib.sha256(original).hexdigest() == EXPECTED_SHA256
stock, stock_call = setup(original)
custom, custom_call = setup()
for cpu in (stock, custom):
    for peripheral in (0x0800deb8, 0x080076e4):
        cpu.mem_write(peripheral,b"\x70\x47")

elapsed=0
for burst in (0,1,1,17,30,0,12):
    for _ in range(burst):
        stock_call(0xce34)
        custom_call(0xce34)
    elapsed+=burst
    stock_call(0xcfd0)
    custom_call(0xcfd0)
    assert bytes(stock.mem_read(0x20000000,0x2c))==bytes(custom.mem_read(0x20000000,0x2c))
    assert bytes(stock.mem_read(0x20000030,0x3fd0))==bytes(custom.mem_read(0x20000030,0x3fd0))
    assert int.from_bytes(custom.mem_read(0x2000002c,4),"little")==elapsed
print("Full timer paths preserve all compared stock SRAM counters outside the new time word")

# Call the patched press hook with exactly the row, column and geometry ID
# provided by the stock scanner for every populated matrix slot.
import struct
geometry_addr=struct.unpack_from("<I",image,0x7af8-0x7000)[0]
geometry=image[geometry_addr-0x08007000:geometry_addr-0x08007000+96]
leds=set(image[0x9d35:0x9d35+102])-{255}
assert {slot for slot,n in enumerate(geometry) if n!=255}==leds
assert geometry[29]==91 and geometry[0]==0
def press(em,call,slot):
    for reg,value in zip((UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2),(*divmod(slot,6),geometry[slot])):
        em.reg_write(reg,value)
    call(0xca64)

for slot in sorted(leds):
    em,call=setup()
    em.mem_write(0x20000200,b"\x0c")
    em.mem_write(0x2000021b,b"\x02")
    press(em,call,slot)
    em.mem_write(0x2000002c,(40).to_bytes(4,"little"))
    call(0x9144)
    frame=em.mem_read(0x20000a94,96)
    assert {i for i in leds if frame[i]!=16}=={slot}
print("All 87 scanner positions light their own RGB slot, including Space (29, geometry ID 91)")

for mode,entry in {4:0x9134,8:0x8f6c,9:0x8f24,10:0x8e78,11:0x8e30,12:0x9144}.items():
    em,call=setup()
    em.mem_write(0x20000200,bytes([mode]))
    em.mem_write(0x2000020f+mode,b"\x02")
    press(em,call,29)
    em.mem_write(0x2000002c,(100).to_bytes(4,"little"))
    press(em,call,29)
    call(entry)
    assert em.mem_read(0x20002964,2)==bytes([29,29])
    assert em.mem_read(0x200029ca,2)==bytes([0,100])
    assert em.mem_read(0x20002a30,2)==bytes([128,128])
print("Same-key retrigger preserves both start times in all six slots")

for mode in (4,8,9,10,11,12):
    em,call=setup()
    em.mem_write(0x20000200,bytes([mode]))
    em.mem_write(0x2000020f+mode,b"\x02")
    em.mem_write(0x20000149,b"\x05")
    em.mem_write(0x2000009c,(15).to_bytes(4,"little"))
    call(0x9410)
    assert em.mem_read(0x20000a94,1)[0]==0
    em.mem_write(0x2000009c,(16).to_bytes(4,"little"))
    if mode in (4,8,9,12):
        call(0x9410,0x0800cb7c)
        assert em.mem_read(0x20000a94,1)[0]==16
    else:
        call(0x9410)
        assert em.mem_read(0x20000a94,1)[0]==0
print("Wave and Drops scheduler renders at 16 ms; Constellations keep their prior cadence")

em,call=setup()
em.mem_write(0x20000200,b"\x0b")
em.mem_write(0x2000021a,b"\x02")
press(em,call,0)
counts=[]
for t in (0,105,210,315,420,525):
    em.mem_write(0x2000002c,t.to_bytes(4,"little"))
    call(0x8e30)
    frame=em.mem_read(0x20000a94,96)
    counts.append(sum(frame[i]!=16 for i in leds))
assert counts[0]==1 and counts[-1]>1 and sorted(counts)==counts
print(f"Constellation spreads gradually: {counts} lit keys over 525 ms")

# Sample actual RGB output at the scheduled frame boundaries.
for mode in (9,12):
    em,call=setup()
    call(0xa468)
    em.mem_write(0x20000200,bytes([mode]))
    em.mem_write(0x20000149,b"\x05")
    press(em,call,0)
    samples=[]
    for time in (0,16,32,48):
        em.mem_write(0x2000002c,time.to_bytes(4,"little"))
        em.mem_write(0x2000009c,(16).to_bytes(4,"little"))
        call(0x9410,0x0800cb7c)
        samples.append(em.mem_read(0x20000bb4,1)[0])
        em.reg_write(UC_ARM_REG_SP,0x20008000)
    assert samples[0]==16 and samples[-1]>samples[0]
    assert samples==sorted(set(samples))
    print(f"Mode {mode}: red channel at 0, 16, 32, 48 ms: {samples}")
