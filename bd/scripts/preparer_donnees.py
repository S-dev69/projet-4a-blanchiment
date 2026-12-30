"""Télécharge le jeu public IBM AML (HI-Small) et le convertit en deux fichiers pour notre base.

Source : https://www.kaggle.com/datasets/ealtman2019/ibm-transactions-for-anti-money-laundering-aml
Licence des données : CDLA-Sharing-1.0. Aucune dépendance Python, aucun compte Kaggle nécessaire.

  python scripts/preparer_donnees.py             extrait : les comptes liés à une fraude et tous leurs partenaires
  python scripts/preparer_donnees.py --complet   tout le jeu (environ 420 000 comptes, 4,5 millions de virements)

Choix de conversion :
  - un virement d'un compte vers lui-même n'est pas une relation du graphe, il est ignoré ;
  - les montants sont convertis en euros avec les taux qu'utilise le jeu de données lui-même ;
  - le pays est celui de la banque ; la date d'ouverture n'existe pas dans ce jeu.
"""
import argparse
import csv
import gzip
import io
import shutil
import time
import urllib.request
from pathlib import Path

BD = Path(__file__).resolve().parent.parent
BRUT = BD / "donnees_brutes"
URL = "https://www.kaggle.com/api/v1/datasets/download/ealtman2019/ibm-transactions-for-anti-money-laundering-aml/"
FICHIERS = ("HI-Small_Trans.csv", "HI-Small_accounts.csv", "HI-Small_Patterns.txt")

# Devise -> (code, valeur en dollars), déduite des virements en deux devises du jeu
DEVISES = {
    "US Dollar": ("USD", 1), "Euro": ("EUR", 1.171783), "UK Pound": ("GBP", 1.291656),
    "Swiss Franc": ("CHF", 1.092896), "Yuan": ("CNY", 0.149307), "Yen": ("JPY", 0.00948767),
    "Rupee": ("INR", 0.0136158), "Ruble": ("RUB", 0.0128528), "Canadian Dollar": ("CAD", 0.757978),
    "Australian Dollar": ("AUD", 0.707814), "Mexican Peso": ("MXN", 0.0472968),
    "Brazil Real": ("BRL", 0.177101), "Shekel": ("ILS", 0.296121), "Saudi Riyal": ("SAR", 0.266588),
    "Bitcoin": ("BTC", 11881.62),
}
PAYS = {
    "Germany": "DE", "Switzerland": "CH", "China": "CN", "France": "FR", "India": "IN", "Israel": "IL", "UK": "GB",
    "Italy": "IT", "Japan": "JP", "Spain": "ES", "Australia": "AU", "Canada": "CA", "Russia": "RU", "Mexico": "MX",
    "Saudi Arabia": "SA", "Netherlands": "NL", "Brazil": "BR", "Belgium": "BE", "Austria": "AT", "Greece": "GR",
    "Portugal": "PT", "Ireland": "IE", "Finland": "FI", "Slovakia": "SK", "Croatia": "HR", "Lithuania": "LT",
    "Slovenia": "SI", "Luxembourg": "LU", "Latvia": "LV", "Estonia": "EE", "Cyprus": "CY", "Malta": "MT",
}
TYPES = {
    "Corporation": "entreprise", "Partnership": "société de personnes", "Sole Proprietorship": "indépendant",
    "Individual": "particulier", "Country": "état", "Direct": "autre",
}


def telecharger() -> None:
    BRUT.mkdir(exist_ok=True)
    for nom in FICHIERS:
        fichier = BRUT / nom
        if fichier.exists():
            continue
        print(f"  Téléchargement de {nom}...", flush=True)
        partiel = fichier.with_suffix(".partiel")
        for essai in range(1, 4):  # une connexion coupée ne doit pas tout arrêter
            try:
                with urllib.request.urlopen(URL + nom, timeout=60) as r, partiel.open("wb") as f:
                    shutil.copyfileobj(r, f, 1 << 20)
                break
            except OSError as e:
                print(f"  Connexion interrompue ({e}), essai {essai}/3", flush=True)
                time.sleep(3)
        else:
            raise SystemExit("ERREUR : téléchargement impossible. Vérifiez votre connexion puis relancez")
        partiel.replace(fichier)


