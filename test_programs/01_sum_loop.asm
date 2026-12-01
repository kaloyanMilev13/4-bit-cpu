; START HERE: calculate 5 + 4 + 3 + 2 + 1, then save and reload the answer.
; Load this program's .hex into program ROM and reset before running.
; This fits in 15 ROM slots but executes 28 instructions, including HLT.
; Expected final registers: R0=15, R1=0, R2=15, R3=15.
; Expected RAM[15]=15. Final display=15. Final Z=1 from equal CMP.
; A final display of 14 means the comparison failed.
; Watch the display only after writes; it also shows loop-counter writes.

LDI R0, 0          ; Running total.
LDI R1, 5          ; Countdown: 5, 4, 3, 2, 1.
LDI R2, 1          ; Amount to subtract from the countdown.

loop: ADD R0, R1   ; Totals: 5, 9, 12, 14, 15.
SUB R1, R2         ; Countdown: 4, 3, 2, 1, 0. Updates Z.
JZ done            ; Taken only when the countdown reaches zero.
JMP loop           ; A backward jump exercises repeated execution.

done: STORE R0, [15]
LOAD R3, [15]      ; Read the total back into a different register.
CMP R3, R0         ; Must be equal; neither register should change.
JZ passed
LDI R3, 14         ; Failure marker.
HLT

passed: MOV R2, R3 ; Final displayed value should be 15.
HLT
