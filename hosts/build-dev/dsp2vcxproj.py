"""Convert a Visual C++ 6 .dsp project of an X-Ray 1.0 development build into a .vcxproj.

The sources of the 2002-2003 builds come with VC6 .dsp files (and early VS.NET .vcproj files that
modern MSBuild cannot load). This script keeps everything the .dsp says about its Release
configuration: the list of sources, files excluded from the build, per-file switches (precompiled
header use, calling convention), the global compiler switches, defines, include dirs and libraries.
The generated project lives outside the museum tree and points to the original files.

usage: dsp2vcxproj.py <project.dsp or .vcproj> <out.vcxproj> [--name NAME] [--config "Win32 Release"]
                      [--props extra.props] [--type Application|DynamicLibrary]
"""
import argparse
import os
import re
import shlex
import uuid
from xml.etree import ElementTree
from xml.sax.saxutils import escape

SRC_EXT = {'.cpp': 'ClCompile', '.c': 'ClCompile', '.cxx': 'ClCompile', '.rc': 'ResourceCompile',
           '.h': 'ClInclude', '.hpp': 'ClInclude', '.inl': 'ClInclude'}


def flags(line):
    return shlex.split(line.replace('\\\\', '\\\\\\\\'), posix=True)


def parse(path, config):
    text = open(path, encoding='latin-1').read().splitlines()
    want = None
    files = []
    glob = {'cpp': [], 'link': [], 'type': None}
    cur = None           # current source block
    cond = None          # None = unconditional, True/False = inside !IF for wanted cfg or not
    in_files = False
    for raw in text:
        line = raw.strip()
        m = re.match(r'^# Microsoft Developer Studio Generated Build File.*', line)
        m = re.match(r'^# TARGTYPE "Win32 \(x86\) (.+)"', line)
        if m and glob['type'] is None:
            glob['type'] = 'DynamicLibrary' if 'Dynamic-Link' in m.group(1) else 'Application'
        m = re.match(r'^!(IF|ELSEIF)\s+"\$\(CFG\)" == "(.+)"', line)
        if m:
            cond = m.group(2).endswith(config)
            if want is None and cond:
                want = m.group(2)
            continue
        if line == '!ENDIF':
            cond = None
            continue
        if line == '!ELSE':
            cond = False if cond else cond
            continue
        active = cond is None or cond
        if line.startswith('# Begin Group') or line == '# Begin Target':
            in_files = True
        if line == '# Begin Source File':
            cur = {'path': None, 'exclude': False, 'add': [], 'sub': []}
            continue
        if line == '# End Source File':
            if cur and cur['path']:
                files.append(cur)
            cur = None
            continue
        if cur is not None:
            if line.startswith('SOURCE='):
                cur['path'] = line[len('SOURCE='):].strip('"')
            elif active and line.startswith('# PROP Exclude_From_Build'):
                cur['exclude'] = line.split()[-1] == '1'
            elif active and line.startswith('# ADD CPP'):
                cur['add'] += flags(line[len('# ADD CPP'):])
            elif active and line.startswith('# SUBTRACT CPP'):
                cur['sub'] += flags(line[len('# SUBTRACT CPP'):])
            continue
        if not in_files and active and cond is not None:
            if line.startswith('# ADD CPP'):
                glob['cpp'] = flags(line[len('# ADD CPP'):])
            elif line.startswith('# ADD LINK32'):
                glob['link'] = flags(line[len('# ADD LINK32'):])
    return glob, files


def cpp_opts(args):
    """Translate a VC6 switch list into vcxproj ClCompile metadata."""
    o = {'inc': [], 'def': []}
    i = 0
    while i < len(args):
        a = args[i]
        nxt = args[i + 1] if i + 1 < len(args) else None
        if a == '/I':
            o['inc'].append(nxt); i += 2; continue
        if a == '/D':
            o['def'].append(nxt); i += 2; continue
        if a.startswith('/Yu'):
            o['pch'] = 'Use'; o['pchfile'] = a[3:].strip('"') or None
        elif a.startswith('/Yc'):
            o['pch'] = 'Create'; o['pchfile'] = a[3:].strip('"') or None
        elif a == '/Gr':
            o['cc'] = 'FastCall'
        elif a == '/Gz':
            o['cc'] = 'StdCall'
        elif a == '/Gd':
            o['cc'] = 'Cdecl'
        elif a in ('/MT', '/MTd', '/MD', '/MDd'):
            o['rt'] = {'/MT': 'MultiThreaded', '/MTd': 'MultiThreadedDebug',
                       '/MD': 'MultiThreadedDLL', '/MDd': 'MultiThreadedDebugDLL'}[a]
        elif a == '/O2':
            o['opt'] = 'MaxSpeed'
        elif a == '/Od':
            o['opt'] = 'Disabled'
        elif a == '/Ox':
            o['opt'] = 'Full'
        i += 1
    return o