def pays(banque: str) -> str | None:
    nom = banque.split(" Bank")[0]
    if banque.startswith("Crytpo"):  # faute d'orthographe présente dans le jeu
        return None
    return PAYS.get(nom, "US")  # les autres banques portent le nom d'une ville américaine


def virements():
    """Colonnes : date, banque, compte, banque, compte, reçu, devise, payé, devise, format, fraude."""
    with (BRUT / FICHIERS[0]).open(encoding="utf-8", newline="") as f:
        lecteur = csv.reader(f)
        next(lecteur)
        for numero, l in enumerate(lecteur, 1):
            if l[2] != l[4]:
                yield numero, l


def schemas() -> dict[str, list[str]]:
    """Schéma(s) de blanchiment connus de chaque compte, par exemple CYCLE-12."""
    resultat, nom, numero = {}, None, 0
    for ligne in (BRUT / FICHIERS[2]).read_text(encoding="utf-8").splitlines():
        if ligne.startswith("BEGIN"):
            numero += 1
            nom = f"{ligne.split(' - ')[1].split(':')[0].strip()}-{numero}"
        elif ligne.startswith("END"):
            nom = None
        elif nom and ligne.strip():
            l = ligne.split(",")
            for compte in (l[2], l[4]):
                liste = resultat.setdefault(compte, [])
                if nom not in liste:
                    liste.append(nom)
    return resultat


def ecrivain(chemin: Path):
    """CSV compressé, identique à l'octet près d'une exécution à l'autre (mtime=0)."""
    return io.TextIOWrapper(gzip.GzipFile(filename="", fileobj=chemin.open("wb"), mode="wb", mtime=0),
                            encoding="utf-8", newline="")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--complet", action="store_true")
    p.add_argument("--dossier", type=Path, default=None)
    a = p.parse_args()
    dossier = a.dossier or BD / ("donnees_completes" if a.complet else "donnees")
    telecharger()

    fraudeurs = set()
    for _, l in virements():
        if l[10] == "1":
            fraudeurs.update((l[2], l[4]))
    gardes = None
    if not a.complet:
        gardes = set(fraudeurs)
        for _, l in virements():
            if l[2] in fraudeurs or l[4] in fraudeurs:
                gardes.update((l[2], l[4]))

    dossier.mkdir(parents=True, exist_ok=True)
    vus, nb = set(), 0
    with ecrivain(dossier / "transactions.csv.gz") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["id", "source", "cible", "montant", "devise", "montant_eur", "date", "format", "verite_fraude"])
        for numero, l in virements():
            if gardes is not None and not (l[2] in gardes and l[4] in gardes):
                continue
            code, valeur = DEVISES[l[8]]
            montant_eur = float(l[7]) * valeur / DEVISES["Euro"][1]
            date = f"{l[0][:10].replace('/', '-')}T{l[0][11:]}"
            w.writerow([f"T{numero}", l[2], l[4], l[7], code, f"{montant_eur:.4f}", date, l[9], l[10]])
            vus.update((l[2], l[4]))
            nb += 1

    connus = schemas()
    with (BRUT / FICHIERS[1]).open(encoding="utf-8", newline="") as f, \
            ecrivain(dossier / "comptes.csv.gz") as g:
        w = csv.writer(g, lineterminator="\n")
        w.writerow(["id", "nom", "type", "banque", "pays", "date_ouverture", "verite_fraude", "verite_schemas"])
        restants = set(vus)
        for l in csv.DictReader(f):
            id_ = l["Account Number"]
            if id_ not in restants:  # une poignée de numéros sont en double dans le jeu : on garde le premier
                continue
            restants.discard(id_)
            categorie, _, numero = l["Entity Name"].partition(" #")
            type_ = TYPES.get(categorie, "autre")
            w.writerow([id_, f"{type_.capitalize()} {numero}", type_, l["Bank Name"], pays(l["Bank Name"]) or "",
                        "", int(id_ in fraudeurs), "|".join(connus.get(id_, []))])
        for id_ in sorted(restants):
            w.writerow([id_, f"Compte {id_}", "autre", "", "", "", int(id_ in fraudeurs), "|".join(connus.get(id_, []))])
    print(f"{len(vus)} comptes ({len(vus & fraudeurs)} liés à une fraude, {len(restants)} sans fiche) "
          f"et {nb} virements dans {dossier}")


if __name__ == "__main__":
    main()
