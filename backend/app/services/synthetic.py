"""Jeu de données synthétique de démonstration (sans téléchargement).

Contient : un graphe « normal » aléatoire, un commerçant légitime très connecté (faux positif
classique des hubs) et un réseau frauduleux isolé : 12 « smurfs » -> un compte mule central
qui fait tourner l'argent dans 2 circuits (de 4 et 5 comptes) puis encaisse via 2 comptes de sortie.
"""
import random

from app.domain import Transaction

MULE_ID = "C900000"
MERCHANT_ID = "M100000"
SMURFS = [f"C9{i:05d}" for i in range(1, 13)]
RING_A = [MULE_ID, "C910001", "C910002", "C910003"]
RING_B = [MULE_ID, "C920001", "C920002", "C920003", "C920004"]
CASHOUT = ["C930001", "C930002"]


def generate_synthetic(seed: int = 42) -> list[Transaction]:
    rng = random.Random(seed)
    txs: list[Transaction] = []

    def add(src, dst, amount, step, ttype="TRANSFER", fraud=False):
        txs.append(
            Transaction(tx_id=f"tx{len(txs)}", src=src, dst=dst, amount=round(amount, 2), step=step, tx_type=ttype, is_fraud=fraud)
        )

    normal = [f"C{i:06d}" for i in range(1, 251)]
    for _ in range(1200):
        a, b = rng.sample(normal, 2)
        add(a, b, rng.lognormvariate(5.5, 1.0), rng.randint(1, 720))
    for a in rng.sample(normal, 60):  # commerçant légitime : hub, mais ni circuit ni transit
        add(a, MERCHANT_ID, rng.uniform(5, 80), rng.randint(1, 720), "PAYMENT")

    for s in SMURFS:  # structuration : petits dépôts sous le seuil de déclaration
        for _ in range(rng.randint(3, 4)):
            add(s, MULE_ID, rng.uniform(9000, 9900), rng.randint(1, 200), fraud=True)
    for ring, start in ((RING_A, 40000.0), (RING_B, 25000.0)):  # l'argent tourne, -2 % de commission par saut
        amount = start
        for lap in range(3):
            for i, src in enumerate(ring):
                add(src, ring[(i + 1) % len(ring)], amount, 250 + lap * 40 + i * 3, fraud=True)
                amount *= 0.98
    for e in CASHOUT:
        add(MULE_ID, e, rng.uniform(15000, 20000), 400, "CASH_OUT", True)
    return txs
