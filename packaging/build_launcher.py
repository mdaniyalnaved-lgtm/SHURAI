"""Build the small Windows x64 launcher with GNU C/Binutils on Linux.

The actual Python app is NOT frozen into this launcher. Use build.bat on
Windows for the self-contained PyInstaller distribution.
"""
from pathlib import Path
import subprocess, tempfile, re, struct
root=Path(__file__).resolve().parents[1]
apis={"KERNEL32.dll":["GetModuleFileNameW","GetFileAttributesW","ExitProcess"],"SHELL32.dll":["ShellExecuteW"],"USER32.dll":["MessageBoxW"]}
def run(*args):
    subprocess.run(args,check=True)
def make_imports():
    out=["    /* SHURAI launcher Win32 imports */"]
    for i, funcs in enumerate(apis.values()):
        out += [f"    LONG(ilt{i} - __image_base__); LONG(0); LONG(0); LONG(dll{i} - __image_base__); LONG(iat{i} - __image_base__);"]
    out += ["    LONG(0); LONG(0); LONG(0); LONG(0); LONG(0);","    . = ALIGN(8);"]
    for i,funcs in enumerate(apis.values()):
        out += [f"    ilt{i} = .;"]+[f"    QUAD(hint_{f} - __image_base__);" for f in funcs]+["    QUAD(0);"]
    out += ["    __IAT_start__ = .;"]
    for i,funcs in enumerate(apis.values()):
        out += [f"    iat{i} = .;"]+[f"    __imp_{f} = .; QUAD(hint_{f} - __image_base__);" for f in funcs]+["    QUAD(0);"]
    out += ["    __IAT_end__ = .;"]
    for i,(dll,funcs) in enumerate(apis.items()):
        out += [f"    dll{i} = .; "+" ".join(f"BYTE({x});" for x in dll.encode()+b"\0")]
        for f in funcs:
            out += ["    . = ALIGN(2);",f"    hint_{f} = .; SHORT(0); "+" ".join(f"BYTE({x});" for x in f.encode()+b"\0")]
    return "\n".join(out)
def elf_to_coff(source, target):
    # Translate the small, position-independent GCC object into AMD64 COFF.
    # Only PC-relative 32-bit relocations are accepted; fail closed otherwise.
    b=source.read_bytes()
    assert b[:6]==b"\x7fELF\x02\x01"
    shoff=struct.unpack_from("<Q",b,40)[0]
    entsize,count,shstr=struct.unpack_from("<HHH",b,58)
    headers=[struct.unpack_from("<IIQQQQIIQQ",b,shoff+i*entsize) for i in range(count)]
    def chunk(i):
        h=headers[i];return b[h[4]:h[4]+h[5]]
    def cstr(buf,i):return buf[i:].split(b"\0",1)[0]
    names=[cstr(chunk(shstr),h[0]) for h in headers]
    secs=[]; indices={}
    for i,h in enumerate(headers):
        if not h[2]&2 or not h[5]: continue
        name=names[i]
        if name==b".text": new,flags=b".text",0x60500020
        elif name==b".bss": new,flags=b".bss",0xc0600080
        elif name==b".data": new,flags=b".data",0xc0500040
        elif name.startswith(b".rodata"): new,flags=b".rdata"+str(len(secs)).encode(),0x40500040
        else:raise ValueError(name)
        # GNU PE default script collects .rdata$*.
        if name.startswith(b".rodata"):new=b".rdata$"+str(len(secs)).encode()
        indices[i]=len(secs)+1
        secs.append([new,bytearray(chunk(i)) if h[1]!=8 else bytearray(),h[5],flags,[]])
    si=next(i for i,h in enumerate(headers) if h[1]==2)
    syms=chunk(si); strings=chunk(headers[si][6])
    symout=bytearray(); strtab=bytearray(b"\0"*4); symmap={}
    for i in range(1,len(syms)//24):
        n,info,other,section,value,size=struct.unpack_from("<IBBHQQ",syms,i*24)
        if info&15==4:continue # source filename symbol
        name=cstr(strings,n) if n else (names[section] if section<count else b"")
        if section!=0 and section not in indices:continue
        if len(name)>8:
            symname=struct.pack("<II",0,len(strtab));strtab+=name+b"\0"
        else:symname=name.ljust(8,b"\0")
        symmap[i]=len(symout)//18
        symout+=symname+struct.pack("<IhHBB",value,indices.get(section,0),0,2 if info>>4 else 3,0)
    for i,h in enumerate(headers):
        if h[1]!=4:continue
        sec=secs[indices[h[7]]-1]
        for off in range(0,h[5],24):
            loc,info,add=struct.unpack_from("<QQq",chunk(i),off)
            if info&0xffffffff!=2:raise ValueError("Unsupported ELF relocation")
            struct.pack_into("<i",sec[1],loc,add+4)
            sec[4].append(struct.pack("<IIH",loc,symmap[info>>32],4))
    data=bytearray();sh=bytearray();offset=20+40*len(secs)
    for name,raw,size,flags,rel in secs:
        ptr=offset+len(data) if raw else 0;data+=raw
        rp=offset+len(data) if rel else 0;data+=b"".join(rel)
        sh+=struct.pack("<8sIIIIIIHHI",name,0,0,size,ptr,rp,0,len(rel),0,flags)
    struct.pack_into("<I",strtab,0,len(strtab))
    target.write_bytes(struct.pack("<HHIIIHH",0x8664,len(secs),0,offset+len(data),len(symout)//18,0,0)+sh+data+symout+strtab)

def main():
    with tempfile.TemporaryDirectory() as tmp:
        tmp=Path(tmp); elf=tmp/"launcher.o"; coff=tmp/"launcher.obj"
        run("gcc","-c","-mabi=ms","-fshort-wchar","-ffreestanding","-fno-asynchronous-unwind-tables","-fno-stack-protector","-fno-ident","-fPIE","-Os","-fno-builtin","-mno-red-zone","-o",str(elf),str(root/"packaging/launcher.c"))
        elf_to_coff(elf,coff)
        script=subprocess.check_output(["ld","-mi386pep","--verbose"],text=True).split("==================================================")[1]
        script,n=re.subn(r"(  \.idata BLOCK\(__section_alignment__\) :\n  \{).*?(\n  \})",lambda m:m[1]+"\n"+make_imports()+m[2],script,flags=re.S)
        assert n==1
        # This launcher uses only RIP-relative addresses. An ABSOLUTE-only
        # relocation block permits normal ASLR without adjusting any bytes.
        script=script.replace("*(.reloc)","LONG(0x1000); LONG(12); SHORT(0); SHORT(0); *(.reloc)",1)
        ldscript=tmp/"launcher.ld";ldscript.write_text(script)
        run("ld","-mi386pep","--subsystem","windows:6.0","--entry","entry","--dynamicbase","--nxcompat","--high-entropy-va","--enable-reloc-section","--no-insert-timestamp","-T",str(ldscript),"-o",str(root/"SHURAI.exe"),str(coff))
        print(root/"SHURAI.exe")
if __name__=="__main__":main()
