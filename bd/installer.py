"""Recrée toute la base Neo4j sur n'importe quel PC (Windows, macOS, Linux).

  python installer.py                 avec Docker (recommandé)
  python installer.py --sans-docker   avec un Neo4j 5.26 déjà installé (Neo4j Desktop par exemple)
  python installer.py --complet       tout le jeu IBM au lieu de l'extrait fourni (voir README.md)

Prérequis : Python 3.10+, et Docker Desktop démarré (sauf --sans-docker).
Relancer la commande remet la base à son état de départ.
"""
import argparse
import hashlib
import os
import shutil
import subprocess
import sys
import time
import urllib.request
import venv
from pathlib import Path

BD = Path(__file__).resolve().parent
RACINE = BD.parent
VENV = BD / ".venv"
PYTHON = VENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
# Versions figées et vérifiées par empreinte SHA-256 (les mêmes que dans Dockerfile)
PLUGINS = {
    "neo4j-graph-data-science-2.13.4.jar": (
        "https://github.com/neo4j/graph-data-science/releases/download/2.13.4/neo4j-graph-data-science-2.13.4.jar",
        "10e072f73992224f1159f246c9d6a89da5f3b3434aeffa5be42647edda13a8d8"),
    "apoc-5.26.35-core.jar": (
        "https://github.com/neo4j/apoc/releases/download/5.26.35/apoc-5.26.35-core.jar",
        "b620f16fbd4d794f9afb90ada6b1ab5aa04fc7e7ee88dff674e967d80daad50f"),
}


def etape(texte: str) -> None:
    print(f"\n== {texte}", flush=True)


def lancer(*commande) -> None:
    if subprocess.run([str(c) for c in commande], cwd=BD).returncode:
        sys.exit(f"\nERREUR pendant : {' '.join(map(str, commande))}")


def empreinte(fichier: Path) -> str:
    return hashlib.sha256(fichier.read_bytes()).hexdigest()


def plugins() -> None:
    dossier = BD / "plugins"
    dossier.mkdir(exist_ok=True)
    for nom, (url, attendu) in PLUGINS.items():
        fichier = dossier / nom
        if fichier.exists() and empreinte(fichier) == attendu:
            print(f"  {nom} : déjà présent")
            continue
        print(f"  {nom} : téléchargement...", flush=True)
        partiel = fichier.with_suffix(".partiel")
        for essai in range(1, 4):  # une connexion coupée ne doit pas arrêter l'installation
            try:
                with urllib.request.urlopen(url, timeout=60) as r, partiel.open("wb") as f:
                    shutil.copyfileobj(r, f)
                break
            except OSError as e:
                print(f"  Connexion interrompue ({e}), essai {essai}/3", flush=True)
                time.sleep(3)
        else:
            sys.exit(f"ERREUR : téléchargement impossible. Vérifiez votre connexion, ou placez vous-même ce fichier"
                     f" dans bd/plugins : {url}")
        if empreinte(partiel) != attendu:
            partiel.unlink()
            sys.exit(f"ERREUR : {nom} est corrompu, relancez l'installation")
        partiel.replace(fichier)
        fichier.chmod(0o644)


TEST_CONNEXION = """
import sys
sys.path.insert(0, 'scripts')
from commun import connexion
from neo4j.exceptions import AuthError
try:
    with connexion() as d:
        d.execute_query('RETURN gds.version(), apoc.version()')
except AuthError:
    sys.exit(3)
except Exception as e:
    print(e, file=sys.stderr)
    sys.exit(1)
"""


def attendre_neo4j(secondes: int, docker: bool) -> None:
    limite = time.time() + secondes
    while True:
        r = subprocess.run([str(PYTHON), "-c", TEST_CONNEXION], cwd=BD, capture_output=True, text=True,
                           encoding="utf-8", errors="replace")
        if r.returncode == 0:
            print("  Neo4j répond, GDS et APOC sont actifs")
            return
        if r.returncode == 3:
            sys.exit("ERREUR : mot de passe refusé. Vérifiez NEO4J_PASSWORD dans .env."
                     + ("\nS'il a été changé après la première installation, effacez l'ancienne base avec :"
                        " docker compose down -v" if docker else ""))
        if time.time() > limite:
            aide = "docker compose logs neo4j" if docker else "le journal de votre Neo4j"
            sys.exit(f"ERREUR : Neo4j ne répond pas correctement. {r.stderr.strip()}\nRegardez : {aide}")
        time.sleep(2)


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--sans-docker", action="store_true")
    p.add_argument("--complet", action="store_true")
    a = p.parse_args()
    if sys.version_info < (3, 10):
        sys.exit("Python 3.10 ou plus récent est nécessaire")
    if not a.sans_docker:
        if not shutil.which("docker"):
            sys.exit("Docker est introuvable. Installez Docker Desktop, ou utilisez --sans-docker")
        if subprocess.run(["docker", "info"], capture_output=True).returncode:
            sys.exit("Docker est installé mais pas démarré (ou pas accessible). Ouvrez Docker Desktop puis relancez")

    etape("1/6 Configuration et environnement Python")
    if not (RACINE / ".env").exists():
        shutil.copy(RACINE / ".env.example", RACINE / ".env")
        print("  .env créé à la racine du projet")
    if not PYTHON.exists():
        venv.create(VENV, with_pip=True)
    lancer(PYTHON, "-m", "pip", "install", "-q", "--disable-pip-version-check", "-r", "requirements.txt")

    etape("2/6 Plugins GDS et APOC")
    if a.sans_docker:
        plugins()
    else:
        print("  inclus dans l'image Docker")

    etape("3/6 Démarrage de Neo4j")
    if a.sans_docker:
        print("  Les deux fichiers de bd/plugins doivent être copiés dans le dossier plugins de votre Neo4j,\n"
              "  avec cette ligne dans neo4j.conf : dbms.security.procedures.unrestricted=gds.*,apoc.*")
        attendre_neo4j(10, False)
    else:
        lancer("docker", "compose", "-f", RACINE / "docker-compose.yml", "up", "-d", "--build", "neo4j")
        attendre_neo4j(180, True)

    etape("4/6 Schéma et données")
    donnees = BD / ("donnees_completes" if a.complet else "donnees")
    if not all((donnees / f).exists() for f in ("comptes.csv.gz", "transactions.csv.gz")):
        lancer(PYTHON, "scripts/preparer_donnees.py", *(["--complet"] if a.complet else []))
    lancer(PYTHON, "scripts/charger.py", "--reset", "--dossier", donnees)

    etape("5/6 Analyse du graphe")
    lancer(PYTHON, "scripts/analyser.py")
    print("  Mesure de la robustesse du graphe :", flush=True)
    lancer(PYTHON, "scripts/robustesse.py", *(["--complet"] if a.complet else []))

    etape("6/6 Vérification")
    lancer(PYTHON, "scripts/verifier.py")
    lancer(PYTHON, "scripts/evaluer.py")
    print("\nBase prête. Neo4j Browser : http://localhost:7474 (identifiants dans .env)")


if __name__ == "__main__":
    main()
