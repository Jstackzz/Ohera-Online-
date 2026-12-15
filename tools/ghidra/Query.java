// One-off questions to the analysed project without the GUI. Output goes to a file OUTSIDE git
// (it contains decompiled game code).
// Args: <out file> then any of:  d:<addr>  decompile the function containing addr
//                                x:<addr>  list references to addr
//                                a:<addr>[:n] disassemble n code units (default 40) from addr
//                                f:<addr>  create a function at addr if none (needs a writable run)
//                                t:<addr>  same as f: but Thumb
//@category OPFG
import java.io.File;
import java.io.PrintWriter;

import ghidra.app.cmd.disassemble.ArmDisassembleCommand;
import ghidra.app.decompiler.DecompInterface;
import ghidra.app.decompiler.DecompileResults;
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.CodeUnit;
import ghidra.program.model.listing.Function;
import ghidra.program.model.listing.Instruction;
import ghidra.program.model.symbol.Reference;

public class Query extends GhidraScript {
    @Override
    public void run() throws Exception {
        String[] a = getScriptArgs();
        DecompInterface di = new DecompInterface();
        di.openProgram(currentProgram);
        try (PrintWriter pw = new PrintWriter(new File(a[0]), "UTF-8")) {
            for (int i = 1; i < a.length; i++) {
                String[] p = a[i].split(":");
                Address ad = toAddr(Long.parseLong(p[1].replace("0x", ""), 16));
                switch (p[0]) {
                case "d": {
                    Function f = getFunctionContaining(ad);
                    if (f == null) { pw.println("// no function at " + ad); break; }
                    DecompileResults r = di.decompileFunction(f, 120, monitor);
                    pw.println("// FUN " + f.getEntryPoint() + " " + f.getName());
                    pw.println(r.decompileCompleted() ? r.getDecompiledFunction().getC() : "// failed: " + r.getErrorMessage());
                    break;
                }
                case "x": {
                    pw.println("// XREFS to " + ad);
                    for (Reference r : getReferencesTo(ad)) {
                        Function f = getFunctionContaining(r.getFromAddress());
                        pw.println(r.getFromAddress() + "\t" + r.getReferenceType().getName() + "\t"
                            + (f == null ? "-" : f.getEntryPoint() + " " + f.getName()));
                    }
                    break;
                }
                case "a": {
                    int n = p.length > 2 ? Integer.parseInt(p[2]) : 40;
                    pw.println("// ASM " + ad);
                    CodeUnit cu = currentProgram.getListing().getCodeUnitContaining(ad);
                    for (int k = 0; k < n && cu != null; k++) {
                        byte[] b = cu.getBytes();
                        StringBuilder sb = new StringBuilder();
                        for (byte x : b) sb.append(String.format("%02X", x));
                        String refs = "";
                        if (cu instanceof Instruction) for (Reference r : cu.getReferencesFrom()) refs += " ->" + r.getToAddress();
                        pw.println(cu.getAddress() + "  " + sb + "  " + cu.toString() + refs);
                        cu = currentProgram.getListing().getCodeUnitAfter(cu.getAddress());
                    }
                    break;
                }
                case "f":
                case "t": {
                    if (getFunctionAt(ad) == null) {
                        new ArmDisassembleCommand(ad, null, p[0].equals("t")).applyTo(currentProgram, monitor);
                        createFunction(ad, null);
                    }
                    pw.println("// function at " + ad + ": " + getFunctionAt(ad));
                    break;
                }
                default:
                    pw.println("// unknown query " + a[i]);
                }
            }
        }
        di.dispose();
    }
}
