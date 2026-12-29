"""Сборка экспоната funnystalker: движок, звук, RendererNG и хост xrBridge.exe. Зовётся из build.ps1.

Окружение Visual Studio, правку путей xrLuaFix и список готовых библиотек берём у самого движка
(museum/funnystalker/tools/bench/stand_build.py) — так же его собирает автор.
"""
import argparse
import glob
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
TREE = os.path.join(ROOT, "museum", "funnystalker")
sys.path.insert(0, os.path.join(TREE, "tools", "bench"))
import stand_build  # noqa: E402


class Report:
    def say(self, text=""):
        print("   " + str(text), flush=True)
    note = say


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rebuild", action="store_true")
    ap.add_argument("--jobs", type=int, default=3, help="проектов разом: большие PCH рендера упираются в память")
    a = ap.parse_args()
    rep = Report()
    env, _ = stand_build.toolchain(rep)
    env["XR_UNITY"] = "1"                       # unity-сборка: в разы быстрее (исключения — props/)
    env["XR_RENDERERS"] = "NG;Null"             # DG — те же исходники под другим именем, второй раз не собираем
    env.pop("NoDefaultCurrentDirectoryInExePath", None)     # ломает вызов minilua/BuildVm в проекте LuaJIT
    if not stand_build.patch_xrluafix(rep):
        return 1

    src = os.path.join(TREE, "src")
    for f in glob.glob(os.path.join(HERE, "props", "*")):
        shutil.copy2(f, src)
    host = os.path.join(src, "Apps", "xrBridge")
    os.makedirs(os.path.join(host, "common"), exist_ok=True)
    for f in glob.glob(os.path.join(HERE, "xrBridge", "*")):
        shutil.copy2(f, host)
    for f in glob.glob(os.path.join(ROOT, "hosts", "common", "*")):
        shutil.copy2(f, os.path.join(host, "common"))
    shutil.copy2(os.path.join(src, "Apps", "xrFrame", "packages.config"), host)

    logs = os.path.join(TREE, "build", "xrb")
    os.makedirs(logs, exist_ok=True)
    msbuild = stand_build.which("msbuild", env)

    def run(what, project, *more):
        cmd = [msbuild, project, "-nologo", "-v:minimal", "-m:%d" % a.jobs, "-p:Configuration=Mixed", "-p:Platform=x64",
               "-flp:LogFile=%s;Verbosity=normal" % os.path.join(logs, what + ".log")] + list(more)
        rep.say("%s: журнал %s" % (what, os.path.join(logs, what + ".log")))
        return subprocess.call(cmd, env=env, cwd=TREE)

    suffix = ":Rebuild" if a.rebuild else ""
    # через решение: порядок LuaJIT <- BuildVm/minilua записан только в нём
    if run("engine", os.path.join(src, "engine.sln"),
           "-t:Engine\\Sound\\xrSound%s;Engine\\Render\\xrRenderNG%s" % (suffix, suffix)):
        return 1
    if run("host", os.path.join(host, "xrBridge.vcxproj"), "-t:Rebuild" if a.rebuild else "-t:Build",
           "-p:SolutionDir=%s/" % src.replace("\\", "/"), "-p:BuildProjectReferences=false"):
        return 1
    stand_build.runtime_files({"cfg": "Mixed"}, rep, env)
    return 0


if __name__ == "__main__":
    sys.exit(main())
