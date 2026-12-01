; Tests JC both NOT taken and taken, and unsigned addition wraparound.
; Expected final registers: R0=0, R1=1, R2=0, R3=10 (after reset).
; Final display=10, Z=1, C=1, N=0, V=0.
; Final display=14 means a carry branch behaved incorrectly.

LDI R0, 0
LDI R1, 1
ADD R0, R1         ; 0+1=1: C must be 0.
JC failed          ; Must NOT jump here.
LDI R0, 15
ADD R0, R1         ; 15+1=16: low four bits are 0, C=1, Z=1.
JC passed          ; Must jump here.

failed: LDI R3, 14
HLT

passed: LDI R3, 10 ; LDI must preserve the carry and zero flags.
HLT
