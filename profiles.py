# SPDX-License-Identifier: MIT
"""Verified input pairs and resource paths for Chinese Windows builds."""
from dataclasses import dataclass
import json
from pathlib import Path
import re
import sys

MAIN = Path("resources/app.asar")
CONTROL = Path("vivoControl/resources/app.asar")

@dataclass(frozen=True)
class Profile:
    version: str
    original: dict
    english: dict
    russian: dict
    previous: dict
    tiny: str
    css: dict
    chunks: dict
    control_version: str = "3.0.6"
    modern: bool = False
    scopes: dict | None = None

    def language(self, component, digest):
        for label, hashes in (("ru", self.russian), ("zh", self.original), ("en", self.english)):
            if component in hashes and hashes[component] == digest:
                return label
        if digest in self.previous.get(component, ()):
            return "ru-old"
        return None

V706 = Profile("7.0.6",
    {MAIN:"35ffb46ab7979ddc5250c66393dd6fb35210739dab4fd125a94462f72a7f96e0", CONTROL:"83b5a7073fe4454171191a8bfa64660703744c27f0296e2b3e4ed1f34ef323e0"},
    {MAIN:"c2014b198912233f2c57ba843f28dd62949a2e1b15dd129b0a4fb0c3161affdc", CONTROL:"0cf83c0a168bc550be80311d6a036ceb556a22846d22daef4c309b6e2219f56c"},
    {MAIN:"c79fcee1b3a2ff53a8b00e3596e026f05db043527ebcbf617bcb39dd63fef531", CONTROL:"c200cb60a9a9722e1d92c149ae7725f4cf604a1f514ca215a26597caea558238"},
    {MAIN:("b6a2a898c11b2840ce312afaf035ad3ab91b06753306ce32bdc8dd840c8d14bf",
           "c4027d63144524007604dc1859a771f052dd2f0691102acc3cf96bc96c031ea6",
           "6b14787381885b3262e1efdf6d1458cbbd29d7b36800c794c4df25697b996d8c",
           "c7e46f5c53be3005c7de698c2a2a8f430886d347040f3fea962686c4d9b73f05",
           "ce80980c8c2ee3aa46c563fc1244b004bd324aeb68fc7e958ef9227b5b995172",
           "5373597dee8e43cbcc0f32c68afdb2694252981f8dc91fa9dd01beb360721434"),
     CONTROL:("8764eed441c5f22a485324fda52ae0dfcb4afe35d6b846e81b5ff3c929f1cb22",
              "c200cb60a9a9722e1d92c149ae7725f4cf604a1f514ca215a26597caea558238")},
    "202609111200", {}, {})

V721 = Profile("7.2.1",
    {MAIN:"a3bc15b530e6834ff4ff2c06cb7d914068417bfe081ba30c76f83d3198d4e9f6", CONTROL:"c60ba01af233e362490d465010f4aaba78e9a73183ca6c58f71d9148ed7e13d6"},
    {MAIN:"75d17e0567e19801ad246751b27c6e6761dab26f989e03804c137179a2de410d", CONTROL:"dce6394f17a1df8b190d173a0af2862aef848f35bf3e46950c934ede55b57472"},
    {MAIN:"9e3ef16daca01b1d9e94e32827cf23e1945bcd707d077ada95b950e279828a3b", CONTROL:"0c0dce98affa2ef9b122e865091635c5878e2e1a93aff355338face3fa38e04e"},
    {MAIN:("1518cd106308fd48fdc3cf23230b520f88663c9074cf769b0758dd93cf3f564f",
           "c670ea0912bd9f8b28d3822d0406b8ccbdcf7553a4b10e1d391b36c954fe156c",
           "94f34e9fdcedeb8092f799e6836b7652ebff81beef03e8d85421c98ff987cc91",
           "81e18cd51e26f32eabc53b7a5ee87e5256f7c80234fecd6bfeaa5ae5a5bf6bee",
           "8901a2bd17aa4f68b1465bb4e294fc5483af2887769869aa6fdc4b3e03ec3c23")}, "202612011420",
    {"118.6bfeb833.css":"125.87a1662a.css", "125.60ea279b.css":"134.1f9da6fe.css",
     "128.7af6a0f7.css":"137.504b761e.css", "135.34f30a61.css":"143.87bb4230.css",
     "137.0b9bdd42.css":"145.67cfedfd.css"},
    {134:125,135:126,136:127,137:128,142:134,143:135,144:136,145:137,
     148:140,155:147,167:158,171:163,173:165,176:171}, modern=True)
PROFILES = {p.version:p for p in (V706, V721)}

