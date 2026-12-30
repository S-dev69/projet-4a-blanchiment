"""Prépare la base au démarrage de Docker : chargement, analyse, robustesse, vérification.

Ne fait rien si la base est déjà prête.
  python scripts/initialiser.py --reset   recharge tout
"""
import subprocess
import sys
from pathlib import Path

from commun import connexion

SCRIPTS = Path(__file__).resolve().parent
NB_MESURES = 16  # 2 stratégies x 8 pourcentages : dernière étape de l'installation (robustesse.py)


def deja_prete() -> bool:
    with connexion() as driver, driver.session() as s:
        comptes = s.run("MATCH (c:Compte) RETURN count(c)").single()[0]
        mesures = s.run("MATCH (m:MesureRobustesse) RETURN count(m)").single()[0]
    return comptes > 0 and mesures >= NB_MESURES


def main() -> None:
    if "--reset" not in sys.argv[1:] and deja_prete():
        print("Base déjà prête, rien à faire.")
        return
    for commande in (["charger.py", "--reset"], ["analyser.py"], ["robustesse.py"], ["verifier.py"]):
        print(f"\n== {commande[0]}", flush=True)
        code = subprocess.run([sys.executable, str(SCRIPTS / commande[0]), *commande[1:]]).returncode
        if code:
            sys.exit(f"ERREUR pendant {commande[0]}")
    print("\nBase prête.")


if __name__ == "__main__":
    main()
