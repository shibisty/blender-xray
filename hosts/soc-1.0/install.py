"""Ставит проект xrBridgeGame в дерево исходников X-Ray 1.0 (museum/soc-1.0) и пишет XR_3DA_xrb.sln.

Оригинальные файлы дерева не меняются: добавляется каталог xr_3da/xrBridgeGame и новое решение рядом с
XR_3DA.sln. Запускать после каждой правки кода хоста (копирует заново).

    python hosts/soc-1.0/install.py [путь к museum/soc-1.0]
"""
import os
import re
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
PROJECT_GUID = "{6B0A9E27-5C1E-4C61-9D7B-0B1E2A5F7C31}"
XR_3DA_GUID = "{2578C6D8-660D-48AE-9322-7422F8664F06}"
VCPROJ_GUID = "{8BC9CEB8-8B4A-11D0-8D11-00A0C91BC942}"


def main():
    tree = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.join(ROOT, "museum", "soc-1.0")
    xr3da = os.path.join(tree, "trunk", "xr_3da")
    sln_src = os.path.join(xr3da, "XR_3DA.sln")
    if not os.path.isfile(sln_src):
        sys.exit(f"не найдено {sln_src}: укажи путь к дереву X-Ray 1.0 (корень с trunk/)")

    # 1. исходники хоста + общие заголовки протокола
    dst = os.path.join(xr3da, "xrBridgeGame")
    if os.path.isdir(dst):
        shutil.rmtree(dst)
    shutil.copytree(os.path.join(HERE, "xrBridgeGame"), dst)
    shutil.copytree(os.path.join(ROOT, "hosts", "common"), os.path.join(dst, "common"))
    print("скопировано:", dst)

    # 2. решение = оригинальное + наш проект (зависит от XR_3DA: нужен xr_3da.lib)
    with open(sln_src, "r", encoding="utf-8-sig", errors="replace") as f:
        sln = f.read().replace("\r\n", "\n")
    if PROJECT_GUID in sln:
        sys.exit("XR_3DA.sln уже содержит xrBridgeGame — дерево изменено вручную?")

    block = (
        f'Project("{VCPROJ_GUID}") = "xrBridgeGame", "xrBridgeGame\\xrBridgeGame.vcproj", "{PROJECT_GUID}"\n'
        f"\tProjectSection(ProjectDependencies) = postProject\n"
        f"\t\t{XR_3DA_GUID} = {XR_3DA_GUID}\n"
        f"\tEndProjectSection\n"
        f"EndProject\n"
    )
    sln = sln.replace("\nGlobal\n", "\n" + block + "Global\n", 1)

    configs = re.findall(r"^\t\t(\S+\|Win32) = \S+\|Win32", sln.split("GlobalSection(SolutionConfigurationPlatforms)")[1]
                         .split("EndGlobalSection")[0], re.M)
    lines = []
    for c in configs:
        base = c.split("|")[0]
        ours = "Debug" if base.startswith("Debug") else "Mixed" if base.startswith("Mixed") else "Release"
        lines.append(f"\t\t{PROJECT_GUID}.{c}.ActiveCfg = {ours}|Win32\n")
        if "Dedicated" not in base:
            lines.append(f"\t\t{PROJECT_GUID}.{c}.Build.0 = {ours}|Win32\n")
    marker = "GlobalSection(ProjectConfigurationPlatforms) = postSolution\n"
    sln = sln.replace(marker, marker + "".join(lines), 1)

    sln_dst = os.path.join(xr3da, "XR_3DA_xrb.sln")
    with open(sln_dst, "w", encoding="utf-8-sig", newline="") as f:
        f.write(sln.replace("\n", "\r\n"))
    print("решение:", sln_dst)
    print("сборка: VS2005, конфигурация Release (или Mixed), проект xrBridgeGame -> x:\\binaries_xrb\\xrGame.dll")


if __name__ == "__main__":
    main()