CATALOG = "compatibility.json"
VERSION_NUMBER = re.compile(r"[0-9]{1,5}(?:\.[0-9]{1,5}){2,3}")
HASH = re.compile(r"[0-9a-f]{64}")
CSS_NAME = re.compile(r"[0-9]{1,5}\.[0-9a-f]{8}\.css")
CHUNK = re.compile(r"[1-9][0-9]{0,4}")
SCOPE = re.compile(r"[0-9a-f]{8}")
PARTS = {"main": MAIN, "control": CONTROL}


def catalog_path():
    location = Path(sys.executable) if getattr(sys, "frozen", False) else Path(__file__)
    return location.resolve().with_name(CATALOG)


def matching(pattern, value):
    return isinstance(value, str) and pattern.fullmatch(value) is not None


def hash_pair(value):
    if not isinstance(value, dict) or set(value) != PARTS.keys():
        raise ValueError("Требуются SHA-256 основного архива и VivoControl")
    if not all(matching(HASH, digest) for digest in value.values()):
        raise ValueError("Ожидаются полные SHA-256 в нижнем регистре")
    return {part: value[name] for name, part in PARTS.items()}


def parse_profile(entry):
    required = {"office", "control", "original", "russian", "tiny", "css", "chunks"}
    optional = {"english", "previous", "scopes"}
    if not isinstance(entry, dict) or not required <= entry.keys() or entry.keys() - (required | optional):
        raise ValueError("Неверные поля профиля")
    office, control = entry["office"], entry["control"]
    if not all(matching(VERSION_NUMBER, value) for value in (office, control)) or office in PROFILES:
        raise ValueError("Ожидалась новая версия Office Kit и версия VivoControl")
    if not matching(re.compile(r"[0-9]{12}"), entry["tiny"]):
        raise ValueError("Неверный каталог TinyMCE")
    css, chunks, scopes = entry["css"], entry["chunks"], entry.get("scopes", {})
    if not isinstance(css, dict) or set(css) != V721.css.keys() or not all(
        matching(CSS_NAME, value) for value in css.values()
    ) or len(set(css.values())) != len(css):
        raise ValueError("Неверная карта CSS")
    if not isinstance(chunks, dict) or not all(
        matching(CHUNK, key) and type(value) is int and 0 < value < 100000
        for key, value in chunks.items()
    ) or not set(V721.chunks.values()) <= set(chunks.values()) or len(set(chunks.values())) != len(chunks):
        raise ValueError("Неверная карта чанков")
    if not isinstance(scopes, dict) or not all(
        matching(SCOPE, key) and matching(SCOPE, value) for key, value in scopes.items()
    ):
        raise ValueError("Неверная карта селекторов")
    original, russian = hash_pair(entry["original"]), hash_pair(entry["russian"])
    english = hash_pair(entry["english"]) if "english" in entry else {}
    previous = entry.get("previous", {})
    if not isinstance(previous, dict) or previous.keys() - PARTS.keys() or not all(
        isinstance(values, list) and all(matching(HASH, value) for value in values)
        for values in previous.values()
    ):
        raise ValueError("Неверные SHA-256 предыдущих русских архивов")
    for name, part in PARTS.items():
        hashes = [original[part], russian[part], *previous.get(name, ())]
        if part in english:
            hashes.append(english[part])
        if len(set(hashes)) != len(hashes):
            raise ValueError("Один SHA-256 указан для нескольких состояний архива")
    return Profile(office, original, english, russian,
                   {PARTS[name]: tuple(values) for name, values in previous.items()},
                   entry["tiny"], css, {int(key): value for key, value in chunks.items()},
                   control_version=control, modern=True, scopes=scopes)


def load_catalog(path):
    try:
        with path.open("rb") as file:
            data = file.read(65537)
    except FileNotFoundError:
        return {}
    try:
        if len(data) > 65536:
            raise ValueError("Файл превышает 64 КиБ")
        catalog = json.loads(data)
        if not isinstance(catalog, dict) or set(catalog) != {"schema", "profiles"} or (
            type(catalog["schema"]) is not int or catalog["schema"] != 1
        ) or not isinstance(catalog["profiles"], list):
            raise ValueError("Ожидался каталог профилей формата 1")
        profiles = {}
        for entry in catalog["profiles"]:
            profile = parse_profile(entry)
            if profile.version in profiles:
                raise ValueError(f"Дублируется профиль Office Kit {profile.version}")
            profiles[profile.version] = profile
        return profiles
    except ValueError as exc:
        raise ValueError(f"Не удалось прочитать {path.name}. {exc}") from exc


def find_profile(version, control_version):
    profile = PROFILES.get(version)
    if profile is None:
        profile = load_catalog(catalog_path()).get(version)
    return profile if profile and control_version == profile.control_version else None
