#!/usr/bin/env python3
"""Offline, fail-closed Mido HW050 boot candidate. Never writes a device."""
import argparse
import gzip
import hashlib
import io
import os
import re
from pathlib import Path
import stat
import struct
import tarfile
import zipfile
import zlib

OLD_SHA = "5ec31c20d43793adce6bd816e50577671c58705b4c78bf395a6bd2945a47ea54"
ZIP_SHA = "c786e53087f6daf5a88e4726cda8d1936620c8887e0c0192e3a9a90f7f0442b5"
OLD = "7.1.3-msm8953"
NEW = "7.1.3-msm8953-cheip-hw050"
TORCH = "/soc@0/spmi@200f000/pmic@3/led-controller@d300"

def require(ok, why):
    if not ok:
        raise ValueError(why)

def align(n, a=4):
    return (n+a-1)//a*a

def sha(b):
    return hashlib.sha256(b).hexdigest()

def boot_id(*parts):
    h = hashlib.sha1()
    for p in parts:
        h.update(p)
        h.update(struct.pack("<I",len(p)))
    return h.digest()

def unboot(b):
    require(b[:8] == b"ANDROID!", "not an Android boot image")
    v = struct.unpack_from("<10I",b,8)
    page = v[7]
    require(page == 4096 and v[8] == 0 and v[4] == 0, "unexpected boot layout")
    ko = page
    ro = ko + align(v[0],page)
    end = ro + align(v[2],page)
    require(end == len(b), "unexpected boot trailer")
    k,r = b[ko:ko+v[0]], b[ro:ro+v[2]]
    require(b[576:596] in (boot_id(k,r,b""),bytes(20)), "unknown original boot ID")
    return page,k,r

def fdt(body):
    magic,total,so,stro,_,ver,_,_,strsz,ssz = struct.unpack_from(">10I",body)
    require(magic == 0xd00dfeed and total == len(body) and ver >= 16, "unexpected FDT")
    require(so+ssz <= total and stro+strsz <= total,"FDT bounds")
    pos=so
    stack=[]
    props={}
    while pos < so+ssz:
        token,=struct.unpack_from(">I",body,pos)
        pos+=4
        if token==1:
            end=body.index(b"\0",pos)
            stack.append(body[pos:end].decode())
            pos=align(end+1)
            props["/".join(stack) or "/"]={}
        elif token==2:
            stack.pop()
        elif token==3:
            n,off=struct.unpack_from(">II",body,pos)
            pos+=8
            require(off < strsz and pos+n<=so+ssz,"bad FDT property")
            end=body.index(b"\0",stro+off)
            name=body[stro+off:end].decode()
            props["/".join(stack) or "/"][name]=body[pos:pos+n]
            pos=align(pos+n)
        elif token==4:
            continue
        elif token==9:
            require(not stack,"unbalanced FDT")
            return props
        else:
            raise ValueError("unknown FDT token")
    raise ValueError("no FDT end")

def cpio_entries(raw):
    i=0
    while i+110 <= len(raw):
        require(raw[i:i+6] in (b"070701",b"070702"),"unexpected cpio entry")
        nums=[int(raw[i+6+8*j:i+14+8*j],16) for j in range(13)]
        size,ns=nums[6],nums[11]
        require(ns>0 and raw[i+110+ns-1:i+110+ns]==b"\0","bad cpio name")
        name=raw[i+110:i+110+ns-1].decode()
        start=align(i+110+ns)
        end=align(start+size)
        require(end<=len(raw),"truncated cpio")
        if name=="TRAILER!!!":
            require(not any(raw[end:]),"unexpected additional cpio archive")
            return
        yield name,nums,raw[start:start+size],raw[i:end]
        i=end
    raise ValueError("missing cpio trailer")

def cpio_record(name,ino,mode,data=b"",mtime=0):
    n=name.encode()+b"\0"
    fields=(ino,mode,0,0,1,mtime,len(data),0,0,0,0,len(n),0)
    h=b"070701"+b"".join(f"{x:08x}".encode() for x in fields)+n
    return h+b"\0"*(align(len(h))-len(h))+data+b"\0"*(align(len(data))-len(data))

def norm(name):
    return name.removeprefix("./").rstrip("/")

def module_tree(tarbytes):
    result={}
    with tarfile.open(fileobj=io.BytesIO(tarbytes),mode="r:gz") as tar:
        for m in tar:
            name=norm(m.name)
            require(name == "lib/modules" or name == "lib/modules/"+NEW or name.startswith("lib/modules/"+NEW+"/"),"unexpected module path")
            require(all(p not in ("",".","..") for p in name.split("/")),"unsafe module path")
            require(name not in result,"duplicate module path")
            require(m.isdir() or m.isfile(),"unexpected module archive link or special file")
            data=tar.extractfile(m).read() if m.isfile() else b""
            require(len(data)==m.size,"truncated module")
            result[name]=(stat.S_IFDIR|0o755 if m.isdir() else stat.S_IFREG|0o644,data)
    return result

