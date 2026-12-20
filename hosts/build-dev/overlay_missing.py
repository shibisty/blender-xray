"""Add to a build tree the engine files the VSS conversion missed.

Some xr_3da files never made it into the converted history (VSS shares, deleted items); they were
added to the published archive in 2018 by two snapshot commits. When the project file of a build
names a source that is absent at the build's tag, or a compiled file includes a missing header, the
file is taken from those snapshots (only these files; nothing present at the tag is replaced).

usage: overlay_missing.py <archive-repo> <tree> <project.vcxproj>
"""
import os, re, subprocess, sys

SNAPSHOTS = ('d37d3bc91b', '458fc4bfae')   # archive/xr_3da: files missed by the VSS conversion

repo, tree, proj = sys.argv[1:4]
x = open(proj, encoding='utf-8').read()
want = []
for m in re.finditer(r'<(ClCompile|ClInclude) Include="([^"]+)"( />|>(.*?)</\1>)', x):
    if 'ExcludedFromBuild' in (m.group(4) or ''):
        continue
    want.append(m.group(2))


def snap(rel):
    for c in SNAPSHOTS:
        names = subprocess.run(['git', '-C', repo, 'ls-tree', '--name-only', c, '--', os.path.dirname(rel) + '/'],
                               capture_output=True, text=True).stdout.split('\n')
        for n in names:
            if n.lower() == rel.lower():
                return subprocess.run(['git', '-C', repo, 'show', '%s:%s' % (c, n)], capture_output=True).stdout
    return None


added = []
seen = set()
queue = list(want)
while queue:
    p = os.path.normpath(queue.pop())
    if p.lower() in seen:
        continue
    seen.add(p.lower())
    d = os.path.dirname(p)
    if not os.path.exists(p):
        rel = os.path.relpath(p, tree).replace('\\', '/')
        b = snap(rel)
        if b is None:
            continue
        open(p, 'wb').write(b)
        added.append(rel)
    if p.lower().endswith(('.cpp', '.c', '.h', '.inl')):
        for inc in re.findall(r'^\s*#\s*include\s*"([^"]+)"', open(p, encoding='latin-1').read(), re.M):
            q = os.path.normpath(os.path.join(d, inc))
            if not os.path.exists(q):
                queue.append(q)
            elif q.lower() not in seen:
                queue.append(q)
for a in sorted(added):
    print('recovered', a)
print('%d files recovered' % len(added))
