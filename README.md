# 4-bit CPU in Logisim-evolution

A small CPU built in Logisim-evolution, with a custom instruction set, a Python assembler, and a test panel that displays results as decimal numbers.

The project explores how individual digital circuits become a working processor: gates and multiplexers form arithmetic and logic units, latches and flip-flops form registers, and a control unit coordinates instruction execution. The CPU runs programs from ROM and can read and write a separate data RAM.

## Features

- 4-bit datapath with four general-purpose registers: **R0–R3**.
- **16 instructions**, encoded as 12-bit words.
- **16-word program ROM** and **16 × 4-bit data RAM**.
- Arithmetic, bitwise logic, shifts, comparisons, memory access, and conditional jumps.
- Zero, carry, negative/sign, and signed-overflow flags.
- A clock and reset interface.
- An output register and two decimal digits showing **00–15**.
- A commented Python assembler with labels and error reporting.
- Five test programs covering every opcode.

## Start here

Use **Logisim-evolution 5.0.0**, the version recorded in the circuit files. Python 3 is needed only if you want to assemble or modify programs; ready-to-load hex images are included.

1. Download or clone the whole repository. Keep the directory structure intact: the CPU loads its modules through relative library paths.
2. Open **[CPU_HAL.circ](CPU_HAL.circ)** in Logisim-evolution.
3. Select its **`CPU_TEST`** circuit. This is the complete test panel with a clock, reset input, flag LEDs, and decimal displays.
4. Open the **program ROM component inside the CPU's `ROM_PRGR` module** and use **Load Image…** to load [program.hex](program.hex).
5. Assert `RESET` by setting it to **1**, then release it back to **0**.
6. Step the clock manually or enable clock ticks. An instruction takes multiple clock phases, so one tick does not necessarily mean one completed instruction.

There are two different ROMs in the test setup. Load instructions into the **12-bit program ROM**, not the **8-bit display-conversion ROM** beside the digits.

If you edit the program ROM by opening its standalone library file, save it and reload the CPU project so it uses the updated contents.

The example program loads 3 and 5, adds them, and halts. With the output register, the displays should show **00 → 03 → 05 → 08** and hold the final value.

## Architecture

| Module | Purpose |
|---|---|
| Program counter | Holds a 4-bit instruction address; increments or loads a jump target |
| Program ROM | Supplies a 12-bit instruction at the current address |
| Instruction register | Holds the instruction and exposes its opcode, register fields, and immediate value |
| Control unit | Sequences execution and generates write enables, ALU selection, and jump controls |
| Register bank | Stores R0–R3, provides two read ports and one write port |
| ALU | Performs arithmetic, logic, shifts, and comparisons |
| Flags register | Remembers the flags from instructions that update them |
| Data RAM | Stores sixteen 4-bit values |
| Writeback multiplexer | Selects an ALU result, immediate value, or RAM value to write to a register |
| Output register | Captures the writeback value when a register write occurs |

```mermaid
flowchart LR
    PC[Program counter] --> ROM[Program ROM]
    ROM --> IR[Instruction register]
    IR --> CU[Control unit]
    IR -->|Register selection| REGS[Register bank]
    REGS --> ALU[ALU]
    ALU --> WB[Writeback MUX]
    IR -->|Immediate| WB
    RAM[Data RAM] --> WB
    REGS -->|Store data| RAM
    WB --> REGS
    WB --> OUT[Output register]
    OUT --> DISPLAY[Decimal displays]
    ALU --> FLAGS[Flags register]
    FLAGS --> CU
    CU -->|Jump control| PC
    IR -->|Jump target| PC
```

The diagram shows the main data paths. Clock, reset, memory-address wiring, and most control signals are omitted for clarity.

### CPU interface

| Signal | Direction | Width | Meaning |
|---|---|---|---|
| `CLK` | Input | 1 bit | Clock |
| `RESET` | Input | 1 bit | Resets CPU state; release before execution |
| `OUTPUT` | Output | 4 bits | Last value written through the register writeback path |
| `Z` | Output | 1 bit | Zero flag |
| `C` | Output | 1 bit | Carry/borrow status from the ALU |
| `N` | Output | 1 bit | Sign bit; labelled **S** on the test panel |
| `V` | Output | 1 bit | Signed overflow |

The output is a debugging view of register writes, not a dedicated `OUT` instruction. Loading an immediate or updating a loop counter also changes the display. Instructions that do not write a register leave the displayed value unchanged.

`HLT` stops program execution; it does not need to stop the external clock or freeze every combinational signal. The output register holds the last committed result even if the ALU's live output changes.

## Instruction set

`rd` and `rs` are registers R0–R3. Immediate values and memory addresses are **0–15**. Arithmetic results are limited to four bits.

| Opcode | Assembly | Operation | Updates flags? |
|---|---|---|---|
| `0` | `HLT` | Halt execution | No |
| `1` | `LDI rd, imm` | `rd = imm` | No |
| `2` | `MOV rd, rs` | `rd = rs` | No |
| `3` | `ADD rd, rs` | `rd = rd + rs` | Yes |
| `4` | `SUB rd, rs` | `rd = rd - rs` | Yes |
| `5` | `AND rd, rs` | Bitwise AND | Yes |
| `6` | `XOR rd, rs` | Bitwise XOR | Yes |
| `7` | `NOT rd` | Invert all four bits | Yes |
| `8` | `SHL rd` | Shift left by one bit | Yes |
| `9` | `SHR rd` | Logical shift right by one bit | Yes |
| `A` | `CMP rd, rs` | Compare without writing a register | Yes |
| `B` | `LOAD rd, [imm]` | `rd = RAM[imm]` | No |
| `C` | `STORE rd, [imm]` | `RAM[imm] = rd` | No |
| `D` | `JMP target` | Unconditional jump | No |
| `E` | `JZ target` | Jump if `Z = 1` | No |
| `F` | `JC target` | Jump if `C = 1` | No |

