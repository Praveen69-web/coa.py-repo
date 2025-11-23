#!/usr/bin/env python3
"""
Simple CPU + Stack Simulator (corrected)
- Registers: R0..R7 (general-purpose)
- SP: stack pointer (points to next free slot; stack grows downward)
- PC: program counter (index into program list)
- Memory: word-addressable list (used for stack and simple storage)
- Instructions: MOV, ADD, SUB, PUSH, POP, CALL, RET, PRINT, PEEK, HALT
- PEEK offset, dest  => read memory[SP + offset] into dest register WITHOUT changing SP
- After each instruction the simulator prints registers and a small view of the stack.
"""

from typing import List, Tuple, Union, Dict

Instr = Tuple[str, ...]

class SimpleCPU:
    def __init__(self, mem_size=256, num_regs=8, sp_init=None, trace_stack_depth=8):
        # General-purpose registers R0..R(num_regs-1)
        self.regs: Dict[str, int] = {f"R{i}": 0 for i in range(num_regs)}
        # Program counter
        self.PC: int = 0
        # Memory used as stack and for holding values (word indexed)
        self.memory: List[Union[int, None]] = [None] * mem_size
        # Stack pointer: if not provided, initialize to end of memory (empty stack)
        self.SP = sp_init if sp_init is not None else mem_size  # SP points to next free slot (grows downward)
        # Running state
        self.halted = False
        self.trace_stack_depth = trace_stack_depth

    # --- low-level stack primitives (stack grows downward) ---
    def push_val(self, value: int):
        """Push raw integer value onto stack."""
        if self.SP == 0:
            raise RuntimeError("Stack overflow")
        self.SP -= 1
        self.memory[self.SP] = int(value)

    def pop_val(self) -> int:
        """Pop raw integer value from stack and return it."""
        if self.SP >= len(self.memory):
            raise RuntimeError("Stack underflow")
        val = self.memory[self.SP]
        self.memory[self.SP] = None
        self.SP += 1
        if val is None:
            raise RuntimeError("Popped undefined value")
        return int(val)

    # --- register helpers ---
    def reg(self, name: str) -> int:
        if name not in self.regs:
            raise KeyError(f"Unknown register {name}")
        return self.regs[name]

    def set_reg(self, name: str, value: int):
        if name not in self.regs:
            raise KeyError(f"Unknown register {name}")
        self.regs[name] = int(value)

    # --- instruction implementations ---
    def instr_MOV(self, dest: str, src: str):
        """MOV dest, src  -- copy register or immediate into dest"""
        if src.startswith("#"):
            val = int(src[1:])
        else:
            val = self.reg(src)
        self.set_reg(dest, val)

    def instr_ADD(self, dest: str, src: str):
        if src.startswith("#"):
            val = int(src[1:])
        else:
            val = self.reg(src)
        self.set_reg(dest, self.reg(dest) + val)

    def instr_SUB(self, dest: str, src: str):
        if src.startswith("#"):
            val = int(src[1:])
        else:
            val = self.reg(src)
        self.set_reg(dest, self.reg(dest) - val)

    def instr_PUSH(self, src: str):
        """PUSH reg or PUSH #imm"""
        if src.startswith("#"):
            val = int(src[1:])
        else:
            val = self.reg(src)
        self.push_val(val)

    def instr_POP(self, dest: str):
        val = self.pop_val()
        self.set_reg(dest, val)

    def instr_CALL(self, target: Union[int, str]):
        """
        CALL addr
        - pushes return address (PC of next instruction) on stack
        - sets PC to target (absolute)
        """
        # push return address (next instruction)
        self.push_val(self.PC + 1)
        self.PC = int(target)
        return  # skip normal PC increment

    def instr_RET(self):
        """RET: pop return address and set PC to it"""
        ret_addr = self.pop_val()
        self.PC = int(ret_addr)
        return

    def instr_PRINT(self, operand: str):
        """PRINT Rn or PRINT #imm -> prints value to stdout (also shown in trace)"""
        if operand.startswith("#"):
            val = int(operand[1:])
        else:
            val = self.reg(operand)
        print(f">>> OUTPUT: {operand} = {val}")

    def instr_PEEK(self, offset_str: str, dest: str):
        """
        PEEK offset, dest
        Reads memory at SP+offset without changing SP.
        offset_str is a decimal string like "1".
        dest is a register name.
        """
        offset = int(offset_str)
        addr = self.SP + offset
        if not (0 <= addr < len(self.memory)):
            raise RuntimeError("PEEK out of bounds")
        val = self.memory[addr]
        if val is None:
            raise RuntimeError("PEEKed undefined value")
        self.set_reg(dest, int(val))

    def instr_HALT(self):
        self.halted = True

    # --- main run loop ---
    def run(self, program: List[Instr], max_steps=1000, verbose=True):
        """
        program: list of instructions where each instruction is a tuple, e.g. ("MOV","R0","#5")
        Labels are not used — CALL targets are numeric indices into program list.
        """
        steps = 0
        self.PC = 0
        self.halted = False

        while not self.halted and 0 <= self.PC < len(program):
            if steps >= max_steps:
                raise RuntimeError("Max steps reached")
            instr = program[self.PC]
            op = instr[0].upper()
            args = instr[1:]

            if verbose:
                print("=" * 60)
                print(f"STEP {steps:02d} | PC={self.PC} | INSTR={op} {', '.join(args)}")
            # Dispatch
            pc_advanced = True
            if op == "MOV":
                self.instr_MOV(*args)
            elif op == "ADD":
                self.instr_ADD(*args)
            elif op == "SUB":
                self.instr_SUB(*args)
            elif op == "PUSH":
                self.instr_PUSH(*args)
            elif op == "POP":
                self.instr_POP(*args)
            elif op == "CALL":
                self.instr_CALL(*args)
                pc_advanced = False
            elif op == "RET":
                self.instr_RET()
                pc_advanced = False
            elif op == "PRINT":
                self.instr_PRINT(*args)
            elif op == "PEEK":
                self.instr_PEEK(*args)
            elif op == "HALT":
                self.instr_HALT()
            else:
                raise RuntimeError(f"Unknown op {op}")

            # Print trace of registers and a small stack window
            if verbose:
                self.print_regs_and_stack()

            if pc_advanced:
                self.PC += 1
            steps += 1

        if verbose:
            print("=" * 60)
            print("Program finished.")
            self.print_regs_and_stack(full_stack=True)

    # --- pretty printers ---
    def print_regs_and_stack(self, full_stack=False):
        regs_str = " | ".join(f"{r}:{self.regs[r]}" for r in sorted(self.regs.keys()))
        print("REGISTERS:", regs_str)
        print(f"SP = {self.SP}   PC = {self.PC}")
        top = self.SP
        bottom = min(len(self.memory), self.SP + (self.trace_stack_depth if not full_stack else len(self.memory)))
        stack_slice = self.memory[top:bottom]
        if stack_slice:
            print("STACK (top -> down):")
            for i, val in enumerate(stack_slice):
                addr = top + i
                print(f"  [{addr:03}]  {val}")
        else:
            print("STACK is empty (from SP to end)")
        print()

