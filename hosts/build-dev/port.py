"""Carry the compile patch of one development build over to the next one.

The builds are a few hundred commits apart, so most of a patch still applies. The patch is committed on top of its own
tag in a scratch clone and cherry-picked onto the new tag, i.e. merged three-way. Files the patch had to add and the
archive has by the new date are taken from the archive. What git cannot merge is listed; conflicted places keep the
version of the archive, and the whole patch of such a file is printed for a manual look.

usage: port.py <archive clone> <old tag> <old patch> <new tag> <new source folder>
Next: build, fix what is left in <new source folder>, then save the patch:
  git -C <src> add -AN . && git -C <src> diff --ignore-space-at-eol > <build>/0001-<tag>-compile.patch
"""
import os
import subprocess
import sys

DIRS = ['xr_3da', 'xrLC', 'Editor/Edit', 'xrCore', 'NvTriStrip', 'xrParticles', 'xrLUA']


def git(src, *args, check=True):
    r = subprocess.run(['git', '-C', src, '-c', 'user.name=port', '-c', 'user.email=port@localhost', '-c',
                        'core.autocrlf=false', *args], capture_output=True, text=True, encoding='utf-8', errors='replace')
    if check and r.returncode:
        sys.exit('git %s\n%s%s' % (' '.join(args), r.stdout, r.stderr))
    return r.stdout


def merge(src, name):
    """Hunk by hunk; where both sides changed the same lines, the version of the archive stays."""
    sides = []
    for stage in '213':                                     # new tag, old tag, patch
        p = os.path.join(src, '.git', 'port.' + stage)
        with open(p, 'wb') as f:
            f.write(subprocess.check_output(['git', '-C', src, 'show', ':%s:%s' % (stage, name)]).replace(b'\r\n', b'\n'))
        sides.append(p)
    r = subprocess.run(['git', 'merge-file', '-p', '--ours', *sides], capture_output=True)
    with open(os.path.join(src, name), 'wb') as f:
        f.write(r.stdout)


def main(archive, old_tag, patch, new_tag, src):
    if os.path.exists(src):
        sys.exit('%s exists: the port starts from a clean clone' % src)
    subprocess.check_call(['git', 'clone', '-q', '--shared', '--no-checkout', '--sparse', '-c', 'core.autocrlf=false',
                           archive, src])
    git(src, 'sparse-checkout', 'set', *DIRS)
    git(src, '-c', 'advice.detachedHead=false', 'checkout', '-q', old_tag)
    git(src, 'apply', '--ignore-whitespace', '--whitespace=nowarn', os.path.abspath(patch))
    git(src, 'add', '-A')
    git(src, 'commit', '-q', '--no-verify', '-m', 'patch of ' + old_tag)
    ported = git(src, 'rev-parse', 'HEAD').strip()
    git(src, '-c', 'advice.detachedHead=false', 'checkout', '-q', new_tag)
    git(src, 'cherry-pick', '--no-commit', '-X', 'ignore-space-at-eol', ported, check=False)

    lost = []
    status = git(src, 'status', '--porcelain', '-z').split('\0')
    for s in (s for s in status if s):
        code, name = s[:2], s[3:]
        if code == 'AA':                                    # the archive has the file now
            git(src, 'checkout', '--ours', '--', name)
            print('in the archive now:', name)
        elif code == 'DU':                                  # changed by the patch, gone from the new build
            git(src, 'rm', '-q', '-f', '--cached', name)
            os.remove(os.path.join(src, name))
            print('gone from the build:', name)
        elif 'U' in code:
            merge(src, name)
            lost.append(name)
    git(src, 'reset', '-q')
    git(src, 'cherry-pick', '--quit', check=False)
    print('\n%s -> %s, carried over:' % (old_tag, new_tag))
    print(git(src, 'status', '--short'))
    for name in lost:
        print('CONFLICT, the patch had:', name)
        print(git(src, 'diff', '--ignore-space-at-eol', old_tag, ported, '--', name))


if __name__ == '__main__':
    if len(sys.argv) != 6:
        sys.exit(__doc__)
    main(*sys.argv[1:])