The original design table is in [instructions.ods](instructions.ods). It describes an 8-bit jump-address field; the current CPU uses only **4-bit targets**, through `IMM4 → PC_IN`. Its `ADDRS8` output is not used for jumps.

### Instruction encoding

Each instruction occupies one 12-bit ROM word:

```text
Bits:    11          8  7     6  5     4  3          0
         +------------+--------+--------+------------+
         |   opcode   |   RD   |   RS   |    IMM4    |
         +------------+--------+--------+------------+
```

Unused fields are zero. Jumps use the opcode and the low four address bits, with bits 7–4 set to zero.

For example, `LDI R1, 5` becomes **`145`** in hexadecimal: opcode `1`, register fields `4`, immediate `5`.

### Reading the flags

The displays show **unsigned decimal values from 0 to 15**. Signed four-bit numbers instead range from **−8 to +7**.

For example, `3 + 5` produces the bits `1000`. The display shows **08**, but those same bits represent **−8** when interpreted as signed. The sign flag and signed-overflow flag therefore light up. That is expected; the unsigned addition has not exceeded 15.

Use `Z` after a comparison for equality. For carry tests, the included program uses addition so the expected carry behavior is unambiguous.

## Writing and assembling a program

The assembler uses only Python's standard library. No packages need to be installed.

Save assembly in a text file:

```asm
; Add two numbers and stop.
LDI R0, 3
LDI R1, 5
ADD R0, R1
HLT
```

From the repository directory, run:

```bash
python3 assembler.py program.asm
```

This creates `program.hex` beside the source and prints an address/hex/instruction listing. To choose another output filename:

```bash
python3 assembler.py program.asm -o result.hex
```

The output uses Logisim's `v2.0 raw` format. Each instruction is written as three hexadecimal digits, and unused ROM slots are filled with `HLT` (`000`). Load the file into the program ROM; Logisim does not execute assembly text directly.

The assembler supports:

- Uppercase or lowercase instruction and register names.
- Decimal (`12`), hexadecimal (`0xC`), and binary (`0b1100`) numbers.
- Comments beginning with `;`.
- Labels for forward and backward jumps.
- Error messages for invalid operands, undefined labels, and programs that exceed the ROM capacity.

Labels name instruction addresses and do not occupy ROM space:

```asm
LDI R0, 3
LDI R1, 1
loop: SUB R0, R1
JZ done
JMP loop
done: HLT
```

See [assembler.py](assembler.py) for the full syntax and commented implementation.

## Test programs

Load one image at a time and reset before each test. The matching `.asm` file contains intermediate results and checks. Each program fits in the 16-word ROM; loops can execute more than 16 instructions over time.

| Test | Source | ROM image | Expected final display |
|---|---|---|---|
| Sum 5+4+3+2+1; loops, memory, comparison | [Assembly](test_programs/01_sum_loop.asm) | [Hex](test_programs/01_sum_loop.hex) | `15` |
| MOV, AND, XOR, NOT, shifts, comparison | [Assembly](test_programs/02_logic_and_shifts.asm) | [Hex](test_programs/02_logic_and_shifts.hex) | `05` |
| Carry clear/set and both JC outcomes | [Assembly](test_programs/03_carry_branches.asm) | [Hex](test_programs/03_carry_branches.hex) | `10` |
| All four registers, RAM addresses, halt | [Assembly](test_programs/04_memory_and_halt.asm) | [Hex](test_programs/04_memory_and_halt.hex) | `01` |
| Signed overflow and subtraction boundaries | [Assembly](test_programs/05_signed_overflow.asm) | [Hex](test_programs/05_signed_overflow.hex) | `07` |

For example, rebuild the first test with:

```bash
python3 assembler.py test_programs/01_sum_loop.asm
```

The tests cover all 16 opcodes and have been run successfully in the project. They are functional checks, not exhaustive verification of every input and timing condition. Inspect registers, RAM, and intermediate flags as well as the final display.

## Repository layout

```text
CPU_HAL.circ        Complete test project: CPU_4BIT and CPU_TEST
CPU.circ            Separate CPU integration project
assembler.py        Assembly-to-ROM-image translator
program.asm         Small addition example
program.hex         Assembled addition example
instructions.ods    Instruction-set design table
test_programs/      Commented tests and assembled ROM images
ALU/               ALU modules and alternative versions
CONTROL_UNIT/      Instruction decoding and execution sequencing
REGISTERS/         Latches, flip-flops, register bank, PC, IR, and flags
MEMORY/            Program ROM and data RAM
MUXES/             Multiplexer circuits
OPERATIONS/        Arithmetic building blocks
LOGIC_UNITS/       Comparators and shifters
GATES/             Four-bit logic building blocks
```

**Use `CPU_HAL.circ` for the display-based tests.** Its `CPU_4BIT` is a local circuit, not a live reference to the separate `CPU.circ` file. Editing one does not automatically update the other.

## Current limits

- Four-bit data values; larger arithmetic results wrap to four bits.
- Sixteen program locations and sixteen data-memory locations.
- No keyboard input, serial interface, or dedicated input/output instructions.
- The output panel shows the most recent register write, rather than a permanently selected register.
- Several earlier building-block and ALU versions remain in the repository; the test project selects its dependencies through its library references.
