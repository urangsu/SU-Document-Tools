"""Prepare a clean private test package. Never copy user settings or job history."""
import hashlib, json, shutil, sys, zipfile, os
from pathlib import Path
root=Path(__file__).resolve().parents[1]
out=root/'build'/'SU-Docs-1.0-RC'
build=root/'build'/'SU-Docs-RC'
infra=root/'native/desktop/src/Filee.Engines/Infrastructure'
assets=root/'.tools/verified'
def tree(src,dst,*exclude):
    shutil.copytree(src,dst,dirs_exist_ok=True,ignore=shutil.ignore_patterns('__pycache__','*.pyc','*.pdb',*exclude))
def verify(file,sha):
    if hashlib.sha256(file.read_bytes()).hexdigest().lower()!=sha.lower():
        raise ValueError(file)
def prepare():
    if out.exists():
        raise SystemExit("Stage only into a new folder")
    out.mkdir(parents=True)
    for engine in ['pandoc','upscayl-bin']:
        src=root/'build/desktop/data/engines'/engine
        tree(src,out/'engines'/engine)
    seven=assets/'archive/Files/7-Zip'
    target7=out/'engines/7zip'
    target7.mkdir()
    for part in ('7z.exe','7z.dll','License.txt'):
        shutil.copy2(seven/part,target7)
    rhwp=assets/'rhwp.zip'
    verify(rhwp,json.loads((infra/'engines.json').read_text(encoding='utf8'))['components']['rhwp']['sha256'])
    with zipfile.ZipFile(rhwp) as z:
        z.extractall(out/'engines')
    name='RealESRGAN_General_x4_v3'
    model=json.loads((infra/'upscale-models.json').read_text(encoding='utf8'))['models'][name]
    target=out/'data/engines/upscale-models'/name
    target.mkdir(parents=True)
    for ext in ('param','bin'):
        file=assets/(name+'.'+ext)
        verify(file,model[ext]['sha256'])
        shutil.copy2(file,target)
        (target/('.'+name+'-'+ext)).write_text(model[ext]['sha256'],encoding='ascii')
    tree(root/'native/ocr',out/'native/ocr')
    base=Path(sys.base_prefix)
    runtime=out/'runtime'
    runtime.mkdir()
    for pattern in ('python*.dll','python.exe','pythonw.exe','vcruntime*.dll','LICENSE.txt'):
        for f in base.glob(pattern): shutil.copy2(f,runtime)
    tree(base/'DLLs',runtime/'DLLs','_test*','*.ico')
    tree(base/'Lib',runtime/'Lib','site-packages','test','tests','idlelib','ensurepip','turtledemo')
    packages=Path(sys.prefix)/'Lib/site-packages'
    tree(packages,runtime/'Lib/site-packages','pip','pip-*.dist-info','su_document_tools','su_document_tools-*.dist-info','tests','examples','*.pdb','*.lib','*.exp','*.pyi','*.chm','*.qml','qml','designer.exe','assistant.exe','linguist.exe','*.qm')
    dotnet=root/'.tools/dotnet'
    for path in ('host/fxr','shared/Microsoft.NETCore.App','shared/Microsoft.AspNetCore.App'):
        tree(dotnet/path,out/'dotnet'/path)
    for name in ('dotnet.exe','LICENSE.txt','ThirdPartyNotices.txt'): shutil.copy2(dotnet/name,out/'dotnet')
    notices=out/'licenses'
    notices.mkdir()
    for name in ('Filee-LICENSE.txt','Material-Icons-LICENSE.txt'):
        shutil.copy2(root/'docs'/name,notices)
    shutil.copy2(root/'native/desktop/THIRD-PARTY-NOTICES.md',notices)
    shutil.copy2(root/'native/UIAutomation-LICENSE.txt',notices)
    (out/'Start-SU-Docs.cmd').write_text('@echo off\nsetlocal\ncd /d "%~dp0"\nset "DOTNET_ROOT_X64=%~dp0dotnet"\nset "DOTNET_ROOT=%~dp0dotnet"\nstart "" "%~dp0SU-Docs.exe" %*\n',encoding='ascii')
def finish():
    if not (build/'SU-Docs.exe').exists() or not (out/'runtime/pythonw.exe').exists():
        raise SystemExit("Build and prepare first")
    for f in build.iterdir():
        if f.name in ('Filee.exe','data','engines','su.development') or f.suffix in ('.pdb','.xml'): continue
        if f.is_dir():tree(f,out/f.name)
        else:shutil.copy2(f,out)
    tree(root/'su_document_tools',out/'su_document_tools')
    shutil.copy2(root/'SU-1.0-RC.md',out)
    print("Private test folder",out)
if __name__=='__main__':
    if sys.argv[1:] == ['prepare']:prepare()
    elif sys.argv[1:] == ['finish']:finish()
    else:raise SystemExit("prepare / finish")
