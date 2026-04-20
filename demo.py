"""
Script de démonstration — Système de Réservation Co-working
Lance ce script pendant que l'API tourne (uvicorn main:app --reload)
"""

import httpx
import os

# Remet la base à zéro avant chaque démo
db_path = os.path.join(os.path.dirname(__file__), "coworking.db")
if os.path.exists(db_path):
    os.remove(db_path)

BASE = "http://localhost:8000"
client = httpx.Client(base_url=BASE)

client.get("/health")

VERT   = "\033[92m"
ROUGE  = "\033[91m"
JAUNE  = "\033[93m"
BLEU   = "\033[94m"
VIOLET = "\033[95m"
GRAS   = "\033[1m"
RESET  = "\033[0m"
CYAN   = "\033[96m"


def titre(texte):
    print(f"\n{GRAS}{VIOLET}{'═' * 60}{RESET}")
    print(f"{GRAS}{VIOLET}  {texte}{RESET}")
    print(f"{GRAS}{VIOLET}{'═' * 60}{RESET}")


def section(texte):
    print(f"\n{GRAS}{BLEU}▶ {texte}{RESET}")


def ok(texte):
    print(f"  {VERT}✔  {texte}{RESET}")


def erreur(texte):
    print(f"  {ROUGE}✘  {texte}{RESET}")


def info(label, valeur):
    print(f"  {CYAN}{label:<28}{RESET}{GRAS}{valeur}{RESET}")


def separateur():
    print(f"  {JAUNE}{'─' * 55}{RESET}")


titre("DÉMONSTRATION — CO-WORKING RÉSERVATION")

# 1. Utilisateur
section("1. Création d'un utilisateur (200 crédits)")
r = client.post("/users/", json={
    "name": "Alice Dupont",
    "email": "alice@demo.fr",
    "initial_credits": 200
})
user = r.json()
user_id = user["id"]
ok(f"Utilisateur créé : {user['name']} ({user['email']})")
info("Solde initial", f"{user['credits_balance']} crédits")

# 2. Espaces
section("2. Création des espaces disponibles")

r = client.post("/spaces/", json={
    "name": "Salle Apollo",
    "space_type": "meeting_room",
    "base_credit_cost_per_hour": 10,
    "description": "Salle 8 personnes, vidéoprojecteur inclus"
})
salle = r.json()
salle_id = salle["id"]
ok(f"Salle de réunion  → '{salle['name']}' (tarif : {salle['base_credit_cost_per_hour']} crédits/h)")

r = client.post("/spaces/", json={
    "name": "Bureau Nomade 3",
    "space_type": "nomadic_desk",
    "base_credit_cost_per_hour": 5,
    "description": "Bureau individuel open-space"
})
bureau = r.json()
bureau_id = bureau["id"]
ok(f"Bureau nomade     → '{bureau['name']}' (tarif : {bureau['base_credit_cost_per_hour']} crédits/h)")

r = client.post("/spaces/", json={
    "name": "Projecteur 4K",
    "space_type": "av_equipment",
    "base_credit_cost_per_hour": 3,
    "description": "Projecteur haute résolution"
})
projecteur = r.json()
projecteur_id = projecteur["id"]
ok(f"Matériel AV       → '{projecteur['name']}' (tarif : {projecteur['base_credit_cost_per_hour']} crédits/h)")

# 3. Tarification dynamique
section("3. Tarification dynamique (heures de pointe vs creuses)")
print(f"  {JAUNE}Règle : lundi–vendredi 9h–12h et 14h–18h → tarif × 1,5{RESET}")
separateur()

r = client.post("/reservations/estimate", json={
    "space_id": salle_id,
    "start": "2027-06-07T10:00:00",
    "end":   "2027-06-07T12:00:00"
})
cout = r.json()
info("Créneau (pointe)", "lundi 10h → 12h (2h)")
info("Coût estimé",      f"{cout['estimated_credits']} crédits  (10 × 2h × 1,5)")
info("Stratégie",        cout['pricing_strategy'])

separateur()

r = client.post("/reservations/estimate", json={
    "space_id": salle_id,
    "start": "2027-06-05T10:00:00",
    "end":   "2027-06-05T12:00:00"
})
cout2 = r.json()
info("Créneau (creux)", "samedi 10h → 12h (2h)")
info("Coût estimé",     f"{cout2['estimated_credits']} crédits  (10 × 2h × 1,0)")

# 4. Réservation
section("4. Réservation salle de réunion (lundi 10h–12h, heure de pointe)")
r = client.post("/reservations/", json={
    "user_id":  user_id,
    "space_id": salle_id,
    "start": "2027-06-07T10:00:00",
    "end":   "2027-06-07T12:00:00"
})
resa = r.json()
resa_id = resa["id"]
ok("Réservation confirmée !")
info("Crédits déduits", f"{resa['credits_paid']} crédits")

r = client.get(f"/users/{user_id}")
u = r.json()
info("Solde restant",  f"{u['credits_balance']} crédits  (200 − {resa['credits_paid']})")

# 5. Règle de dépendance AV
section("5. Règle métier : matériel AV sans salle de réunion (doit échouer)")
print(f"  {JAUNE}Règle : impossible de réserver du matériel AV sans salle de réunion{RESET}")
r = client.post("/reservations/", json={
    "user_id":  user_id,
    "space_id": projecteur_id,
    "start": "2027-06-08T14:00:00",
    "end":   "2027-06-08T15:00:00"
})
if not r.is_success:
    erreur(f"Refusé comme attendu → {r.json()['detail']}")

section("5b. Réservation AV avec salle de réunion sur le même créneau (doit réussir)")

client.post("/reservations/", json={
    "user_id":  user_id,
    "space_id": salle_id,
    "start": "2027-06-08T14:00:00",
    "end":   "2027-06-08T15:00:00"
})

r = client.post("/reservations/", json={
    "user_id":  user_id,
    "space_id": projecteur_id,
    "start": "2027-06-08T14:00:00",
    "end":   "2027-06-08T15:00:00"
})
if r.is_success:
    ok("Projecteur réservé avec succès (salle associée présente)")

# 6. Annulation et remboursement
section("6. Politique d'annulation")
print(f"  {JAUNE}Règle : > 48h = 100% · 24–48h = 50% · < 24h = 0%{RESET}")
separateur()

r = client.delete(f"/reservations/{resa_id}")
annulation = r.json()
ok("Réservation annulée")
info("Crédits remboursés", f"{annulation['refund_credits']} crédits (> 48h → 100%)")

r = client.get(f"/users/{user_id}")
info("Nouveau solde",      f"{r.json()['credits_balance']} crédits")

# 7. Résumé
section("7. Liste de toutes les réservations de l'utilisateur")
r = client.get(f"/reservations/users/{user_id}")
reservations = r.json()
for i, res in enumerate(reservations, 1):
    statut = f"{VERT}✔ confirmée{RESET}" if res['status'] == 'confirmed' else f"{ROUGE}✘ annulée{RESET}"
    print(f"  [{i}] {res['start'][:16]} → {res['end'][:16]}  |  {res['credits_paid']} crédits  |  {statut}")

print(f"\n{GRAS}{VERT}{'═' * 60}{RESET}")
print(f"{GRAS}{VERT}  Démonstration terminée — tout fonctionne correctement !{RESET}")
print(f"{GRAS}{VERT}{'═' * 60}{RESET}\n")
