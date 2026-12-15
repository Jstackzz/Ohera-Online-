// Dumps the disassembly listing of .text as text, grouped by 64 KiB of address, to <out>/asm/<hi16>.s
// (NOT for git). One line per code unit: address, bytes, instruction or data, resolved references.
// Lines of function entries are preceded by "; FUN <addr> <name>".
// Args: <out dir>
//@category OPFG
import java.io.File;
import java.io.PrintWriter;

import ghidra.app.script.GhidraScript;
import ghidra.program.model.listing.CodeUnit;
import ghidra.program.model.listing.CodeUnitIterator;
import ghidra.program.model.listing.Function;
import ghidra.program.model.listing.Instruction;
import ghidra.program.model.mem.MemoryBlock;
import ghidra.program.model.symbol.Reference;

public class ExportAsm extends GhidraScript {
    @Override
    public void run() throws Exception {
        File out = new File(getScriptArgs()[0], "asm");
        out.mkdirs();
        MemoryBlock text = currentProgram.getMemory().getBlock(".text");
        CodeUnitIterator it = currentProgram.getListing().getCodeUnits(
            new ghidra.program.model.address.AddressSet(text.getStart(), text.getEnd()), true);
        long cur = -1; PrintWriter pw = null;
        while (it.hasNext()) {
            CodeUnit cu = it.next();
            long a = cu.getAddress().getOffset();
            if ((a >> 16) != cur) {
                if (pw != null) pw.close();
                cur = a >> 16;
                pw = new PrintWriter(new File(out, String.format("%04X.s", cur)), "UTF-8");
            }
            Function f = getFunctionAt(cu.getAddress());
            if (f != null) pw.println("; FUN " + cu.getAddress() + " " + f.getName());
            StringBuilder sb = new StringBuilder();
            sb.append(cu.getAddress()).append("  ");
            if (cu instanceof Instruction) {
                for (byte x : cu.getBytes()) sb.append(String.format("%02X", x));
                sb.append("  ").append(cu.toString());
                for (Reference r : cu.getReferencesFrom()) sb.append(" ->").append(r.getToAddress());
            } else {
                int n = Math.min(cu.getLength(), 8);
                byte[] b = new byte[n];
                currentProgram.getMemory().getBytes(cu.getAddress(), b);
                for (byte x : b) sb.append(String.format("%02X", x));
                sb.append("  ").append(cu.toString());
            }
            pw.println(sb);
        }
        if (pw != null) pw.close();
    }
}
