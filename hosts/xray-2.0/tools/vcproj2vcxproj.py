"""VS2008 .vcproj -> MSBuild .vcxproj for the X-Ray 2.0 tree (Visual Studio 2019+ has no vcupgrade).

One configuration of the original project (default `Release|x64`) becomes the only configuration of the
new project; the .vcxproj is written next to the .vcproj (the museum tree is reset on every build).
Only what the 2.0 projects use is converted (see the maps below); unknown attributes are reported.

    python vcproj2vcxproj.py <sources dir> [--config "Release|x64"] [--project name ...]
"""
import argparse, os, re, sys, xml.etree.ElementTree as ET
from xml.sax.saxutils import escape

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import xr2_sln

CONFIG_TYPE = {'1': 'Application', '2': 'DynamicLibrary', '4': 'StaticLibrary', '10': 'Utility'}
CHARSET = {'0': 'NotSet', '1': 'Unicode', '2': 'MultiByte'}
ENUMS = {
    'Optimization': {'0': 'Disabled', '1': 'MinSpace', '2': 'MaxSpeed', '3': 'Full', '4': 'Custom'},
    'InlineFunctionExpansion': {'0': 'Default', '1': 'OnlyExplicitInline', '2': 'AnySuitable'},
    'FavorSizeOrSpeed': {'0': 'Neither', '1': 'Speed', '2': 'Size'},
    'ExceptionHandling': {'0': 'false', '1': 'Sync', '2': 'Async'},
    'FloatingPointModel': {'0': 'Precise', '1': 'Strict', '2': 'Fast'},
    'RuntimeLibrary': {'0': 'MultiThreaded', '1': 'MultiThreadedDebug', '2': 'MultiThreadedDLL', '3': 'MultiThreadedDebugDLL'},
    'UsePrecompiledHeader': {'0': 'NotUsing', '1': 'Create', '2': 'Use'},
    'WarningLevel': {'0': 'TurnOffAllWarnings', '1': 'Level1', '2': 'Level2', '3': 'Level3', '4': 'Level4'},
    'DebugInformationFormat': {'0': None, '1': 'OldStyle', '3': 'ProgramDatabase', '4': 'ProgramDatabase'},
    'CompileAs': {'0': 'Default', '1': 'CompileAsC', '2': 'CompileAsCpp'},
}
# VCCLCompilerTool attribute -> ClCompile element (None: dropped on purpose)
CL = {
    'AdditionalIncludeDirectories': 'AdditionalIncludeDirectories', 'PreprocessorDefinitions': 'PreprocessorDefinitions',
    'AdditionalOptions': 'AdditionalOptions', 'DisableSpecificWarnings': 'DisableSpecificWarnings',
    'StringPooling': 'StringPooling', 'BufferSecurityCheck': 'BufferSecurityCheck',
    'EnableFiberSafeOptimizations': 'EnableFiberSafeOptimizations', 'EnableIntrinsicFunctions': 'IntrinsicFunctions',
    'OmitFramePointers': 'OmitFramePointers', 'EnableFunctionLevelLinking': 'FunctionLevelLinking',
    'RuntimeTypeInfo': 'RuntimeTypeInfo', 'ForceConformanceInForLoopScope': 'ForceConformanceInForLoopScope',
    'PrecompiledHeaderThrough': 'PrecompiledHeaderFile', 'PrecompiledHeaderFile': 'PrecompiledHeaderOutputFile',
    'ForcedIncludeFiles': 'ForcedIncludeFiles', 'TreatWChar_tAsBuiltInType': 'TreatWChar_tAsBuiltInType',
    'Optimization': 'Optimization', 'InlineFunctionExpansion': 'InlineFunctionExpansion',
    'FavorSizeOrSpeed': 'FavorSizeOrSpeed', 'ExceptionHandling': 'ExceptionHandling',
    'FloatingPointModel': 'FloatingPointModel', 'RuntimeLibrary': 'RuntimeLibrary',
    'UsePrecompiledHeader': 'PrecompiledHeader', 'WarningLevel': 'WarningLevel',
    'DebugInformationFormat': 'DebugInformationFormat', 'CompileAs': 'CompileAs',
    # dropped: VS2008-only, x86-only or per-tool output paths (defaults of the new project are used)
    'MinimalRebuild': None, 'Detect64BitPortabilityProblems': None, 'SmallerTypeCheck': None,
    'EnableEnhancedInstructionSet': None, 'SuppressStartupBanner': None, 'AssemblerListingLocation': None,
    'ObjectFile': None, 'ProgramDataBaseFileName': None, 'WholeProgramOptimization': None, 'Name': None,
}
LINK = {
    'AdditionalDependencies': 'AdditionalDependencies', 'AdditionalLibraryDirectories': 'AdditionalLibraryDirectories',
    'AdditionalOptions': 'AdditionalOptions', 'DelayLoadDLLs': 'DelayLoadDLLs', 'OutputFile': 'OutputFile',
    'GenerateDebugInformation': 'GenerateDebugInformation', 'ProgramDatabaseFile': 'ProgramDatabaseFile',
    'ImportLibrary': 'ImportLibrary', 'ModuleDefinitionFile': 'ModuleDefinitionFile',
    'EntryPointSymbol': 'EntryPointSymbol', 'IgnoreDefaultLibraryNames': 'IgnoreSpecificDefaultLibraries',
    'SupportUnloadOfDelayLoadedDLL': 'SupportUnloadOfDelayLoadedDLL', 'GenerateMapFile': 'GenerateMapFile',
    'MapFileName': 'MapFileName', 'MapExports': 'MapExports',
    'SubSystem': ('SubSystem', {'0': None, '1': 'Console', '2': 'Windows'}),
    'TargetMachine': ('TargetMachine', {'1': 'MachineX86', '17': 'MachineX64'}),
    'LargeAddressAware': ('LargeAddressAware', {'0': None, '1': 'false', '2': 'true'}),
    'OptimizeReferences': ('OptimizeReferences', {'0': None, '1': 'false', '2': 'true'}),
    'EnableCOMDATFolding': ('EnableCOMDATFolding', {'0': None, '1': 'false', '2': 'true'}),
    'RandomizedBaseAddress': ('RandomizedBaseAddress', {'0': None, '1': 'false', '2': 'true'}),
    'DataExecutionPrevention': ('DataExecutionPrevention', {'0': None, '1': 'false', '2': 'true'}),
    'FixedBaseAddress': ('FixedBaseAddress', {'0': None, '1': 'false', '2': 'true'}),
    'LinkIncremental': None, 'OptimizeForWindows98': None, 'SuppressStartupBanner': None, 'Name': None,
}
LIB = {'OutputFile': 'OutputFile', 'AdditionalLibraryDirectories': 'AdditionalLibraryDirectories',
       'AdditionalDependencies': 'AdditionalDependencies', 'AdditionalOptions': 'AdditionalOptions',
       'SuppressStartupBanner': None, 'Name': None}
