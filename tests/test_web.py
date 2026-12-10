import json

import pytest
from conftest import ModelesFactices
from fastapi.testclient import TestClient

from rag_local import web
from rag_local.config import Reglages
from rag_local.reponse import REFUS
from rag_local.web import creer_application, nom_de_fichier_sur


@pytest.fixture
def application(tmp_path, documents):
    reglages = Reglages()
    reglages.dossier_documents = documents
    reglages.fichier_index = tmp_path / "index.json"
    reglages.prudence = "non"  # la réponse arrive au fil de l'eau ; avec la prudence, voir plus bas
    modeles = ModelesFactices(
        "conges agent jours annuels teletravail semaine limite",
        reponse=lambda msgs: ["Vous avez ", "droit à 25 jours."] if "congés" in msgs[-1]["content"][-60:] else [REFUS],
        citation=lambda msgs: "Un agent a droit à 25 jours de congés annuels.",
    )
    return TestClient(creer_application(reglages, modeles))


def evenements(reponse) -> list[dict]:
    return [json.loads(ligne) for ligne in reponse.text.splitlines() if ligne.strip()]


def test_page_et_fichiers_statiques(application):
    page = application.get("/")
    assert page.status_code == 200 and '<html lang="fr">' in page.text
    assert application.get("/static/app.js").status_code == 200
    assert application.get("/docs").status_code == 404  # pas de documentation d'API exposée


def test_question_sans_index_puis_avec(application):
    assert application.post("/api/question", json={"question": "congés ?"}).status_code == 409
    etat = application.get("/api/etat").json()
    assert etat["index"] is None
    assert etat["documents"] == [{"nom": "conges.md", "indexe": False}, {"nom": "teletravail.md", "indexe": False}]

    bilan = application.post("/api/indexer").json()
    assert bilan["documents"] == 2 and bilan["passages"] == 2
    assert application.get("/api/etat").json()["index"]["passages"] == 2

    reponse = application.post("/api/question", json={"question": "Combien de jours de congés ?"})
    assert reponse.headers["content-type"].startswith("application/x-ndjson")
    flux = evenements(reponse)
    assert [e["type"] for e in flux] == ["sources", "texte", "texte", "verification", "appui", "fin"]
    assert flux[0]["passages"][0]["source"] == "conges.md"
    assert "".join(e["contenu"] for e in flux if e["type"] == "texte") == "Vous avez droit à 25 jours."
    appui = flux[4]
    assert appui["trouve"] is True and appui["rang"] == 1 and appui["absents"] == []
    assert flux[0]["passages"][0]["texte"][appui["debut"] : appui["fin"]] == "Un agent a droit à 25 jours de congés annuels"
    assert flux[-1]["refus"] is False

    flux = evenements(application.post("/api/question", json={"question": "Le salaire du maire ?"}))
    assert [e["type"] for e in flux] == ["sources", "texte", "fin"]  # pas de citation pour un refus
    assert flux[-1] == {**flux[-1], "type": "fin", "refus": True}


def test_journal_dans_la_console_du_serveur(application, capsys):
    application.post("/api/indexer")
    application.post("/api/question", json={"question": "Combien de jours de congés ?"})
    application.post("/api/question", json={"question": "Le salaire du maire ?"})
    journal = capsys.readouterr().err.splitlines()
    assert "réponse appuyée en " in journal[0] and "| Combien de jours de congés ? → Vous avez droit à 25 jours." in journal[0]
    assert "refus en " in journal[1] and journal[1].endswith(REFUS)


