// Dumps the analysed program into a greppable working set (NOT for git: it is decompiled game code):
//   <out>/funcs.tsv    entry, size, thumb, name, number of callers
//   <out>/calls.tsv    caller entry, call site, callee entry
//   <out>/datarefs.tsv function entry, from address, to address, reference type (targets outside .text, and
//                      pointers to functions taken as data)
//   <out>/decomp/<hi16>.c   decompiled C of every function, grouped by 64 KiB of address
// Args: <out dir> [nodecomp]
//@category OPFG
import java.io.File;
import java.io.PrintWriter;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.TreeMap;

import ghidra.app.decompiler.DecompInterface;
import ghidra.app.decompiler.DecompileOptions;
import ghidra.app.decompiler.DecompileResults;
import ghidra.app.decompiler.parallel.DecompileConfigurer;
import ghidra.app.decompiler.parallel.DecompilerCallback;
import ghidra.app.decompiler.parallel.ParallelDecompiler;
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.Function;
import ghidra.program.model.listing.FunctionIterator;
import ghidra.program.model.listing.Instruction;
import ghidra.program.model.listing.Program;
import ghidra.program.model.mem.MemoryBlock;
import ghidra.program.model.symbol.Reference;
import ghidra.util.task.TaskMonitor;

public class ExportAll extends GhidraScript {
    @Override
    public void run() throws Exception {
        String[] a = getScriptArgs();
        File out = new File(a[0]);
        boolean decomp = !(a.length > 1 && a[1].equals("nodecomp"));
        new File(out, "decomp").mkdirs();
        MemoryBlock text = currentProgram.getMemory().getBlock(".text");
        List<Function> funcs = new ArrayList<>();
        try (PrintWriter pf = new PrintWriter(new File(out, "funcs.tsv"), "UTF-8");
             PrintWriter pc = new PrintWriter(new File(out, "calls.tsv"), "UTF-8");
             PrintWriter pd = new PrintWriter(new File(out, "datarefs.tsv"), "UTF-8")) {
            FunctionIterator it = currentProgram.getFunctionManager().getFunctions(true);
            while (it.hasNext()) {
                Function f = it.next();
                funcs.add(f);
                boolean thumb = false;
                try {
                    thumb = currentProgram.getProgramContext().getRegisterValue(
                        currentProgram.getRegister("TMode"), f.getEntryPoint()).getUnsignedValue().intValue() == 1;
                } catch (Exception e) { }
                int ncall = 0;
                for (Reference r : getReferencesTo(f.getEntryPoint())) if (r.getReferenceType().isCall()) ncall++;
                pf.printf("%08X\t%X\t%d\t%s\t%d%n", f.getEntryPoint().getOffset(), f.getBody().getNumAddresses(),
                    thumb ? 1 : 0, f.getName(), ncall);
                for (Instruction ins : currentProgram.getListing().getInstructions(f.getBody(), true)) {
                    for (Reference r : ins.getReferencesFrom()) {
                        Address to = r.getToAddress();
                        if (!to.isMemoryAddress()) continue;
                        if (r.getReferenceType().isCall()) {
                            pc.printf("%08X\t%08X\t%08X%n", f.getEntryPoint().getOffset(), ins.getAddress().getOffset(), to.getOffset());
                        } else if (!text.contains(to) || (r.getReferenceType().isData() && getFunctionAt(to) != null)) {
                            pd.printf("%08X\t%08X\t%08X\t%s%n", f.getEntryPoint().getOffset(), ins.getAddress().getOffset(),
                                to.getOffset(), r.getReferenceType().getName());
                        }
                    }
                }
            }
        }
        println("ExportAll: " + funcs.size() + " functions");
        if (!decomp) return;
        final Map<Long, String> results = java.util.Collections.synchronizedMap(new TreeMap<>());
        DecompilerCallback<Void> cb = new DecompilerCallback<Void>(currentProgram, new DecompileConfigurer() {
            public void configure(DecompInterface d) {
                DecompileOptions o = new DecompileOptions();
                d.setOptions(o);
                d.toggleCCode(true);
                d.toggleSyntaxTree(false);
                d.setSimplificationStyle("decompile");
            }
        }) {
            @Override
            public Void process(DecompileResults r, TaskMonitor m) throws Exception {
                Function f = r.getFunction();
                String c = r.decompileCompleted() ? r.getDecompiledFunction().getC() : ("/* decompile failed: " + r.getErrorMessage() + " */\n");
                results.put(f.getEntryPoint().getOffset(), "// FUN " + String.format("%08X", f.getEntryPoint().getOffset()) + " " + f.getName() + "\n" + c);
                return null;
            }
        };
        cb.setTimeout(60);
        ParallelDecompiler.decompileFunctions(cb, funcs, monitor);
        cb.dispose();
        long cur = -1; PrintWriter pw = null;
        for (Map.Entry<Long, String> e : results.entrySet()) {
            long hi = e.getKey() >> 16;
            if (hi != cur) { if (pw != null) pw.close(); pw = new PrintWriter(new File(out, String.format("decomp/%04X.c", hi)), "UTF-8"); cur = hi; }
            pw.println(e.getValue());
        }
        if (pw != null) pw.close();
        println("ExportAll: decompiled " + results.size());
    }
}
