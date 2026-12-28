"""Pasa main del repositorio privado al público como un solo commit.

El público no recibe los commits, ramas ni PR del privado. Sin --enviar solo muestra qué cambiaría.
Uso: python publicar.py "Versión 1.0.5" --enviar
"""
import re, subprocess, sys

PUBLIC='https://github.com/fuadonates/aula-l99.git'
PRIVATE='https://github.com/fuadonates/aula-l99-dev.git'
# Rutas con usuario de Windows, correos personales y claves conocidas.
SECRET=re.compile(r'[A-Z]:[\\/]+Users[\\/]+(?!Public\b)\w|[\w.+-]+@(?:gmail|icloud|hotmail|outlook)\.\w+'
    r'|gh[pousr]_\w{20}|github_pat_\w{20}|\bsk-[\w-]{20}|AKIA\w{16}|PRIVATE[ ]KEY-----',re.I)

def git(*args):
    r=subprocess.run(['git',*args],capture_output=True,text=True,encoding='utf8',errors='replace')
    if r.returncode:
        raise SystemExit(f'Git falló en "{args[0]}": {r.stderr.strip()}')
    return r.stdout.strip()

def leaks(diff):
    """Líneas agregadas que parecen un dato privado."""
    return [l for l in diff.splitlines() if l.startswith('+') and SECRET.search(l)]

def publish(title,send=False,private=PRIVATE,public=PUBLIC):
    git('fetch','--quiet',private,'main')
    source=git('rev-parse','FETCH_HEAD')
    git('fetch','--quiet',public,'main')
    target=git('rev-parse','FETCH_HEAD')
    tree,live=git('rev-parse',source+'^{tree}'),git('rev-parse',target+'^{tree}')
    if tree==live:
        return 'El público ya está al día.'
    if live not in git('log','--format=%T',source).split():
        raise SystemExit('El público tiene cambios que no están en el privado. Tráelos primero a dev.')
    found=leaks(git('diff',target,source))
    if found:
        raise SystemExit('No se publica: hay posibles datos privados.\n'+'\n'.join(l[:160] for l in found))
    print(git('diff','--stat',target,source))
    if not send:
        return 'Revisión lista. Agrega --enviar para publicar.'
    commit=git('commit-tree',tree,'-p',target,'-m',title)
    # Sin forzar: si alguien cambió el público entretanto, Git lo rechaza.
    git('push',public,commit+':refs/heads/main')
    return f'Publicado {commit[:7]}: {title}'

if __name__=='__main__':
    words=[a for a in sys.argv[1:] if a!='--enviar']
    if len(words)!=1:
        raise SystemExit(__doc__)
    print(publish(words[0],'--enviar' in sys.argv))
