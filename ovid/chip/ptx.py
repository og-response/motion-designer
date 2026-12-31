"""Turns the kernels into the card's own code and packs it into
studio/kernels.blood. Run it from anywhere after a change to them, with Blood's
tools in the path. A kernel is a function here that `@export` names ovid_*."""
import pathlib, re, shutil, subprocess, sys, tempfile
here = pathlib.Path(__file__).parent.resolve()
KERNELS = {"draw": 2, "shine": 3, "air": 2, "spread": 3, "nodes": 3, "finish": 5}
# What a block shares: the votes of its threads, or two lines of light.
BOARD = {"get": "[128 x i32], ptr addrspace(3) @votes", "get_number": "[3072 x i32], ptr addrspace(3) @lines"}
BOARD |= {"set": BOARD["get"], "set_number": BOARD["get_number"]}
CLANG = shutil.which("clang") or sys.exit("clang is not in the path: LLVM has it, and it has to know NVIDIA cards (nvptx64)")

# What a kernel can ask for, in the card's terms.
SHIMS = """
@votes = internal addrspace(3) global [128 x i32] undef, align 16
@lines = internal addrspace(3) global [3072 x i32] undef, align 16
declare i32 @llvm.nvvm.read.ptx.sreg.tid.x()
declare i32 @llvm.nvvm.read.ptx.sreg.ctaid.x()
declare void @llvm.nvvm.barrier.cta.sync.aligned.all(i32) convergent
declare i32 @llvm.nvvm.vote.ballot.sync(i32, i1) convergent
define internal i32 @ovid_thread() #0 { %v = call i32 @llvm.nvvm.read.ptx.sreg.tid.x()
  ret i32 %v }
define internal i32 @ovid_block() #0 { %v = call i32 @llvm.nvvm.read.ptx.sreg.ctaid.x()
  ret i32 %v }
define internal i32 @ovid_meet() #0 { call void @llvm.nvvm.barrier.cta.sync.aligned.all(i32 0)
  ret i32 0 }
define internal i32 @ovid_votes(i32 %yes) #0 { %b = icmp ne i32 %yes, 0
  %v = call i32 @llvm.nvvm.vote.ballot.sync(i32 -1, i1 %b)
  ret i32 %v }
"""
for name, kind, space in [("get", "i32", 3), ("get_number", "float", 3), ("word", "i32", 1), ("number", "float", 1), ("read_number", "float", 1)]:
    if space == 3:
        SHIMS += f"define internal {kind} @ovid_{name}(i32 %i) #0 {{ %p = getelementptr inbounds {BOARD[name]}, i32 0, i32 %i\n  %v = load {kind}, ptr addrspace(3) %p, align 4\n  ret {kind} %v }}\n"
    else:
        SHIMS += f"define internal {kind} @ovid_{name}(i64 %at, i32 %i) #0 {{ %b = inttoptr i64 %at to ptr addrspace(1)\n  %w = zext i32 %i to i64\n  %p = getelementptr inbounds i32, ptr addrspace(1) %b, i64 %w\n  %v = load {kind}, ptr addrspace(1) %p, align 4{"" if name == "read_number" else ", !invariant.load !0"}\n  ret {kind} %v }}\n"
for name, kind, space in [("set", "i32", 3), ("set_number", "float", 3), ("write", "i32", 1), ("write_number", "float", 1), ("write_byte", "i32", 1)]:
    if space == 3:
        SHIMS += f"define internal i32 @ovid_{name}(i32 %i, {kind} %v) #0 {{ %p = getelementptr inbounds {BOARD[name]}, i32 0, i32 %i\n  store {kind} %v, ptr addrspace(3) %p, align 4\n  ret i32 0 }}\n"
    elif name == "write_byte":
        SHIMS += "define internal i32 @ovid_write_byte(i64 %at, i32 %i, i32 %v) #0 { %b = inttoptr i64 %at to ptr addrspace(1)\n  %w = zext i32 %i to i64\n  %p = getelementptr inbounds i8, ptr addrspace(1) %b, i64 %w\n  %t = trunc i32 %v to i8\n  store i8 %t, ptr addrspace(1) %p, align 1\n  ret i32 0 }\n"
    else:
        SHIMS += f"define internal i32 @ovid_{name}(i64 %at, i32 %i, {kind} %v) #0 {{ %b = inttoptr i64 %at to ptr addrspace(1)\n  %w = zext i32 %i to i64\n  %p = getelementptr inbounds i32, ptr addrspace(1) %b, i64 %w\n  store {kind} %v, ptr addrspace(1) %p, align 4\n  ret i32 0 }}\n"

NAME = r'@(?:"[^"]+"|[-\w.$]+)'

