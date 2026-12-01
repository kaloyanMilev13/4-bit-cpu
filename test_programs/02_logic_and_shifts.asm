; Tests MOV, AND, XOR, NOT, SHL, SHR, CMP and JZ.
; Expected final registers: R0=5, R1=12, R2=5, R3=5.
; Final display=05, final Z=1. Display=14 at halt means failure.
; Follow the comments to find the first incorrect intermediate result.

LDI R0, 0b1010     ; 10
LDI R1, 0b1100     ; 12
MOV R2, R0         ; R2=10; R0 must stay 10.
AND R2, R1         ; 1010 AND 1100 = 1000 = 8.
XOR R2, R0         ; 1000 XOR 1010 = 0010 = 2.
NOT R2             ; Invert FOUR bits: 0010 becomes 1101 = 13.
SHL R2             ; 1101 << 1 becomes 1010 = 10 (discard top bit).
SHR R2             ; Logical right shift: 1010 becomes 0101 = 5.
LDI R3, 5
CMP R2, R3         ; Z=1; R2 must remain 5, not become zero.
JZ passed
LDI R0, 14         ; Failure marker.
HLT

passed: MOV R0, R2 ; Publish the result without changing comparison flags.
HLT