def test_reponse_non_appuyee_signalee(tmp_path, documents):
    reglages = Reglages()
    reglages.dossier_documents = documents
    reglages.fichier_index = tmp_path / "index.json"
    reglages.prudence = "non"  # avec la prudence, cette réponse serait écartée
    modeles = ModelesFactices(
        "conges agent jours annuels teletravail semaine limite",
        reponse=lambda msgs: ["Trente jours."],
        citation=lambda msgs: "Les agents ont droit à trente jours de vacances.",
    )
    client = TestClient(creer_application(reglages, modeles))
    client.post("/api/indexer")
    flux = evenements(client.post("/api/question", json={"question": "Combien de jours de congés ?"}))
    assert {"type": "appui", "trouve": False} in flux and flux[-1]["refus"] is False


def test_prudence_la_reponse_n_est_envoyee_qu_une_fois_verifiee(tmp_path, documents):
    reglages = Reglages()
    reglages.dossier_documents = documents
    reglages.fichier_index = tmp_path / "index.json"
    reglages.prudence = "couverture"
    modeles = ModelesFactices(
        "conges agent jours annuels teletravail semaine limite",
        reponse=lambda msgs: ["Vous avez ", "droit à 25 jours."],
        citation=lambda msgs: "Un agent a droit à 25 jours de congés annuels.",
        couverture=lambda msgs: "non" if "frère" in msgs[-1]["content"] else "oui",
    )
    client = TestClient(creer_application(reglages, modeles))
    client.post("/api/indexer")
    flux = evenements(client.post("/api/question", json={"question": "Combien de jours de congés ?"}))
    assert [e["type"] for e in flux] == ["sources", "verification", "texte", "appui", "fin"]
    assert flux[2]["contenu"] == "Vous avez droit à 25 jours." and flux[3]["section"] == "Congés"
    assert flux[-1]["refus"] is False and flux[-1]["ecartee"] == ""

    flux = evenements(client.post("/api/question", json={"question": "Combien de jours de congés pour mon frère ?"}))
    # La réponse écartée ne part jamais vers la page : le refus, et pourquoi.
    assert [e["type"] for e in flux] == ["sources", "verification", "texte", "fin"]
    assert flux[2]["contenu"] == REFUS and "25 jours." not in json.dumps(flux[1:], ensure_ascii=False)
    assert flux[-1]["refus"] is True and flux[-1]["ecartee"].startswith("la phrase citée par le modèle")


def test_controle_des_mots_desactive_par_defaut(tmp_path, documents):
    reglages = Reglages()
    assert reglages.controle_mots is False
    reglages.dossier_documents = documents
    reglages.fichier_index = tmp_path / "index.json"
    modeles = ModelesFactices(
        "conges agent jours annuels teletravail semaine limite",
        reponse=lambda msgs: ["Vous avez droit à 25 jours."],
        citation=lambda msgs: "Un agent a droit à 25 jours de congés annuels.",
    )
    client = TestClient(creer_application(reglages, modeles))
    client.post("/api/indexer")
    question = {"question": "Combien de jours de congés pour mon frère ?"}
    appui = next(e for e in evenements(client.post("/api/question", json=question)) if e["type"] == "appui")
    assert appui["trouve"] is True and appui["absents"] == []
    reglages.controle_mots = True  # RAG_CONTROLE_MOTS=1
    appui = next(e for e in evenements(client.post("/api/question", json=question)) if e["type"] == "appui")
    assert appui["absents"] == ["frère"] and appui["calculees"] == []


