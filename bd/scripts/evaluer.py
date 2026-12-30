"""Compare les comptes détectés (score >= seuil suspect) aux fraudes connues du jeu de données."""
from commun import connexion, parametres


def main() -> None:
    seuil = parametres()["seuils"]["suspect"]
    with connexion() as driver, driver.session() as s:
        r = s.run("""
            MATCH (c:Compte) WHERE c.verite_fraude IS NOT NULL
            WITH c.verite_fraude AS fraude, c.score_risque >= $seuil AS suspect
            RETURN count(CASE WHEN fraude AND suspect THEN 1 END) AS vp,
                   count(CASE WHEN NOT fraude AND suspect THEN 1 END) AS fp,
                   count(CASE WHEN fraude AND NOT suspect THEN 1 END) AS fn,
                   count(CASE WHEN NOT fraude AND NOT suspect THEN 1 END) AS vn""", seuil=seuil).single()
        vp, fp, fn, vn = r.values()
        if vp + fn == 0:
            raise SystemExit("Aucune fraude connue dans ce jeu de données : évaluation impossible")
        print(f"Seuil suspect : {seuil}/100")
        print(f"  Fraudeurs repérés       {vp}\n  Fraudeurs manqués       {fn}")
        print(f"  Innocents accusés       {fp}\n  Innocents bien classés  {vn}")
        print(f"  Précision {100 * vp / max(1, vp + fp):.0f} %   Rappel {100 * vp / (vp + fn):.0f} %")
        print("\nComptes repérés selon le schéma de blanchiment connu :")
        for l in s.run("""
            MATCH (c:Compte) WHERE c.verite_fraude
            UNWIND CASE WHEN c.verite_schemas = [] THEN ['(aucun schéma)-0'] ELSE c.verite_schemas END AS schema
            WITH DISTINCT c, left(schema, size(schema) - size(split(schema, '-')[-1]) - 1) AS type
            RETURN type, count(*) AS total, count(CASE WHEN c.score_risque >= $seuil THEN 1 END) AS vus
            ORDER BY toFloat(vus) / total DESC""", seuil=seuil):
            print(f"  {l['type']:<16} {l['vus']:>5} / {l['total']:<5} {100 * l['vus'] / l['total']:3.0f} %")


if __name__ == "__main__":
    main()