RC = {'PreprocessorDefinitions': 'PreprocessorDefinitions', 'AdditionalIncludeDirectories': 'AdditionalIncludeDirectories',
      'Culture': 'Culture', 'ResourceOutputFileName': None, 'Name': None}

COMPILE_EXT = {'.c', '.cpp', '.cc', '.cxx'}
INCLUDE_EXT = {'.h', '.hpp', '.hxx', '.inl', '.ipp'}

warnings = []


def macros(v, user=None):
    """VS2008 macros -> MSBuild ones; user macros of .vsprops expanded."""
    if v is None:
        return v
    for k, val in (user or {}).items():
        v = v.replace('$(%s)' % k, val)
    v = (v.replace('$(PlatformName)', '$(Platform)').replace('$(ConfigurationName)', '$(Configuration)')
          .replace('$(InputName)', '%(Filename)').replace('$(InputFileName)', '%(Filename)%(Extension)')
          .replace('$(InputDir)', '%(RootDir)%(Directory)').replace('$(InputPath)', '%(FullPath)')
          .replace('$(InputExt)', '%(Extension)'))
    return v


def listval(v):
    """VS2008 lists: ';' or ',' (defines, include dirs), spaces (libs), line breaks (options)."""
    return v


def tool_items(tool, table, user, where):
    out = []
    for k, v in tool.attrib.items():
        if k not in table:
            warnings.append('%s: %s.%s=%r not converted' % (where, tool.get('Name'), k, v[:60]))
            continue
        m = table[k]
        if m is None:
            continue
        if isinstance(m, tuple):
            name, en = m
            if v not in en:
                warnings.append('%s: %s.%s=%r unknown value' % (where, tool.get('Name'), k, v))
                continue
            v = en[v]
            if v is None:
                continue
            out.append((name, v))
            continue
        if k in ENUMS:
            if v not in ENUMS[k]:
                warnings.append('%s: %s=%r unknown value' % (where, k, v))
                continue
            v = ENUMS[k][v]
            if v is None:
                continue
        v = macros(v, user)
        if k == 'AdditionalOptions':
            v = re.sub(r'\s+', ' ', v).strip()
        elif k == 'AdditionalDependencies':
            v = ';'.join(re.findall(r'"[^"]*"|\S+', v)).replace('"', '')
        elif k in ('PreprocessorDefinitions', 'AdditionalIncludeDirectories', 'AdditionalLibraryDirectories',
                   'DisableSpecificWarnings', 'DelayLoadDLLs', 'IgnoreDefaultLibraryNames', 'ForcedIncludeFiles'):
            v = ';'.join(x.strip().strip('"') for x in re.split(r'[;,]', v) if x.strip())
            if k == 'AdditionalIncludeDirectories':
                # STLport -> MSVC STL (xrb.override.props)
                v = ';'.join(x for x in v.split(';') if not re.search(r'[\\/]stlport$', x.rstrip('\\/'), re.I))
        elif k == 'Culture':
            v = '0x%04x' % int(v)
        out.append((name_of(m), v))
    return out


