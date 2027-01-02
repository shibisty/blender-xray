"""Настройки графики игры в панели рендера: те же пункты, что в меню игры (Опции → Графика).

Список берётся из самой игры выбранной версии:
- ui\\ui_mm_opt.xml — пункты меню: <options_item entry="r2_sun" group="mm_opt_video" depend="vid"/> внутри
  track_* (ползунок), check_* (галочка), list_*/combo_* (список); подпись — <text> предыдущего cap_*;
- text\\<язык>\\ui_st_mm.xml — перевод подписей (<string id="ui_mm_..."><text>…</text></string>);
- тип, пределы, варианты и текущее значение — у консольной команды (запрос cvar к хосту).
Файлы читает хост (у ЧН они в архивах игры). depend: runtime/пусто — применяется сразу, vid — пересозданием
устройства (reset), restart — перезапуском хоста (значение уходит в user.ltx).

Без bpy: разбор и загрузка (тестируются отдельно); свойства и панель — в props/ui.
"""
import json
import os
import re

GROUPS = ("mm_opt_video", "mm_opt_video_adv")
# не для рендера в Blender: окно, частота, выбор рендера и пресет (рендер выбирается в панели), курсоры и т. п.
SKIP = {"renderer", "_preset", "vid_mode", "rs_fullscreen", "rs_v_sync", "rs_refresh_60hz", "rs_vis_distance_x"}

_TAG = re.compile(r"<(/?)([A-Za-z_][\w.:-]*)([^>]*?)(/?)>", re.S)
_ATTR = re.compile(r'([\w:-]+)\s*=\s*"([^"]*)"')


def _decode(data):
    if isinstance(data, str):
        return data
    for enc in ("utf-8", "cp1251"):
        try:
            return data.decode(enc)
        except UnicodeDecodeError:
            continue
    return data.decode("cp1251", errors="replace")


def parse_options(xml):
    """ui_mm_opt.xml -> [{entry, group, depend, widget, caption}] в порядке меню (без повторов)."""
    xml = _decode(xml)
    xml = re.sub(r"<!--.*?-->", "", xml, flags=re.S)
    out, seen, stack = [], set(), []
    caption = ""
    in_cap_text = False
    pos = 0
    for m in _TAG.finditer(xml):
        closing, tag, attrs, selfclose = m.group(1), m.group(2), m.group(3), m.group(4)
        if in_cap_text:
            txt = xml[pos:m.start()].strip()
            if txt:
                caption = txt
        pos = m.end()
        low = tag.lower()
        if closing:
            if low == "text":
                in_cap_text = False
            while stack:
                if stack.pop() == low:
                    break
            continue
        if low == "options_item":
            a = dict(_ATTR.findall(attrs))
            entry = a.get("entry", "")
            group = a.get("group", "")
            parent = next((t for t in reversed(stack) if t.split("_")[0] in ("track", "check", "list", "combo", "radio")
                           ), "")
            widget = parent.split("_")[0] if parent else ""
            if entry and group in GROUPS and entry not in SKIP and entry not in seen and widget in ("track", "check", "list", "combo", "radio"):
                seen.add(entry)
                out.append({"entry": entry, "group": group, "depend": a.get("depend", ""),
                            "widget": "list" if widget in ("combo", "radio") else widget, "caption": caption})
                caption = ""                                     # подпись — только у ближайшего пункта после cap_*
            continue
        if low == "text" and not selfclose and any(t.startswith("cap_") for t in stack[-1:]):
            in_cap_text = True
        if not selfclose:
            if low.startswith("cap_"):
                caption = ""
            stack.append(low)
    return out


def parse_strings(xml):
    """ui_st_mm.xml -> {id: текст}."""
    xml = _decode(xml)
    res = {}
    for m in re.finditer(r'<string\s+id\s*=\s*"([^"]+)"\s*>\s*<text>(.*?)</text>', xml, re.S):
        res[m.group(1)] = re.sub(r"\s+", " ", m.group(2)).strip()
    return res


def parse_info(kind, info):
    """Пределы из Info(): «float value in range [0.000,1.000]» / «integer value in range [0,4]»."""
    m = re.search(r"\[\s*([-+0-9.eE]+)\s*,\s*([-+0-9.eE]+)\s*\]", info or "")
    if not m:
        return (0.0, 1.0) if kind == "float" else (0, 1)
    lo, hi = float(m.group(1)), float(m.group(2))
    return (int(lo), int(hi)) if kind == "int" else (lo, hi)


def _slider(entry, text):
    return {"entry": entry, "group": "mm_opt_video", "depend": "", "widget": "track", "caption": text}


# настройки, которых нет в меню игры: их добавляет мост (подписи — в i18n.py)
# постобработка DX8: сам рендер апреля 2002 её выключает
_POST = [_slider("xrb_blur", text="Post-process: blur"),
         _slider("xrb_gray", text="Post-process: black and white")]
