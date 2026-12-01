; Tests signed overflow and subtraction at the four-bit boundaries.
; Step slowly and inspect flags just after each ADD or SUB writes its result.
; N is the sign flag (labelled S on your test panel).
; Decimal displays show UNSIGNED 0..15; signed interpretation is -8..7.
; Expected final registers: R0=7, R1=1, R2=0, R3=0 (after reset).
; Final display=07. Final Z=0, N=0, V=1.
; This test does not assert subtraction C: borrow conventions can differ.

LDI R0, 7
LDI R1, 1
ADD R0, R1         ; 7+1=8: bits 1000. Z=0, C=0, N=1, V=1.
SUB R0, R1         ; Bits 1000-0001=0111: display 7, Z=0, N=0, V=1.
LDI R0, 0
SUB R0, R1         ; 0-1=-1: bits 1111, display 15, Z=0, N=1, V=0.
ADD R0, R1         ; -1+1=0: display 0, Z=1, C=1, N=0, V=0.
LDI R0, 8
SUB R0, R1         ; Signed -8-1 overflows to +7: N=0, V=1.
HLT