def vc7_sources(path):
    """Sources a .vcproj compiles in Release|Win32: normalised path -> path."""
    with open(path, 'rb') as f:
        root = ElementTree.fromstring(re.sub(r'<\?xml.*?\?>', '', f.read().decode('cp1251')))
    out = {}
    for f in root.iter('File'):
        off = any(c.get('Name') == 'Release|Win32' and c.get('ExcludedFromBuild', '').upper() == 'TRUE'
                  for c in f.iter('FileConfiguration'))
        p = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(path)), f.get('RelativePath')))
        if not off and SRC_EXT.get(os.path.splitext(p)[1].lower()) == 'ClCompile':
            out[os.path.normcase(p)] = p
    return out


def parse_vc7(path):
    """The same as parse() for a .vcproj: since early 2003 the engine has no .dsp at all."""
    with open(path, 'rb') as f:
        root = ElementTree.fromstring(re.sub(r'<\?xml.*?\?>', '', f.read().decode('cp1251')))
    PCH = {'0': None, '1': '/Yc', '3': '/Yu'}
    CC = {'0': '/Gd', '1': '/Gr', '2': '/Gz'}
    CRT = {'0': '/MT', '1': '/MTd', '2': '/MD', '3': '/MDd'}

    def switches(tool):
        o = []
        for i in re.split('[;,]', tool.get('AdditionalIncludeDirectories', '')):
            o += ['/I', i] if i else []
        for d in re.split('[;,]', tool.get('PreprocessorDefinitions', '')):
            o += ['/D', d] if d else []
        if PCH.get(tool.get('UsePrecompiledHeader')):
            o.append(PCH[tool.get('UsePrecompiledHeader')] + (tool.get('PrecompiledHeaderThrough') or ''))
        for key, table in (('CallingConvention', CC), ('RuntimeLibrary', CRT)):
            if tool.get(key) in table:
                o.append(table[tool.get(key)])
        return o

    glob = {'cpp': [], 'link': [], 'type': None}
    for c in root.find('Configurations'):
        if c.get('Name') == 'Release|Win32':
            glob['type'] = 'DynamicLibrary' if c.get('ConfigurationType') == '2' else 'Application'
            for t in c.iter('Tool'):
                if t.get('Name') == 'VCCLCompilerTool':
                    glob['cpp'] = switches(t)
                    glob['rtti'] = t.get('RuntimeTypeInfo', '').upper() == 'TRUE'
                if t.get('Name') == 'VCLinkerTool':
                    glob['link'] = t.get('AdditionalDependencies', '').split()
    files = []
    for f in root.iter('File'):
        cur = {'path': f.get('RelativePath'), 'exclude': False, 'add': [], 'sub': [], 'cpp': False}
        for c in f.iter('FileConfiguration'):
            if c.get('Name') == 'Release|Win32':
                cur['exclude'] = c.get('ExcludedFromBuild', '').upper() == 'TRUE'
                for t in c.iter('Tool'):
                    if t.get('Name') == 'VCCLCompilerTool':
                        cur['add'] = switches(t)
                        if t.get('UsePrecompiledHeader') == '0':
                            cur['sub'] = ['/YX']
                        cur['cpp'] = t.get('CompileAs') == '2'
        files.append(cur)
    # Lua is C built as C++ file by file; the one .c left without the switch (the dlmalloc allocator) is real C
    for cur in files:
        cur['c'] = any(x['cpp'] for x in files) and not cur['cpp'] and cur['path'].lower().endswith('.c')
    return glob, files


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('dsp')
    ap.add_argument('out')
    ap.add_argument('--name')
    ap.add_argument('--config', default='Win32 Release')
    ap.add_argument('--props', action='append', default=[])
    ap.add_argument('--type')
    ap.add_argument('--skip', action='append', default=[], help='source to leave out (basename)')
    ap.add_argument('--add', action='append', default=[], help='extra source (absolute path)')
    ap.add_argument('--vc7', help='.vcproj of the same project: the sources are the ones it compiles')
    ap.add_argument('--lib', action='append', default=[], help='extra library (path)')
    a = ap.parse_args()

    glob, files = parse_vc7(a.dsp) if a.dsp.lower().endswith('.vcproj') else parse(a.dsp, a.config)
    src_dir = os.path.dirname(os.path.abspath(a.dsp))
    out_dir = os.path.dirname(os.path.abspath(a.out))
    name = a.name or os.path.splitext(os.path.basename(a.dsp))[0]
    ptype = a.type or glob['type'] or 'Application'
    g = cpp_opts(glob['cpp'])
    libs = [x for x in glob['link'] if x.lower().endswith('.lib') and ':' not in x and '\\' not in x
            and not x.lower().startswith(('ogg_', 'theora_', 'vorbisfile_', 'openal32'))] + a.lib    # compat\include stands in for them (no-2265)

    def rel(p):
        return os.path.normpath(os.path.join(src_dir, p))

    # since August 2002 the author keeps only the VC7 project: the .dsp has the settings, the .vcproj has the sources
    vc7 = vc7_sources(a.vc7) if a.vc7 else None

    items = {}
    seen = set()
    for f in files:
        p = rel(f['path'])
        ext = os.path.splitext(p)[1].lower()
        kind = SRC_EXT.get(ext)
        if not kind:
            continue
        if os.path.basename(p).lower() in [s.lower() for s in a.skip]:
            continue
        meta = []
        if vc7 is not None and kind == 'ClCompile':
            key = os.path.normcase(p)
            if key not in vc7:
                continue
            seen.add(key)
            f['exclude'] = False
        if kind == 'ClCompile':
            if f['exclude']:
                meta.append('<ExcludedFromBuild>true</ExcludedFromBuild>')
            fo = cpp_opts(f['add'])
            sub = ' '.join(f['sub'])
            if 'pch' in fo:
                meta.append('<PrecompiledHeader>%s</PrecompiledHeader>' % ('Create' if fo['pch'] == 'Create' else 'Use'))
                if fo.get('pchfile'):
                    meta.append('<PrecompiledHeaderFile>%s</PrecompiledHeaderFile>' % escape(fo['pchfile']))
            elif re.search(r'/Y[ucX]', sub):
                meta.append('<PrecompiledHeader>NotUsing</PrecompiledHeader>')
            if f.get('c'):
                meta.append('<CompileAs>CompileAsC</CompileAs>')
            if 'cc' in fo:
                meta.append('<CallingConvention>%s</CallingConvention>' % fo['cc'])
            if fo['def']:
                meta.append('<PreprocessorDefinitions>%s;%%(PreprocessorDefinitions)</PreprocessorDefinitions>' % escape(';'.join(fo['def'])))
            if fo['inc']:
                meta.append('<AdditionalIncludeDirectories>%s;%%(AdditionalIncludeDirectories)</AdditionalIncludeDirectories>' % escape(';'.join(os.path.join(src_dir, i) for i in fo['inc'])))
        elif kind == 'ResourceCompile' and f['exclude']:
            meta.append('<ExcludedFromBuild>true</ExcludedFromBuild>')
        items.setdefault(kind, []).append((p, meta))
    for key in sorted((vc7 or {}).keys() - seen):
        if os.path.basename(key).lower() not in [s.lower() for s in a.skip]:
            items['ClCompile'].append((vc7[key], []))
    for p in a.add:
        items.setdefault('ClCompile', []).append((os.path.abspath(p), ['<PrecompiledHeader>NotUsing</PrecompiledHeader>']))

    pch = g.get('pch')
    inc = [os.path.normpath(os.path.join(src_dir, i)) for i in g['inc']] + [src_dir]
    defs = [d for d in g['def'] if d not in ('_MBCS',)]
    out = []
    w = out.append
    w('<?xml version="1.0" encoding="utf-8"?>')
    w('<!-- generated by hosts/build-dev/dsp2vcxproj.py from %s; do not edit -->' % escape(os.path.basename(a.dsp)))
    w('<Project DefaultTargets="Build" xmlns="http://schemas.microsoft.com/developer/msbuild/2003">')
    w('  <ItemGroup Label="ProjectConfigurations">')
    w('    <ProjectConfiguration Include="Release|Win32"><Configuration>Release</Configuration><Platform>Win32</Platform></ProjectConfiguration>')
    w('  </ItemGroup>')
    w('  <PropertyGroup Label="Globals">')
    w('    <ProjectGuid>{%s}</ProjectGuid>' % str(uuid.uuid5(uuid.NAMESPACE_URL, 'xrb/' + name)).upper())
    w('    <RootNamespace>%s</RootNamespace>' % name)
    w('    <ProjectName>%s</ProjectName>' % name)
    w('    <XrbSourceDir>%s\\</XrbSourceDir>' % escape(src_dir))
    w('  </PropertyGroup>')
    w('  <Import Project="$(VCTargetsPath)\\Microsoft.Cpp.Default.props" />')
    w('  <PropertyGroup Label="Configuration">')
    w('    <ConfigurationType>%s</ConfigurationType>' % ptype)
    w('    <CharacterSet>MultiByte</CharacterSet>')
    w('    <WholeProgramOptimization>false</WholeProgramOptimization>')
    w('  </PropertyGroup>')
    w('  <Import Project="$(VCTargetsPath)\\Microsoft.Cpp.props" />')
    for p in a.props:
        w('  <Import Project="%s" />' % escape(os.path.abspath(p)))
    w('  <ItemDefinitionGroup>')
    w('    <ClCompile>')
    w('      <PreprocessorDefinitions>%s;%%(PreprocessorDefinitions)</PreprocessorDefinitions>' % escape(';'.join(defs)))
    w('      <AdditionalIncludeDirectories>%s;%%(AdditionalIncludeDirectories)</AdditionalIncludeDirectories>' % escape(';'.join(inc)))
    w('      <RuntimeLibrary>%s</RuntimeLibrary>' % g.get('rt', 'MultiThreaded'))
    w('      <CallingConvention>%s</CallingConvention>' % g.get('cc', 'Cdecl'))
    w('      <Optimization>%s</Optimization>' % g.get('opt', 'MaxSpeed'))
    if glob.get('rtti'):            # xrCDB: xr_delete needs dynamic_cast since November 2003, the props turn RTTI off there
        w('      <RuntimeTypeInfo>true</RuntimeTypeInfo>')
    if pch:
        w('      <PrecompiledHeader>Use</PrecompiledHeader>')
        w('      <PrecompiledHeaderFile>%s</PrecompiledHeaderFile>' % escape(g.get('pchfile') or 'stdafx.h'))
    w('    </ClCompile>')
    w('    <Link>')
    w('      <AdditionalDependencies>%s;%%(AdditionalDependencies)</AdditionalDependencies>' % escape(';'.join(libs)))
    w('      <SubSystem>Windows</SubSystem>')
    w('    </Link>')
    w('  </ItemDefinitionGroup>')
    for kind in ('ClCompile', 'ResourceCompile', 'ClInclude'):
        if kind not in items:
            continue
        w('  <ItemGroup>')
        for p, meta in items[kind]:
            if meta:
                w('    <%s Include="%s">%s</%s>' % (kind, escape(p), ''.join(meta), kind))
            else:
                w('    <%s Include="%s" />' % (kind, escape(p)))
        w('  </ItemGroup>')
    w('  <Import Project="$(VCTargetsPath)\\Microsoft.Cpp.targets" />')
    w('</Project>')
    os.makedirs(out_dir, exist_ok=True)
    with open(a.out, 'w', encoding='utf-8', newline='\n') as fh:
        fh.write('\n'.join(out) + '\n')
    n = sum(1 for k in items.get('ClCompile', []) if '<ExcludedFromBuild>true</ExcludedFromBuild>' not in k[1])
    print('%s: %s, %d sources to compile' % (name, ptype, n))


if __name__ == '__main__':
    main()
