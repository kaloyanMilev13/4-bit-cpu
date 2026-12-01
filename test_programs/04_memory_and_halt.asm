; Tests STORE from ALL four registers, LOAD, address separation, and HLT.
; All locations read here are written first; no initial RAM state is assumed.
; Expected RAM: [0]=1, [1]=6, [14]=10, [15]=15.
; Expected final registers: R0=15, R1=10, R2=6, R3=1.
; Expected display writes: 01,06,10,15,15,10,06,01. Final display=01.
; STORE must use RD's value (REG_BANK.A with your RD->RA wiring).
; Keep clocking after HLT: registers and display must stay unchanged.

LDI R0, 1
LDI R1, 6
LDI R2, 10
LDI R3, 15
STORE R0, [0]
STORE R1, [1]
STORE R2, [14]
STORE R3, [15]
LOAD R0, [15]
LOAD R1, [14]
LOAD R2, [1]
LOAD R3, [0]
HLT
LDI R0, 14         ; MUST NEVER EXECUTE. If R0 becomes 14, HLT failed.
HLT
