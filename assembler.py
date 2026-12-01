#!/usr/bin/env python3
"""A small assembler for this project's 4-bit CPU (Python 3, no dependencies).

GETTING STARTED
    1. Save these four lines in a text file called program.asm:

           LDI R0, 3
           LDI R1, 5
           ADD R0, R1
           HLT

    2. Run: python3 assembler.py program.asm
    3. Load program.hex into the actual Logisim ROM using Load Image.

INSTRUCTIONS (from instructions.ods)
    HLT                 Stop.
    LDI   rd, value     Put a number from 0 to 15 into rd.
    MOV   rd, rs        Copy rs into rd.
    ADD   rd, rs        Add rs to rd.
    SUB   rd, rs        Subtract rs from rd.
    AND   rd, rs        Bitwise AND.
    XOR   rd, rs        Bitwise XOR.
    NOT   rd            Invert rd's four bits.
    SHL   rd            Shift rd left by one bit.
    SHR   rd            Shift rd right by one bit.
    CMP   rd, rs        Compare; update flags without writing a register.
    LOAD  rd, [address] Read memory into rd.
    STORE rd, [address] Write rd into memory (the sheet specifies RD, not RS).
    JMP   target        Jump unconditionally.
    JZ    target        Jump if the zero flag is set.
    JC    target        Jump if the carry flag is set.

    Registers: R0, R1, R2, R3. Commas are required between two operands.
    Numbers: decimal 12, hexadecimal 0xC, or binary 0b1100.
    Comments start with a semicolon. Names are case-insensitive.
    A label names an instruction address, for example:

           loop: ADD R0, R1
                 JMP loop

ENCODING
    Each ROM word is 12 bits: opcode[11:8], RD[7:6], RS[5:4], IMM4[3:0].
    For this CPU, jumps use opcode[11:8] and ADDR4[3:0]; bits 7:4 are zero.
    The jump address travels through INSTR_REG.IMM4 to PROGRAM_COUNTER.PC_IN.
    The 4-bit program counter addresses 16 ROM slots, so programs may contain
    at most 16 instructions and jump targets must be 0..15. Larger addresses
    are rejected. The instruction sheet's ADDR8 field is unused in this design.

    This translates the instruction sheet; it does not simulate or repair
    the CPU. STORE requires the CPU's memory input to receive register RD.
"""

import argparse
from pathlib import Path
import re


# These are instruction opcodes, NOT the ALU selection codes in the sheet.
OPCODES = {
    "HLT": 0x0, "LDI": 0x1, "MOV": 0x2, "ADD": 0x3,
    "SUB": 0x4, "AND": 0x5, "XOR": 0x6, "NOT": 0x7,
    "SHL": 0x8, "SHR": 0x9, "CMP": 0xA, "LOAD": 0xB,
    "STORE": 0xC, "JMP": 0xD, "JZ": 0xE, "JC": 0xF,
}
ROM_SIZE = 16
TWO_REGISTERS = {"MOV", "ADD", "SUB", "AND", "XOR", "CMP"}
ONE_REGISTER = {"NOT", "SHL", "SHR"}
JUMPS = {"JMP", "JZ", "JC"}


def read_register(text):
    """Turn R0, R1, R2 or R3 into the number 0, 1, 2 or 3."""
    if text not in ("R0", "R1", "R2", "R3"):
        raise ValueError(f"expected R0, R1, R2 or R3, got '{text}'")
    return int(text[1])


def read_number(text, maximum):
    """Read decimal, 0x-prefixed hex, or 0b-prefixed binary."""
    try:
        if text.startswith("0X"):
            value = int(text[2:], 16)
        elif text.startswith("0B"):
            value = int(text[2:], 2)
        else:
            value = int(text, 10)
    except ValueError:
        raise ValueError(f"invalid number '{text}' (try 12, 0xC or 0b1100)") from None
    if not 0 <= value <= maximum:
        raise ValueError(f"'{text}' is out of range; use 0..{maximum}")
    return value


def collect_labels(source):
    """Pass 1: remove comments and find the ROM address of each label."""
    labels = {}
    instructions = []

    for line_number, original_line in enumerate(source.splitlines(), start=1):
        line = original_line.split(";", 1)[0].strip().upper()
        if not line:
            continue

        if ":" in line:
            label, line = line.split(":", 1)
            label = label.strip()
            line = line.strip()
            if not re.fullmatch(r"[A-Z_][A-Z0-9_]*", label):
                raise ValueError(f"line {line_number}: invalid label '{label}'")
            if label in labels:
                raise ValueError(f"line {line_number}: duplicate label '{label}'")
            if len(instructions) >= ROM_SIZE:
                raise ValueError(f"line {line_number}: label is outside ROM addresses 0..15")
            labels[label] = len(instructions)

        if line:
            if len(instructions) >= ROM_SIZE:
                raise ValueError(f"line {line_number}: the ROM only holds 16 instructions")
            instructions.append((line_number, line))

    if not instructions:
        raise ValueError("the source contains no instructions")
    return labels, instructions