def parts(folder):
    """All functions, constants, declarations and types of a build, by name."""
    bodies, rest, types = {}, {}, {}
    for f in sorted(folder.glob("*.ll")):
        body = None
        for line in f.read_text(encoding="utf-8").splitlines():
            if body is not None:
                body.append(line)
                if line == "}":
                    kept = bodies.get(name)
                    if kept is None or "available_externally" in kept[0]: bodies[name] = body
                    body = None
            elif line.startswith("define "):
                name, body = re.search(NAME, line).group(0), [line]
                if line.rstrip().endswith("}"): bodies.setdefault(name, body); body = None
            elif line.startswith("declare "): rest.setdefault(re.search(NAME, line).group(0), line)
            elif line.startswith("%"): types[line.split(" ")[0]] = line
            elif line.startswith("@"):
                name = line.split(" ")[0]
                if " external " not in line or name not in rest: rest[name] = line
    return bodies, rest, types

def plain(line):
    """Without what only the processor or a debugger wants to know."""
    line = re.sub(r", ![\w.]+ (?:!\d+|!\{[^}]*\})", "", line)
    line = re.sub(r" #\d+(?=( \{)?$)", "", line)
    return re.sub(r"\b(dso_local|hidden|uwtable|inlinehint|noinline|alwaysinline|cold) ", "", line.replace(") alwaysinline", ")").replace(") inlinehint", ")").replace(") noinline", ")"))

def module(folder):
    bodies, rest, types = parts(folder)
    out, seen, todo = [], set(), []
    for k, n in KERNELS.items():
        name = next(x for x in bodies if f"ovid_chip.{k}$" in x)
        todo.append(name)
        args = ", ".join(f"i64 %a{i}" for i in range(n))
        out.append(f"define ptx_kernel void @{k}({args}) #1 {{ %v = call fastcc i8 {name}({args})\n  ret void }}")
    used = set()
    while todo:
        name = todo.pop()
        if name in seen: continue
        seen.add(name)
        if name in bodies:
            # A kernel has nobody to tell what went wrong: it must not go wrong.
            body = [plain(x) for x in bodies[name] if not re.search(r"call .*@__blood_(trap|blame)", x)]
            body[0] = re.sub(r"^define (?:available_externally |internal |hidden |linkonce_odr |weak_odr )*", "define internal ", body[0])
            body[0] = re.sub(r"( align \d+)? \{$", " #0 {", body[0])
            out.append("\n".join(body))
        elif name.startswith("@ovid_"): continue
        elif name.startswith("@.fn_"): out.append(f"{name} = internal constant i8 0"); continue
        elif name in rest: body = [plain(rest[name])]; out.append(body[0])
        else: continue
        for line in body:
            todo += re.findall(NAME, line)
            for t in re.findall(r"%S_\w+", line): used.add(t)
    while True:
        more = {t for u in used for t in re.findall(r"%S_\w+", types.get(u, ""))} - used
        if not more: break
        used |= more
    head = ['target datalayout = "e-p6:32:32-i64:64-i128:128-i256:256-v16:16-v32:32-n16:32:64"', 'target triple = "nvptx64-nvidia-cuda"', "!0 = !{}"]
    tail = ["attributes #0 = { convergent nounwind alwaysinline }", "attributes #1 = { convergent nounwind }"]
    return "\n".join(head + [types[t] for t in sorted(used)] + [SHIMS] + out + tail) + "\n"

with tempfile.TemporaryDirectory() as t:
    t = pathlib.Path(t)
    keep = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else t
    done = subprocess.run(["blood", "build", "ovid_chip.main", "--release", "--emit", "ir", "-o", str(t / "ir")], cwd=here.parent, capture_output=True, text=True, shell=True)
    if not (t / "ir").exists(): sys.exit(done.stdout + done.stderr)
    (keep / "kernels.ll").write_text(module(t / "ir"), encoding="utf-8", newline="\n")
    done = subprocess.run([CLANG, "--target=nvptx64-nvidia-cuda", "-march=sm_60", "-Xclang", "-target-feature", "-Xclang", "+ptx64", "-O3", "-ffp-contract=fast", "-S", "-Wno-override-module", "-mllvm", "-nvptx-prec-divf32=1", "-mllvm", "-nvptx-prec-sqrtf32=0", str(keep / "kernels.ll"), "-o", str(keep / "kernels.ptx")], capture_output=True, text=True)
    if done.returncode: sys.exit(done.stderr[:4000])
    code = (keep / "kernels.ptx").read_text()
    code = "\n".join(x for x in code.splitlines() if x.strip() and not x.lstrip().startswith("//")) + "\n"
    (here / "../studio/kernels.blood").write_text(f'/// Written by chip/ptx.py: the kernels as a card takes them.\nnamespace ovid_studio\n\nconst KERNELS: str = r#"{code}"#\n', encoding="utf-8", newline="\n")
    print(len(code), "bytes of", ", ".join(KERNELS))