def repack_cpio(raw,tree):
    entries=list(cpio_entries(raw))
    prefix="lib/modules/"+OLD
    newprefix="lib/modules/"+NEW
    names=set()
    chunks=[]
    ino=max(e[1][0] for e in entries)+1
    oldmods=[]
    for name,fields,data,chunk in entries:
        n=norm(name)
        require(n not in names,"duplicate old cpio path")
        names.add(n)
        if n==prefix or n.startswith(prefix+"/"):
            if n.endswith((".ko",".ko.gz",".ko.xz",".ko.zst")):
                oldmods.append(n[len(prefix):])
            continue
        # The base diagnostic init may explicitly name the original release.
        # Migrate only the exact kernel-release token in the two known init scripts;
        # retain every other byte and the original cpio metadata.
        if stat.S_ISREG(fields[1]) and data.startswith(b"#!") and OLD.encode() in data:
            require(n in ("init","init-diagnostic"),"unexpected hardcoded release in boot script: "+n)
            require(fields[4] == 1,"init script has hardlinks")
            pattern = rb"(?<![A-Za-z0-9_.-])" + re.escape(OLD.encode()) + rb"(?![A-Za-z0-9_.-])"
            patched,count = re.subn(pattern,NEW.encode(),data)
            require(count > 0 and OLD.encode() not in patched.replace(NEW.encode(),b""),"unrecognized release reference in "+n)
            fields = fields.copy()
            fields[6] = len(patched)
            magic = chunk[:6]
            fields[12] = sum(patched) & 0xffffffff if magic == b"070702" else 0
            h = magic + b"".join(f"{x:08x}".encode() for x in fields) + name.encode() + b"\0"
            chunk = h + b"\0"*(align(len(h))-len(h)) + patched + b"\0"*(align(len(patched))-len(patched))
            print("INIT RELEASE MIGRATION:",n,"references:",count)
        chunks.append(chunk)
    require(oldmods,"old boot has no modules")
    for path in oldmods:
        dest=newprefix+path
        require(dest in tree or any(dest+s in tree for s in (".gz",".xz",".zst")),"missing matching early module: "+path)
    print("MATCHING EARLY MODULES:",len(oldmods))
    for n,(mode,data) in sorted(tree.items(),key=lambda x:(x[0].count("/"),x[0])):
        if n in names:
            require(n=="lib/modules","module collision")
            continue
        chunks.append(cpio_record(n,ino,mode,data))
        ino+=1
    chunks.append(cpio_record("TRAILER!!!",0,0))
    out=b"".join(chunks)
    out+=b"\0"*(align(len(out),512)-len(out))
    # Re-parse all entries to catch construction errors.
    check={norm(n):d for n,_,d,_ in cpio_entries(out)}
    require("init" in check and not any(n==prefix or n.startswith(prefix+"/") for n in check),"invalid replacement initramfs")
    require(all(check.get(n)==data for n,(_,data) in tree.items()),"module roundtrip mismatch")
    return out

def assemble(boot,zbytes):
    require(sha(boot)==OLD_SHA,"base boot SHA256 mismatch")
    require(sha(zbytes)==ZIP_SHA,"artifact SHA256 mismatch")
    page,oldk,oldr=unboot(boot)
    dec=zlib.decompressobj(31)
    dec.decompress(oldk)
    require(dec.eof and dec.unused_data,"old kernel needs appended DTB")
    oldf=fdt(dec.unused_data)
    with zipfile.ZipFile(io.BytesIO(zbytes)) as z:
        for line in z.read("SHA256SUMS").decode().splitlines():
            digest,name=line.split(maxsplit=1)
            require(sha(z.read(name))==digest,"artifact member hash: "+name)
        require(z.read("KERNEL_RELEASE").decode().strip()==NEW,"wrong module release")
        k=z.read("Image.gz")
        dec=zlib.decompressobj(31)
        dec.decompress(k)
        require(dec.eof and not dec.unused_data,"new kernel has unexpected trailer")
        dt=z.read("dtbs/msm8953-xiaomi-mido.dtb")
        newf=fdt(dt)
        require(b"xiaomi,mido\0" in newf["/"]["compatible"],"not a Mido DTB")
        require(set(newf)-set(oldf)=={TORCH} and not set(oldf)-set(newf),"unexpected DTB node differences")
        changes=[(n,p) for n in oldf for p in set(oldf[n])|set(newf[n]) if oldf[n].get(p)!=newf[n].get(p)]
        require(not changes,"unexpected existing DTB property changes: "+str(changes[:30]))
        require(newf[TORCH].get("status")==b"okay\0" and newf[TORCH].get("qcom,torch-max-microamp")==struct.pack(">I",25000),"torch safety limit mismatch")
        print("DTB PASS: only expected torch node added")
        modules=z.read("modules.tar.gz")
    tree=module_tree(modules)
    print("NEW MODULE TREE ENTRIES:",len(tree))
    k+=dt
    r=gzip.compress(repack_cpio(gzip.decompress(oldr),tree),compresslevel=6,mtime=0)
    header=bytearray(boot[:page])
    struct.pack_into("<I",header,8,len(k))
    struct.pack_into("<I",header,16,len(r))
    header[576:608]=boot_id(k,r,b"")+bytes(12)
    image=bytes(header)+k+bytes(align(len(k),page)-len(k))+r+bytes(align(len(r),page)-len(r))
    require(len(image)<=64*1024*1024,"candidate exceeds boot partition")
    require(unboot(image)==(page,k,r),"boot roundtrip mismatch")
    print("BOOT CANDIDATE SIZE:",len(image))
    print("BOOT SHA256:",sha(image))
    print("MODULES SHA256:",sha(modules))
    return image,modules

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--boot",required=True,type=Path)
    ap.add_argument("--artifact",required=True,type=Path)
    ap.add_argument("--out",required=True,type=Path)
    args=ap.parse_args()
    require(not args.out.exists(),"output already exists; use a new directory")
    image,modules=assemble(args.boot.read_bytes(),args.artifact.read_bytes())
    args.out.mkdir(parents=True)
    for name,data in (("cheip-hw050-boot.img",image),("cheip-hw050-modules.tar.gz",modules)):
        with (args.out/name).open("xb") as f:
            f.write(data)
    print("REPACK PASS: no device or original boot modified")

if __name__=="__main__":
    main()
