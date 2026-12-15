"""Projects of `xray v2.0.sln` and the dependency closure of the PC game (stalker2 - PC - Windows)."""
import os, re

ROOT_PROJECT = 'stalker2 - PC - Windows'
# not needed by the bridge host: C++/CLI level editor (WPF/.NET), pulled in only for `-editor`
SKIP = {'editor'}
# not in the solution: GSC "cs" libraries (Lua 5.1.4, luabind 0.8.1, cs core/script) were linked prebuilt from
# cs/libraries/<platform>; built here first, names prefixed to keep them apart from the xray projects
EXTRA = [('cs.lua', 'lua/lua.5.1.4.vcproj'), ('cs.luabind', 'luabind/sources/luabind.0.8.1.vcproj'),
         ('cs.core', 'cs/core/sources/core.vcproj'), ('cs.script', 'cs/script/sources/script.vcproj')]


def load(src):
    s = open(os.path.join(src, 'xray v2.0.sln'), encoding='utf-8-sig', errors='replace').read()
    projs = {}
    for m in re.finditer(r'Project\("\{[^}]+\}"\) = "([^"]+)", "([^"]+)", "\{([^}]+)\}"(.*?)EndProject\r?\n', s, re.S):
        name, path, guid, body = m.groups()
        projs[guid.upper()] = dict(name=name, path=path.replace('\\', '/'), guid=guid.upper(),
                                   deps=[d.upper() for d in re.findall(r'\{([0-9A-Fa-f-]+)\} = \{', body)])
    for name, path in EXTRA:
        head = open(os.path.join(src, path), encoding='utf-8', errors='replace').read(4000)
        guid = re.search(r'ProjectGUID="\{([^}]+)\}"', head).group(1).upper()
        projs[guid] = dict(name=name, path=path, guid=guid, deps=[], extra=True)
    return projs


def closure(projs, root=ROOT_PROJECT, skip=SKIP):
    byname = {p['name']: p for p in projs.values()}
    order, seen = [], set()

    def visit(p):
        if p['name'] in seen or p['name'] in skip:
            return
        seen.add(p['name'])
        for d in p['deps']:
            if d in projs:
                visit(projs[d])
        order.append(p)          # dependencies first
    for name, _ in EXTRA:
        visit(byname[name])
    visit(byname[root])
    return order


if __name__ == '__main__':
    import sys
    for p in closure(load(sys.argv[1])):
        print(p['name'], p['path'], sep='\t')
