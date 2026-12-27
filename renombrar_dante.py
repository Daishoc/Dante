#!/usr/bin/env python3
"""Cambia Heronite -> Dante (fase 1, Windows). Ejecutar en la raíz del fork.
Uso: python renombrar_dante.py --usuario TU_USUARIO --clave RW... [--repo Dante]"""
import argparse, pathlib, re, subprocess, uuid

p = argparse.ArgumentParser()
p.add_argument("--usuario", required=True)
p.add_argument("--clave", help="clave PUBLICA minisign (opcional por ahora)")
p.add_argument("--repo", default="Dante")
a = p.parse_args()

def editar(ruta, f):
    r = pathlib.Path(ruta)
    t = r.read_bytes().decode("utf-8")
    n = f(t)
    if n != t:
        r.write_bytes(n.encode("utf-8"))
        return 1
    return 0

# 1. Actualizador: tu repositorio y tu clave
def actualizador(t):
    base = f"{a.usuario}/{a.repo}"
    for c in ("LATEST_API", "REPO_PAGE", "RELEASES_PAGE"):
        t = re.sub(rf'(const {c}: &str = "[^"]*?)RafaelGoulartB/Heronite', rf'\g<1>{base}', t)
    if a.clave:
        t = re.sub(r'(const PUBLIC_KEY: &str = ")[^"]*', rf'\g<1>{a.clave}', t)
    return t
editar("crates/update/src/lib.rs", actualizador)

# 2. Instalador
def instalador(t):
    nuevo_id = str(uuid.uuid5(uuid.NAMESPACE_URL, f"dante/{a.usuario}")).upper()
    t = t.replace("104041C7-B50B-4E70-8560-A6CFF660777E", nuevo_id)
    for k in ("AppName", "AppVerName", "AppPublisher", "VersionInfoProductName",
              "VersionInfoDescription", "UninstallDisplayName"):
        t = re.sub(rf"(?m)^({k}=.*?)Heronite", r"\1Dante", t)
    t = t.replace(r"{localappdata}\Programs\Heronite", r"{localappdata}\Programs\dante")
    t = t.replace(r"{autoprograms}\Heronite", r"{autoprograms}\Dante")
    t = t.replace(r"{autodesktop}\Heronite", r"{autodesktop}\Dante")
    t = t.replace("LaunchProgram,Heronite", "LaunchProgram,Dante")
    return re.sub(r"(?m)^(\w+\.\w+=.*)$", lambda m: re.sub(r"\bHeronite\b", "Dante", m[1]), t)
editar("packaging/windows/heronite.iss", instalador)

# 3. Nombre del instalador y frases visibles (no toca rutas, IDs ni nombres internos)
archivos = subprocess.check_output(["git", "ls-files", "app", "crates", "scripts",
                                    "packaging/windows", ".github"], text=True).split("\n")
literal = re.compile(r'"(?:[^"\\\n]|\\.)*"')
palabra = re.compile(r"(?<![\w./:-])Heronite(?![\w/-]|\.\w)")
total = 0
for ruta in filter(None, archivos):
    def cambiar(t, ruta=ruta):
        t = t.replace("Heronite-Setup-x86_64", "Dante-Setup-x86_64")
        if ruta.endswith(".rs"):
            t = literal.sub(lambda m: palabra.sub("Dante", m[0]) if " " in m[0] else m[0], t)
        return t
    try:
        total += editar(ruta, cambiar)
    except (UnicodeDecodeError, FileNotFoundError, IsADirectoryError):
        pass
# 4. Traducciones: las claves deben coincidir con los textos nuevos
suelta = re.compile(r"(?<![A-Za-z./:-])Heronite(?![A-Za-z/-])")
for r in pathlib.Path("crates/i18n/locales").rglob("*.json"):
    total += editar(r, lambda t: suelta.sub("Dante", t))

# 5. Iconos con la D
import shutil
for origen, destino in (("dante.ico", "packaging/windows/heronite.ico"),
                        ("dante.png", "app/assets/app-icon/graphite.png"),
                        ("dante-small.png", "app/assets/app-icon/graphite-small.png")):
    shutil.copyfile(origen, destino)

# 6. Título de ventanas, bandeja, avisos y propiedades del .exe
for ruta in ("app/src/system/hub/window.rs", "app/src/system/tray/menu_window.rs",
             "app/src/system/tray/windows.rs", "app/src/quick_launch/window.rs",
             "app/src/overlay/window/windows.rs", "app/src/main.rs", "app/src/quick_launch/run.rs",
             "app/src/services/clients/run.rs", "app/src/services/downloads/updates.rs",
             "app/src/system/hub/events.rs", "app/src/system/hub/launch.rs",
             "app/src/pages/settings/about.rs", "app/src/pages/settings/console/sidebar.rs"):
    total += editar(ruta, lambda t: re.sub(r'"Heronite(?=["\s])', '"Dante', t))
total += editar("app/build.rs", lambda t: re.sub(
    r'(VALUE "(?:CompanyName|FileDescription|ProductName)", )"Heronite"', r'\1"Dante"', t))

print(f"Listo: {total} archivos más modificados. Revisa con: git diff")
