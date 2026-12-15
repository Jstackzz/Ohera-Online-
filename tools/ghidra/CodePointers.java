// Post-script: every aligned word in .rodata/.data (and literal words in .text that are not code)
// that points at undefined bytes in .text is taken as a function pointer (vtables, callback tables):
// disassemble there (Thumb when bit 0 is set) and create a function. Repeats until nothing new.
//@category OPFG
import ghidra.app.cmd.disassemble.ArmDisassembleCommand;
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.address.AddressSet;
import ghidra.program.model.listing.Listing;
import ghidra.program.model.mem.Memory;
import ghidra.program.model.mem.MemoryBlock;

public class CodePointers extends GhidraScript {
    @Override
    public void run() throws Exception {
        Memory mem = currentProgram.getMemory();
        Listing l = currentProgram.getListing();
        MemoryBlock text = mem.getBlock(".text");
        long t0 = text.getStart().getOffset(), t1 = text.getEnd().getOffset();
        int made = 0;
        for (String bn : new String[] { ".rodata", ".data" }) {
            MemoryBlock b = mem.getBlock(bn);
            byte[] buf = new byte[(int) b.getSize()];
            b.getBytes(b.getStart(), buf);
            for (int i = 0; i + 4 <= buf.length; i += 4) {
                long v = (buf[i] & 0xFFL) | (buf[i + 1] & 0xFFL) << 8 | (buf[i + 2] & 0xFFL) << 16 | (buf[i + 3] & 0xFFL) << 24;
                boolean thumb = (v & 1) != 0;
                long tgt = v & ~1L;
                if (tgt < t0 || tgt > t1 || (!thumb && (tgt & 3) != 0)) continue;
                Address ta = toAddr(tgt);
                if (l.getFunctionAt(ta) != null) continue;
                if (l.getInstructionContaining(ta) != null && l.getInstructionAt(ta) == null) continue;
                if (l.getDefinedDataContaining(ta) != null) continue;
                if (l.getInstructionAt(ta) == null) {
                    // only accept a plausible prologue: ARM push/stmdb with lr, or any defined flow start
                    int w = mem.getInt(ta);
                    boolean ok;
                    if (thumb) { int h = mem.getShort(ta) & 0xFFFF; ok = (h & 0xFF00) == 0xB500 || (h & 0xFF00) == 0xB400 || h == 0x4770 || (h & 0xF800) == 0x4800; }
                    else ok = (w & 0xFFFF4000) == 0xE92D4000 || (w >>> 28) == 0xE;
                    if (!ok) continue;
                    ArmDisassembleCommand cmd = new ArmDisassembleCommand(ta, new AddressSet(ta, text.getEnd()), thumb);
                    cmd.applyTo(currentProgram, monitor);
                }
                if (l.getInstructionAt(ta) != null && createFunction(ta, null) != null) made++;
            }
        }
        println("CodePointers: created " + made + " functions");
    }
}