def test_la_page_signale_une_valeur_calculee(tmp_path):
    dossier = tmp_path / "docs"
    dossier.mkdir()
    (dossier / "retraite.md").write_text(
        "# Retraite\n\nL'âge de départ de 60 ans est abaissé du tiers de la durée des services actifs.",
        encoding="utf-8")
    reglages = Reglages()
    reglages.dossier_documents = dossier
    reglages.fichier_index = tmp_path / "index.json"
    modeles = ModelesFactices(
        "age depart ans services actifs tiers partir",
        reponse=lambda msgs: ["Vous pouvez partir à 54 ans."],
        citation=lambda msgs: "L'âge de départ de 60 ans est abaissé du tiers de la durée des services actifs.",
    )
    question = {"question": "J'ai effectué 18 ans de services actifs : à quel âge puis-je partir ?"}
    assert reglages.valeurs_calculees == "signaler"  # par défaut, la valeur calculée est signalée
    client = TestClient(creer_application(reglages, modeles))
    client.post("/api/indexer")
    appui = next(e for e in evenements(client.post("/api/question", json=question)) if e["type"] == "appui")
    assert appui["calculees"] == ["54 ans"]
    reglages.valeurs_calculees = "accepter"  # RAG_VALEURS_CALCULEES=accepter : le calcul refait suffit
    client = TestClient(creer_application(reglages, modeles))
    appui = next(e for e in evenements(client.post("/api/question", json=question)) if e["type"] == "appui")
    assert appui["calculees"] == []


def test_la_page_montre_ce_que_lit_le_modele(tmp_path):
    dossier = tmp_path / "docs"
    dossier.mkdir()
    (dossier / "conges.md").write_text(
        "# Congés\n\n## Congés annuels\n\nUn agent a droit à 25 jours de congés annuels.\n"
        "Ils se prennent avant le 31 décembre.\n", encoding="utf-8",
    )
    reglages = Reglages()
    reglages.dossier_documents = dossier
    reglages.fichier_index = tmp_path / "index.json"
    reglages.taille_passage, reglages.chevauchement, reglages.contexte = 60, 10, 1000
    modeles = ModelesFactices(
        "conges agent jours annuels",
        reponse=lambda msgs: ["Vous avez droit à 25 jours."],
        citation=lambda msgs: "Un agent a droit à 25 jours de congés annuels.",
    )
    client = TestClient(creer_application(reglages, modeles))
    client.post("/api/indexer")
    flux = evenements(client.post("/api/question", json={"question": "Combien de jours de congés annuels ?"}))
    texte = flux[0]["passages"][0]["texte"]
    assert texte.startswith("# Congés\n\n## Congés annuels") and texte.endswith("avant le 31 décembre.")
    assert len(texte) > reglages.taille_passage  # plus que le passage trouvé : tout ce que lit le modèle
    appui = next(e for e in flux if e["type"] == "appui")
    assert texte[appui["debut"] : appui["fin"]] == "Un agent a droit à 25 jours de congés annuels"


def test_question_vide_ou_trop_longue(application):
    application.post("/api/indexer")
    assert application.post("/api/question", json={"question": "   "}).status_code == 400
    assert application.post("/api/question", json={"question": "x" * 2001}).status_code == 400


def test_depot_de_documents(application, documents, monkeypatch):
    monkeypatch.setattr(web, "TAILLE_MAX", 100)
    reponse = application.post("/api/documents", files=[
        ("fichiers", ("../../note de service.md", b"Le mardi est obligatoire.", "text/markdown")),
        ("fichiers", ("programme.exe", b"MZ", "application/octet-stream")),
        ("fichiers", ("gros.txt", b"x" * 101, "text/plain")),
    ]).json()
    assert reponse["enregistres"] == ["note de service.md"]
    assert [r["nom"] for r in reponse["refuses"]] == ["programme.exe", "gros.txt"]
    assert (documents / "note de service.md").exists()  # dans le dossier des documents, pas au-dessus

    bilan = application.post("/api/indexer").json()
    assert bilan["recalcules"] == ["conges.md", "note de service.md", "teletravail.md"]
    bilan = application.post("/api/indexer").json()
    assert bilan["recalcules"] == [] and len(bilan["reutilises"]) == 3


def test_noms_de_fichiers_assainis():
    assert nom_de_fichier_sur("../../etc/passwd") == "passwd"
    assert nom_de_fichier_sur("..\\..\\Windows\\win.ini") == "win.ini"
    assert nom_de_fichier_sur("rapport <final>.pdf") == "rapport _final_.pdf"
    assert nom_de_fichier_sur("..") is None