BUILTIN = {"no-1105": _POST, "no-1125": _POST, "build-1114": _POST, "build-1096": _POST,
           "no-1109": _POST, "no-1121": _POST, "no-1139": _POST, "build-1154": _POST, "no-1189": _POST, "no-1212": _POST, "build-1230": _POST, "build-1233": _POST,
           "build-1254": _POST, "build-1265": _POST, "no-1277": _POST, "no-1476": _POST,
           "no-1485": _POST, "build-1465": _POST,
           "no-1488": _POST, "no-1468-apr": _POST, "no-1479": _POST,
           "no-1490-apr": _POST, "build-1469": _POST, "build-1472": _POST,
           "no-1490-may": _POST, "no-1468-jul": _POST, "build-1475": _POST, "no-1482": _POST,
           "build-1510": _POST, "build-1512": _POST, "build-1537": _POST, "build-1558": _POST,
           "build-1569": _POST, "build-1580": _POST, "no-1595": _POST, "build-1610": _POST,
           "build-1616": _POST, "build-1623": _POST, "build-1629": _POST, "build-1632": _POST,
           "no-1640": _POST, "no-1834": _POST,
           "no-1844": _POST, "build-1851": _POST, "build-1828": _POST, "build-1829": _POST,
           "build-1834": _POST, "build-1835": _POST, "build-1844": _POST, "build-1849": _POST,
           "no-1849": _POST, "no-1828": _POST, "no-1840": _POST, "no-1853": _POST,
           "build-1833": _POST, "build-1834-may": _POST, "no-1835": _POST, "build-1842": _POST,
           "build-1850": _POST, "no-1841": _POST, "build-1865": _POST, "build-1893": _POST, "build-1902": _POST, "build-1911": _POST, "build-1917": _POST, "build-1925": _POST, "build-1935": _POST, "build-1936": _POST, "build-1964": _POST, "build-1971": _POST, "build-1994": _POST, "build-2008": _POST, "build-2212": _POST, "build-2218": _POST, "no-2194": _POST, "no-2205-feb": _POST, "no-2205-mar": _POST, "build-2205": _POST, "build-2215": _POST, "build-2217": _POST, "build-2232": _POST, "no-2246": _POST, "no-2265": _POST, "build-2307": _POST, "no-2365": _POST, "no-2566": _POST, "no-2562": _POST, "build-2571": _POST, "build-2559": _POST, "build-2588": _POST, "build-2590": _POST}

LANGS = {"ru": "rus", "uk": "ukr", "de": "ger", "fr": "fra", "es": "spa", "it": "ita", "pl": "pol", "cs": "cze"}


def lang_dirs(locale):
    """Язык Blender -> папки text\\<язык> игры по порядку предпочтения."""
    first = LANGS.get((locale or "").split("_")[0].lower(), "eng")
    order = [first, "eng", "rus"]
    return [x for i, x in enumerate(order) if x not in order[:i]]


def read_file(cli, path, root="$game_config$"):
    """Файл из ФС игры через хост (кусками hex). None — нет файла."""
    data = bytearray()
    off = 0
    while True:
        try:
            r = cli.request("file", root=root, path=path, offset=off, timeout=20.0)
        except Exception:     # noqa: BLE001
            return None if not data else bytes(data)
        chunk = bytes.fromhex(r.get("hex", ""))
        data += chunk
        off += len(chunk)
        if not chunk or off >= int(r.get("size", 0)):
            return bytes(data)


def load(cli, locale="", profile=""):
    """Собрать настройки графики у запущенного хоста: [{entry, group, depend, widget, label, kind, value, min, max,
    tokens}]. Пункты, которых нет в консоли этой версии/рендера, пропускаются."""
    items = BUILTIN.get(profile)
    if items is None:
        xml = read_file(cli, "ui\\ui_mm_opt.xml")
        if not xml:
            return []
        items = parse_options(xml)
    strings = {}
    for d in reversed(lang_dirs(locale)) if profile not in BUILTIN else ():
        st = read_file(cli, "text\\%s\\ui_st_mm.xml" % d)
        if st:
            strings.update(parse_strings(st))
    reqs = [("cvar", None, {"name": it["entry"]}) for it in items]
    replies = cli.pipeline_replies(reqs, timeout=30.0) if hasattr(cli, "pipeline_replies") else \
        [cli.request("cvar", name=it["entry"]) for it in items]
    out = []
    for it, r in zip(items, replies):
        if not r or not r.get("known"):
            continue
        kind = r.get("kind", "other")
        if kind == "other":
            continue
        d = dict(it)
        d["label"] = strings.get(it["caption"], "") or (it["caption"] if profile in BUILTIN else it["entry"])
        d["kind"] = kind
        d["value"] = r.get("status", "")
        d["tokens"] = list(r.get("tokens", []))
        lo, hi = parse_info(kind, r.get("info", ""))
        d["min"], d["max"] = lo, hi
        out.append(d)
    return out


def cache_path(appdata):
    return os.path.join(appdata, "xrb_gfx.json") if appdata else ""


def save_cache(appdata, items):
    p = cache_path(appdata)
    if not p:
        return
    try:
        os.makedirs(appdata, exist_ok=True)
        with open(p, "w", encoding="utf-8") as f:
            json.dump(items, f, ensure_ascii=False, indent=0)
    except OSError:
        pass


def load_cache(appdata):
    p = cache_path(appdata)
    try:
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return []


def console_value(kind, value):
    """Значение для консоли/user.ltx: bool -> on/off, float без хвоста нулей."""
    if kind == "bool":
        return "on" if value in (True, "on", "1", 1) else "off"
    if kind == "float":
        return ("%.4f" % float(value)).rstrip("0").rstrip(".") or "0"
    if kind == "int":
        return str(int(round(float(value))))
    return str(value)