def name_of(m):
    return m


def read_vsprops(paths, base):
    """User macros and tool defaults of inherited .vsprops (the UpgradeFromVC* sheets of VS are ignored)."""
    user, tools = {}, {}
    for p in [x for x in (paths or '').split(';') if x]:
        if p.startswith('$(VCInstallDir)'):
            continue
        f = os.path.normpath(os.path.join(base, p))
        r = ET.parse(f).getroot()
        for m in r.iter('UserMacro'):
            user[m.get('Name')] = m.get('Value')
        for t in r.findall('Tool'):
            tools.setdefault(t.get('Name'), {}).update(t.attrib)
    return user, tools


def files(node, out):
    for f in node.findall('File'):
        out.append(f)
        files(f, out)          # nested <File> (sub-files) are rare but legal
    for flt in node.findall('Filter'):
        files(flt, out)
    return out


def lib_output(src, proj, config):
    """Output .lib of a static library (or import .lib of a DLL), macros of the project itself resolved."""
    path = os.path.join(src, proj['path'])
    root = ET.parse(path).getroot()
    cfg = next((c for c in root.iter('Configuration') if c.get('Name') == config), None)
    if cfg is None or cfg.get('ConfigurationType') not in ('2', '4'):
        return None
    if cfg.get('ConfigurationType') == '2':
        # DLL: its import library (ImportLibrary, else next to the .dll)
        t = next((t for t in cfg.findall('Tool') if t.get('Name') == 'VCLinkerTool'), None)
        out = t.get('ImportLibrary') if t is not None else None
        if not out and t is not None and t.get('OutputFile'):
            out = os.path.splitext(t.get('OutputFile'))[0] + '.lib'
    else:
        t = next((t for t in cfg.findall('Tool') if t.get('Name') == 'VCLibrarianTool'), None)
        out = t.get('OutputFile') if t is not None else None
    if not out:
        out = '$(OutDir)$(ProjectName).lib'
    name = root.get('Name', proj['name'])
    target = name
    if t is not None and t.get('OutputFile'):
        target = os.path.splitext(re.split(r'[\\/]', t.get('OutputFile'))[-1])[0].replace('$(ProjectName)', name)
    out = macros(out.replace('$(ProjectName)', name).replace('$(TargetName)', target))
    if '$(OutDir)' in out:
        outdir = macros(cfg.get('OutputDirectory', '$(SolutionDir)$(Configuration)')).replace('$(ProjectName)', name)
        out = out.replace('$(OutDir)', outdir.rstrip('/\\') + '\\')
    return out


