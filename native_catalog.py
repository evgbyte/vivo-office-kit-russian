# SPDX-License-Identifier: MIT
"""Inspect and export local Qt catalogs from verified Vivo distribution samples."""
import argparse
import hashlib
from pathlib import Path
import re
import struct
import xml.etree.ElementTree as ET
import zlib

from inspect_native import QM_MAGIC

# RCC table offsets are taken from the qRegisterResourceData calls, version 2.
TABLES = {
    "44e86d5ed0acbf0e0e69e629b1779e81a71d7b960420b3404579c76bca43d8ba": (1436944,1859368,1860904),
    "40fc569c85ae7a84e18537a76e047a2b482d205a9c4a3763c6034d6fd57fd405": (1436944,1859368,1860904),
    "dafc9a1bd19ad429026189207351e5e33603f145e7cf565bf9013f6e576afd9d": (1542800,1967928,1969464),
}
EDITS = {
    "loadwidget_001":"Загрузка…",
    "private_005":"Разблокируйте телефон. После разблокировки трансляция начнётся автоматически.",
    "private_006":"Разблокируйте телефон. После этого включится режим рабочего стола.",
    "WIN_TOPMOST_002":"Поверх всех окон",
    "titlebar_003":"Развернуть", "titlebar_008":"Скрывать уведомления, звонки, Центр управления и строку состояния",
    "titlebar_009":"Полноэкранный режим", "titlebar_010":"Вывод звука",
    "titlebar_016":"Плавное воспроизведение", "titlebar_017":"Высокое качество",
    "titlebar_018":"Сверхвысокое качество", "titlebar_019":"Автоматически",
    "titlebar_020":"Сочетания клавиш для трансляции",
    "titlebar_022":"Как уменьшить задержку трансляции",
    "titlebar_031":"Альбомная ориентация влево", "titlebar_032":"Альбомная ориентация вправо",
    "titlebar_033":"Снимок экрана телефона", "titlebar_034":"Снимок экрана на ПК",
    "titlebar_035":"Автоматически скрывать заголовок и панель навигации",
}

def u32(data, offset):
    return struct.unpack_from(">I",data,offset)[0]

def catalogs(binary):
    digest = hashlib.sha256(binary).hexdigest()
    if digest not in TABLES:
        raise ValueError(f"Unknown native build SHA-256 {digest}")
    data, names, tree = TABLES[digest]
    def walk(index, parent):
        entry = tree + index * 22
        namepos = names + u32(binary, entry)
        count = int.from_bytes(binary[namepos:namepos+2], "big")
        name = binary[namepos+6:namepos+6+2*count].decode("utf-16be") if index else ""
        path = parent + "/" + name if index else ""
        flags = int.from_bytes(binary[entry+4:entry+6], "big")
        if flags & 2:
            n, first = struct.unpack_from(">II", binary, entry+6)
            for child in range(first, first+n):
                yield from walk(child,path)
        elif path.endswith(".qm"):
            off = data + u32(binary, entry+10)
            raw = binary[off+4:off+4+u32(binary,off)]
            if flags & 1:
                raw = zlib.decompress(raw[4:])
            if not raw.startswith(QM_MAGIC):
                raise ValueError("Invalid catalog at " + path)
            yield path, raw
    return dict(walk(0,""))

def blocks(data):
    pos=0
    while pos < len(data):
        tag=data[pos]
        size=u32(data,pos+1)
        if pos+5+size>len(data):
            raise ValueError("Truncated Qt section")
        yield tag,data[pos+5:pos+5+size]
        pos+=5+size

def block(tag,payload):
    return struct.pack(">BI",tag,len(payload))+payload

def edit_catalog(qm):
    sections=dict(blocks(qm[len(QM_MAGIC):]))
    raw=sections[0x69]
    updated=bytearray()
    remap={}
    records=[]
    pos=0
    while pos<len(raw):
        remap[pos]=len(updated)
        fields={}
        while raw[pos]!=1:
            tag=raw[pos]
            size=u32(raw,pos+1)
            if tag in fields or tag not in (3,6,7,8) or pos+5+size>len(raw):
                raise ValueError("Unsupported Qt message schema")
            fields[tag]=raw[pos+5:pos+5+size]
            pos+=5+size
        pos+=1
        ctx,key,comment=(fields[t].decode() for t in (7,6,8))
        previous=fields[3].decode("utf-16be")
        value=EDITS.get(key,previous)
        if sorted(re.findall(r"%[Ln\d]+",previous))!=sorted(re.findall(r"%[Ln\d]+",value)):
            raise ValueError("Qt placeholder mismatch: "+key)
        fields[3]=value.encode("utf-16be")
        for tag,payload in fields.items():
            updated.extend(block(tag,payload))
        updated.append(1)
        records.append((ctx,key,comment,value,previous!=value))
    sections[0x69]=updated
    sections[0x42]=b"".join(struct.pack(">II",hashed,remap[off]) for hashed,off in struct.iter_unpack(">II",sections[0x42]))
    return QM_MAGIC+b"".join(block(t,p) for t,p in sections.items()), records

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary",type=Path)
    parser.add_argument("--export",type=Path,help="New private research directory")
    args=parser.parse_args()
    files=catalogs(args.binary.read_bytes())
    original=files["/translations/win/ru-RU.qm"]
    qm,records=edit_catalog(original)
    print(f"QM files: {len(files)}; RU messages: {len(records)}; edited: {sum(r[-1] for r in records)}")
    if args.export:
        args.export.mkdir(parents=True,exist_ok=False)
        (args.export/"ru-RU.qm").write_bytes(qm)
        xml=ET.Element("TS",version="2.1",language="ru_RU")
        contexts={}
        for ctx,key,comment,value,_ in records:
            if ctx not in contexts:
                contexts[ctx]=ET.SubElement(xml,"context")
                ET.SubElement(contexts[ctx],"name").text=ctx
            msg=ET.SubElement(contexts[ctx],"message")
            ET.SubElement(msg,"source").text=key
            if comment:
                ET.SubElement(msg,"comment").text=comment
            ET.SubElement(msg,"translation").text=value
        ET.indent(xml)
        ET.ElementTree(xml).write(args.export/"ru-RU.ts",encoding="utf-8",xml_declaration=True)

if __name__=="__main__":
    main()