def encode_instruction(line, labels):
    """Pass 2's main job: translate one instruction into a 12-bit integer."""
    parts = line.split(maxsplit=1)
    mnemonic = parts[0]
    if mnemonic not in OPCODES:
        raise ValueError(f"unknown instruction '{mnemonic}'")

    # Split at commas, so 'ADD R0, R1' has exactly two operands.
    operands = []
    if len(parts) == 2:
        operands = [operand.strip() for operand in parts[1].split(",")]
    if mnemonic == "HLT":
        expected = 0
    elif mnemonic in ONE_REGISTER or mnemonic in JUMPS:
        expected = 1
    else:
        expected = 2
    if len(operands) != expected or any(not operand for operand in operands):
        raise ValueError(f"{mnemonic} needs {expected} operand(s); separate operands with commas")

    opcode = OPCODES[mnemonic]
    rd = 0
    rs = 0
    immediate = 0

    if mnemonic in JUMPS:
        target = operands[0]
        if target in labels:
            address = labels[target]
        elif re.fullmatch(r"[A-Z_][A-Z0-9_]*", target):
            raise ValueError(f"unknown label '{target}'")
        else:
            address = read_number(target, ROM_SIZE - 1)
        # The 4-bit target occupies bits 3:0. Bits 7:4 stay zero.
        return (opcode << 8) | address

    if mnemonic in TWO_REGISTERS:
        rd = read_register(operands[0])
        rs = read_register(operands[1])
    elif mnemonic in ONE_REGISTER:
        rd = read_register(operands[0])
    elif mnemonic == "LDI":
        rd = read_register(operands[0])
        immediate = read_number(operands[1], 15)
    elif mnemonic in ("LOAD", "STORE"):
        rd = read_register(operands[0])
        address = operands[1]
        if not (address.startswith("[") and address.endswith("]")):
            raise ValueError(f"{mnemonic} needs an address in brackets, for example [5]")
        immediate = read_number(address[1:-1].strip(), 15)

    # Move each field into its own bit positions, then combine the fields.
    # For example: LDI R1, 5 becomes 0x100 | 0x040 | 0x005 = 0x145.
    return (opcode << 8) | (rd << 6) | (rs << 4) | immediate


def assemble(source):
    """Return machine words and a readable address/hex/source listing."""
    labels, instructions = collect_labels(source)
    words = []
    listing = []
    for address, (line_number, line) in enumerate(instructions):
        try:
            word = encode_instruction(line, labels)
        except ValueError as error:
            raise ValueError(f"line {line_number}: {error}") from None
        words.append(word)
        listing.append(f"{address:02X}  {word:03X}  {line}")
    return words, listing


def main():
    parser = argparse.ArgumentParser(
        description="Assemble a 4-bit CPU program into a Logisim ROM image.",
        epilog="Example: python3 assembler.py program.asm -o program.hex\n"
               "See this script's opening comment for the instruction reference.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("source", type=Path, help="assembly text file, for example program.asm")
    parser.add_argument("-o", "--output", type=Path, help="output .hex file (default: source name with .hex)")
    args = parser.parse_args()
    output = args.output if args.output else args.source.with_suffix(".hex")

    try:
        if output.suffix.lower() != ".hex":
            raise ValueError("output filename must end in .hex")
        if output.resolve() in (args.source.resolve(), Path(__file__).resolve()):
            raise ValueError("output must not overwrite the source or assembler")
        source = args.source.read_text(encoding="utf-8-sig")
        words, listing = assemble(source)

        # Fill unused ROM addresses with HLT (000), not random instructions.
        padded_words = words + [0] * (ROM_SIZE - len(words))
        image = "v2.0 raw\n" + " ".join(f"{word:03x}" for word in padded_words) + "\n"
        output.write_text(image, encoding="ascii")
    except (OSError, UnicodeError, ValueError) as error:
        parser.exit(1, f"Error: {error}\n")

    print("Address  Hex  Instruction")
    print("\n".join(listing))
    print(f"\nWrote {len(words)} instruction(s) to {output} (unused addresses contain HLT).")


if __name__ == "__main__":
    main()