# -------------------------
# Example program / demo
# -------------------------
def demo():
    cpu = SimpleCPU(mem_size=64, num_regs=8, trace_stack_depth=8)

    # Program demonstrate:
    # 0: MOV R0,#10
    # 1: MOV R1,#20
    # 2: PUSH R0            ; push 10
    # 3: PUSH R1            ; push 20
    # 4: CALL 9             ; call subroutine at index 9 (subroutine will read arg via PEEK)
    # 5: PRINT R2           ; print result placed by subroutine into R2
    # 6: HALT
    # ...
    # 9: PEEK 1, R2         ; read caller's argument (at SP+1) into R2
    #10: ADD R2,#5          ; R2 = R2 + 5
    #11: RET                ; pop return address and return
    program = [
        ("MOV", "R0", "#10"),   # 0
        ("MOV", "R1", "#20"),   # 1
        ("PUSH", "R0"),         # 2
        ("PUSH", "R1"),         # 3
        ("CALL", "9"),          # 4
        ("PRINT", "R2"),        # 5  <-- subroutine places result in R2
        ("HALT",),              # 6
        ("MOV", "R7", "#0"),    # 7 unused filler
        ("MOV", "R7", "#0"),    # 8 unused filler
        ("PEEK", "1", "R2"),    # 9 subroutine start: read argument (R1) which is at SP+1
        ("ADD", "R2", "#5"),    #10
        ("RET",),               #11
    ]

    cpu.run(program, verbose=True)


if __name__ == "__main__":
    demo()