def convert(src, proj, config='Release|x64', toolset='v143', dep_libs=()):
    path = os.path.join(src, proj['path'])
    base = os.path.dirname(path)
    root = ET.parse(path).getroot()
    cfg = next((c for c in root.iter('Configuration') if c.get('Name') == config), None)
    if cfg is None:
        raise SystemExit('%s: no configuration %s' % (proj['name'], config))
    confname, platform = config.split('|')
    user, sheet_tools = read_vsprops(cfg.get('InheritedPropertySheets'), base)
    tools = {}
    for name, attrs in sheet_tools.items():
        t = ET.Element('Tool', attrs)
        tools[name] = t
    for t in cfg.findall('Tool'):
        if t.get('Name') in tools:
            tools[t.get('Name')].attrib.update(t.attrib)
        else:
            tools[t.get('Name')] = t
    ctype = CONFIG_TYPE[cfg.get('ConfigurationType', '1')]
    where = proj['name']
    outdir = macros(cfg.get('OutputDirectory', '$(SolutionDir)$(Configuration)'), user).rstrip('/\\') + '\\'
    intdir = macros(cfg.get('IntermediateDirectory', '$(Configuration)'), user).rstrip('/\\') + '\\'
    if proj.get('extra'):
        # cs core/script are both called "core"/"script" like xray projects: separate intermediates
        intdir = intdir.replace('$(ProjectName)', proj['name'])
    cl = tool_items(tools['VCCLCompilerTool'], CL, user, where) if 'VCCLCompilerTool' in tools else []
    link = tool_items(tools['VCLinkerTool'], LINK, user, where) if ctype in ('Application', 'DynamicLibrary') and 'VCLinkerTool' in tools else []
    lib = tool_items(tools['VCLibrarianTool'], LIB, user, where) if ctype == 'StaticLibrary' and 'VCLibrarianTool' in tools else []
    rc = tool_items(tools['VCResourceCompilerTool'], RC, user, where) if 'VCResourceCompilerTool' in tools else []
    if ctype in ('Application', 'DynamicLibrary') and dep_libs:
        # VS2008 linked the outputs of the solution dependencies (Link Library Dependencies); no ProjectReference here
        d = dict(link)
        d['AdditionalDependencies'] = ';'.join([x for x in d.get('AdditionalDependencies', '').split(';') if x] + list(dep_libs))
        link = [(k, v) for k, v in link if k != 'AdditionalDependencies'] + [('AdditionalDependencies', d['AdditionalDependencies'])]
    target = dict(link + lib).get('OutputFile')
    tname, text = None, None
    if target:
        tn = re.split(r'[\\/]', target)[-1]
        tname, text = os.path.splitext(tn)

    items, objs = [], {}
    for f in files(root.find('Files'), []):
        rel = f.get('RelativePath')
        ext = os.path.splitext(rel)[1].lower()
        fc = next((x for x in f.findall('FileConfiguration') if x.get('Name') == config), None)
        excluded = fc is not None and fc.get('ExcludedFromBuild') == 'true'
        meta = []
        kind = 'None'
        if ext in COMPILE_EXT:
            kind = 'ClCompile'
        elif ext in INCLUDE_EXT:
            kind = 'ClInclude'
        elif ext == '.rc':
            kind = 'ResourceCompile'
        if fc is not None:
            for t in fc.findall('Tool'):
                n = t.get('Name')
                if n == 'VCCLCompilerTool':
                    meta += tool_items(t, CL, user, '%s %s' % (where, rel))
                elif n == 'VCCustomBuildTool' and len(t.attrib) > 1 and not excluded:
                    kind = 'CustomBuild'
                    meta += [('Command', macros(t.get('CommandLine', ''), user)),
                             ('Outputs', macros(t.get('Outputs', ''), user)),
                             ('Message', macros(t.get('Description', ''), user))]
                    if t.get('AdditionalDependencies'):
                        meta.append(('AdditionalInputs', macros(t.get('AdditionalDependencies'), user)))
                elif n == 'VCResourceCompilerTool':
                    meta += tool_items(t, RC, user, '%s %s' % (where, rel))
        if kind == 'ClCompile' and not excluded:
            # same file name in different folders of one project -> separate object files
            stem = os.path.splitext(os.path.basename(rel))[0].lower()
            objs[stem] = objs.get(stem, 0) + 1
            if objs[stem] > 1:
                meta.append(('ObjectFileName', '$(IntDir)%s_%d.obj' % (stem, objs[stem])))
        if excluded:
            meta.append(('ExcludedFromBuild', 'true'))
        items.append((kind, rel, meta))

    x = []
    w = x.append
    w('<?xml version="1.0" encoding="utf-8"?>')
    w('<!-- generated by hosts/xray-2.0/tools/vcproj2vcxproj.py from %s (%s) -->' % (os.path.basename(path), config))
    w('<Project DefaultTargets="Build" xmlns="http://schemas.microsoft.com/developer/msbuild/2003">')
    w('  <ItemGroup Label="ProjectConfigurations">')
    w('    <ProjectConfiguration Include="%s|%s"><Configuration>%s</Configuration><Platform>%s</Platform></ProjectConfiguration>'
      % (confname, platform, confname, platform))
    w('  </ItemGroup>')
    w('  <PropertyGroup Label="Globals">')
    w('    <ProjectGuid>{%s}</ProjectGuid>' % proj['guid'])
    w('    <ProjectName>%s</ProjectName>' % escape(root.get('Name', proj['name'])))
    w('    <RootNamespace>%s</RootNamespace>' % escape(re.sub(r'\W', '_', proj['name'])))
    w('    <WindowsTargetPlatformVersion>10.0</WindowsTargetPlatformVersion>')
    w('  </PropertyGroup>')
    w('  <Import Project="$(VCTargetsPath)\\Microsoft.Cpp.Default.props" />')
    w('  <PropertyGroup Label="Configuration">')
    w('    <ConfigurationType>%s</ConfigurationType>' % ctype)
    w('    <PlatformToolset>%s</PlatformToolset>' % toolset)
    w('    <CharacterSet>%s</CharacterSet>' % CHARSET.get(cfg.get('CharacterSet', '0'), 'NotSet'))
    w('    <WholeProgramOptimization>false</WholeProgramOptimization>')
    w('  </PropertyGroup>')
    w('  <Import Project="$(VCTargetsPath)\\Microsoft.Cpp.props" />')
    w('  <PropertyGroup>')
    w('    <OutDir>%s</OutDir>' % escape(outdir))
    w('    <IntDir>%s</IntDir>' % escape(intdir))
    if tname:
        w('    <TargetName>%s</TargetName>' % escape(macros(tname, user)))
        w('    <TargetExt>%s</TargetExt>' % escape(text))
    w('    <LinkIncremental>false</LinkIncremental>')
    w('  </PropertyGroup>')
    w('  <ItemDefinitionGroup>')
    for tag, vals in (('ClCompile', cl), ('Link', link), ('Lib', lib), ('ResourceCompile', rc)):
        if vals:
            w('    <%s>' % tag)
            for k, v in vals:
                if tag != 'ResourceCompile' and k in ('PreprocessorDefinitions', 'AdditionalIncludeDirectories',
                                                       'AdditionalDependencies', 'AdditionalLibraryDirectories',
                                                       'DisableSpecificWarnings', 'DelayLoadDLLs'):
                    v = v + ';%%(%s)' % k
                if k == 'AdditionalOptions':
                    v = v + ' %(AdditionalOptions)'
                w('      <%s>%s</%s>' % (k, escape(v), k))
            w('    </%s>' % tag)
    w('  </ItemDefinitionGroup>')
    w('  <ItemGroup>')
    for kind, rel, meta in items:
        if not meta:
            w('    <%s Include="%s" />' % (kind, escape(rel)))
            continue
        w('    <%s Include="%s">' % (kind, escape(rel)))
        for k, v in meta:
            if k in ('PreprocessorDefinitions', 'DisableSpecificWarnings', 'AdditionalIncludeDirectories'):
                v = v + ';%%(%s)' % k
            w('      <%s>%s</%s>' % (k, escape(v), k))
        w('    </%s>' % kind)
    w('  </ItemGroup>')
    w('  <Import Project="$(XrbOverrideProps)" Condition="\'$(XrbOverrideProps)\' != \'\'" />')
    w('  <Import Project="$(VCTargetsPath)\\Microsoft.Cpp.targets" />')
    w('</Project>')
    out = os.path.splitext(path)[0] + '.vcxproj'
    with open(out, 'w', encoding='utf-8', newline='\r\n') as fh:
        fh.write('\n'.join(x) + '\n')
    return out


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('src')
    ap.add_argument('--config', default='Release|x64')
    ap.add_argument('--toolset', default='v143')
    ap.add_argument('--project', nargs='*')
    ap.add_argument('--list', help='write "name<TAB>vcxproj" in build order to this file')
    a = ap.parse_args()
    projs = xr2_sln.load(a.src)
    order = xr2_sln.closure(projs)
    if a.project:
        order = [p for p in order if p['name'] in a.project]
    lines = []
    libs = {g: lib_output(a.src, p, a.config) for g, p in projs.items() if p['path'].endswith('.vcproj') and os.path.isfile(os.path.join(a.src, p['path']))}
    for p in order:
        # VS2008 static libraries carried the outputs of their own dependencies (Link Library Dependencies):
        # an executable or DLL links the whole closure of static libraries (and import libraries of DLLs) below it;
        # skipped projects (the editor) are not built, so they are not linked either
        seen, stack = [], list(p['deps'])
        while stack:
            d = stack.pop(0)
            if d in seen or d not in projs or projs[d]['name'] in xr2_sln.SKIP:
                continue
            seen.append(d)
            stack += projs[d]['deps']
        dep_libs = [libs[d] for d in seen if libs.get(d)]
        lines.append('%s\t%s' % (p['name'], convert(a.src, p, a.config, a.toolset, dep_libs)))
    if a.list:
        with open(a.list, 'w', encoding='utf-8') as fh:
            fh.write('\n'.join(lines) + '\n')
    for wmsg in warnings:
        print('warning:', wmsg)
    print('%d projects converted' % len(lines))
