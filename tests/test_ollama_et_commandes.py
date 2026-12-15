"""Le contrat avec Ollama et la ligne de commande, sans réseau ni GPU."""

import json
import math

import pytest
import requests
from conftest import ModelesFactices

from rag_local import __main__ as cli
from rag_local import ollama
from rag_local.ollama import ClientOllama, est_installe, probabilite_du_oui
from rag_local.reponse import CONSIGNE, REFUS


# ------------------------------------------------------------------- Ollama
class ReponseHttp:
    def __init__(self, donnees=None, lignes=()):
        self.donnees, self.lignes = donnees, lignes

    def raise_for_status(self):
        pass

    def json(self):
        return self.donnees

    def iter_lines(self):
        yield from self.lignes

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


def test_vecteurs_demandes_par_lots(monkeypatch):
    envois = []

    def post(url, json, timeout):
        envois.append(json)
        return ReponseHttp({"embeddings": [[float(i)] for i in range(len(json["input"]))]})

    monkeypatch.setattr(ollama.requests, "post", post)
    vecteurs = ClientOllama(modele_embeddings="bge-m3").vecteurs([f"passage {i}" for i in range(40)], lot=32)
    assert len(vecteurs) == 40
    assert [len(e["input"]) for e in envois] == [32, 8]
    assert envois[0]["model"] == "bge-m3"


def test_reponse_lue_au_fil_de_l_eau(monkeypatch):
    lignes = [
        json.dumps({"message": {"content": "Deux "}}).encode(),
        b"",
        json.dumps({"message": {"content": "jours."}}).encode(),
        json.dumps({"message": {"content": ""}, "done": True}).encode(),
    ]
    envois = []

    def post(url, json, stream, timeout):
        envois.append(json)
        return ReponseHttp(lignes=lignes)

    monkeypatch.setattr(ollama.requests, "post", post)
    assert list(ClientOllama().repondre([{"role": "user", "content": "?"}])) == ["Deux ", "jours."]
    assert envois[0]["stream"] is True and "format" not in envois[0]
    assert envois[0]["options"] == {"temperature": 0, "num_predict": 600}
    schema = {"type": "object"}
    assert list(ClientOllama().repondre([], schema)) == ["Deux ", "jours."]
    assert envois[1]["format"] == schema and envois[1]["stream"] is True  # JSON contraint, lu au fil de l'eau


def test_reponse_contrainte_par_un_schema(monkeypatch):
    envois = []

    def post(url, json, timeout):
        envois.append(json)
        return ReponseHttp({"message": {"content": '{"citation": "Deux jours."}'}})

    monkeypatch.setattr(ollama.requests, "post", post)
    schema = {"type": "object"}
    assert ClientOllama().repondre_json([{"role": "user", "content": "?"}], schema) == '{"citation": "Deux jours."}'
    assert envois[0]["stream"] is False and envois[0]["format"] == schema
    assert envois[0]["options"]["temperature"] == 0

    monkeypatch.setattr(ollama.requests, "post", lambda url, json, timeout: ReponseHttp({"error": "model not found"}))
    with pytest.raises(RuntimeError, match="model not found"):
        ClientOllama().repondre_json([], schema)


def test_erreur_d_ollama_dans_le_flux(monkeypatch):
    lignes = [json.dumps({"error": "model not found"}).encode()]
    monkeypatch.setattr(ollama.requests, "post", lambda url, json, stream, timeout: ReponseHttp(lignes=lignes))
    with pytest.raises(RuntimeError, match="model not found"):
        list(ClientOllama().repondre([]))


def test_serveur_injoignable(monkeypatch):
    def get(*args, **kwargs):
        raise requests.ConnectionError("refusé")

    monkeypatch.setattr(ollama.requests, "get", get)
    client = ClientOllama()
    assert client.disponible() is False
    assert client.modeles_installes() == set()


def test_modele_installe_avec_sa_taille():
    installes = {"ministral-3:14b", "bge-m3:latest"}
    assert est_installe("bge-m3", installes)
    assert est_installe("ministral-3:14b", installes)
    assert not est_installe("ministral-3:8b", installes)  # une autre taille ne suffit pas


# ------------------------------------------------------- ligne de commande
class ClientFactice(ModelesFactices):
    def __init__(self, url, modele_llm, modele_embeddings):
        super().__init__(
            "conges agent jours annuels teletravail semaine limite",
            reponse=lambda messages: ["Vous avez droit à 25 jours."]
            if "congés" in messages[-1]["content"][-40:] else [REFUS],
            modele_embeddings=modele_embeddings,
            citation=lambda messages: "Un agent a droit à 25 jours de congés annuels.",
        )
        self.modele_llm = modele_llm

    def modeles_installes(self):
        return {"ministral-3:8b", "nomic-embed-text:latest"}


@pytest.fixture
def commande(monkeypatch, tmp_path, documents):
    monkeypatch.setattr(cli, "ClientOllama", ClientFactice)
    options = ["--documents", str(documents), "--index", str(tmp_path / "index.json")]
    return lambda *arguments: cli.main([arguments[0], *options, *arguments[1:]])


def test_indexer_demander_verifier(commande, capsys):
    commande("verifier")
    assert "à créer" in capsys.readouterr().out
    commande("indexer")
    assert "2 documents, 2 passages" in capsys.readouterr().out
    commande("demander", "Combien de jours de congés ?")
    sortie = capsys.readouterr().out
    assert "Vous avez droit à 25 jours." in sortie and "[1] conges.md" in sortie
    assert "Phrase qui appuie la réponse [1] conges.md" in sortie
    assert "Un agent a droit à 25 jours de congés annuels" in sortie.split("Passages lus par le modèle")[1]
    assert "« Un agent a droit à 25 jours de congés annuels »" in sortie
    assert "Attention" not in sortie
    commande("demander", "Combien de jours de congés pour mon frère ?")
    assert "Attention" not in capsys.readouterr().out  # contrôle désactivé par défaut
    commande("demander", "Combien de jours de congés pour mon frère ?", "--controle")
    assert "Attention : le passage cité ne parle pas de « frère »" in capsys.readouterr().out
    commande("demander", "Quel est le salaire du maire ?")
    sortie = capsys.readouterr().out
    # Après un refus aussi, le texte lu par le modèle est donné en entier, pour vérifier.
    assert REFUS in sortie and "Pas de réponse trouvée par le modèle" in sortie
    assert "Passages lus par le modèle" in sortie and "[1] " in sortie and "Phrase qui appuie" not in sortie
    commande("verifier")
    sortie = capsys.readouterr().out
    assert "2 passages" in sortie and "bge-m3 → absent" in sortie and "ministral-3:8b → OK" in sortie


def test_demander_avec_prudence(monkeypatch, commande, capsys):
    commande("indexer")
    capsys.readouterr()
    commande("demander", "Combien de jours de congés ?", "--prudence", "couverture")
    sortie = capsys.readouterr().out
    assert "Vous avez droit à 25 jours." in sortie
    assert "Phrase qui appuie la réponse [1] conges.md › Congés" in sortie

    class JugeQuiDitNon(ClientFactice):
        def __init__(self, *arguments):
            super().__init__(*arguments)
            self.couverture = lambda messages: "non"

    monkeypatch.setattr(cli, "ClientOllama", JugeQuiDitNon)
    commande("demander", "Combien de jours de congés ?", "--prudence", "couverture")
    sortie = capsys.readouterr().out
    # La réponse écartée n'est pas montrée : le refus, la raison, et les passages à lire.
    assert "Vous avez droit à 25 jours." not in sortie and REFUS in sortie
    assert "Réponse du modèle écartée : la phrase citée par le modèle ne dit pas" in sortie
    assert "Passages lus par le modèle" in sortie
    monkeypatch.setenv("RAG_PRUDENCE", "non")
    commande("demander", "Combien de jours de congés ?")
    assert "Vous avez droit à 25 jours." in capsys.readouterr().out  # sans prudence, pas de juge


def test_demander_signale_une_valeur_calculee(monkeypatch, commande, capsys):
    class ModeleQuiCalcule(ClientFactice):
        def __init__(self, *arguments):
            super().__init__(*arguments)
            self.reponse = lambda messages: ["En cumulant, vous avez droit à 50 jours."]

    commande("indexer")
    monkeypatch.setattr(cli, "ClientOllama", ModeleQuiCalcule)
    capsys.readouterr()
    commande("demander", "Combien de jours de congés ?", "--prudence", "couverture")  # signaler, par défaut
    sortie = capsys.readouterr().out
    assert "vous avez droit à 50 jours." in sortie
    assert "Attention : la réponse donne une valeur calculée par le modèle (50 jours)" in sortie
    commande("demander", "Combien de jours de congés ?", "--prudence", "couverture", "--valeurs-calculees", "accepter")
    sortie = capsys.readouterr().out
    assert "vous avez droit à 50 jours." in sortie and "valeur calculée" not in sortie  # 25 + 25, refait
    monkeypatch.setenv("RAG_VALEURS_CALCULEES", "ecarter")
    commande("demander", "Combien de jours de congés ?", "--prudence", "couverture")
    sortie = capsys.readouterr().out
    assert "vous avez droit à 50 jours." not in sortie and REFUS in sortie
    assert "Réponse du modèle écartée : la réponse du modèle donne une date ou une valeur chiffrée qu'il a " in sortie


def test_serveur_previent_s_il_est_ouvert_au_reseau(monkeypatch, commande, capsys):
    import uvicorn

    lancements = []
    monkeypatch.setattr(uvicorn, "run", lambda application, host, port, log_level: lancements.append(host))
    commande("serveur")
    assert "Attention" not in capsys.readouterr().err
    commande("serveur", "--hote", "0.0.0.0")
    assert "pas d'authentification" in capsys.readouterr().err
    assert lancements == ["127.0.0.1", "0.0.0.0"]


def test_evaluer_la_recherche(monkeypatch, tmp_path, documents, capsys):
    monkeypatch.setattr(cli, "ClientOllama", ClientFactice)
    questions = tmp_path / "questions.jsonl"
    questions.write_text(json.dumps({
        "id": "q1", "question": "jours de congés annuels", "source": "conges.md",
        "preuve": "25 jours de congés", "mots_cles": [["25"]],
    }, ensure_ascii=False) + "\n", encoding="utf-8")
    deplacees = tmp_path / "deplacees.jsonl"
    deplacees.write_text(json.dumps({"id": "d1", "depuis": "q1", "question": "jours de RTT annuels"}) + "\n",
                         encoding="utf-8")
    cli.main([
        "evaluer", "--questions", str(questions), "--documents-evaluation", str(documents),
        "--embeddings", "bge-m3", "--details", "--deplacees", str(deplacees), "--contexte", "1000",
    ])
    capture = capsys.readouterr()
    sortie = capture.out
    # Le journal, question par question, sur la sortie d'erreur ; les tableaux restent seuls sur la sortie.
    assert "[1/1] q1 : juste, appuyée (" in capture.err and "→ Vous avez droit à 25 jours." in capture.err
    assert "Index : 2 passages" in capture.err and "[1/1]" not in sortie
    assert "Preuve dans ce que lit le modèle (bge-m3, contexte 1000) : 1/1" in sortie
    assert "| bge-m3 | 1/1 (100%) | 1/1 (100%) | 1,00 |" in sortie
    assert "| bge-m3 | 1/1 (100%) | 0 | 0 |" in sortie
    assert "| bge-m3 | 1/1 (100%) | 1/1 (100%) | – |" in sortie  # appui juste, rien à signaler
    assert "| bge-m3 | – | – | 0/1 (0%) |" in sortie  # contrôle : rien à signaler, pas de fausse alerte
    assert "Contrôle seul : 1 questions déplacées" in sortie
    assert "| bge-m3 | 0/1 (0%) | 1/1 (100%) |" in sortie


def test_consigne_lue_dans_un_fichier(monkeypatch, tmp_path, documents, capsys):
    consignes_recues = []

    class ClientQuiNote(ClientFactice):
        def repondre(self, messages, schema=None):
            consignes_recues.append(messages[0]["content"])
            yield from super().repondre(messages, schema)

    monkeypatch.setattr(cli, "ClientOllama", ClientQuiNote)
    questions = tmp_path / "questions.jsonl"
    questions.write_text(json.dumps({
        "id": "q1", "question": "jours de congés annuels", "source": "conges.md",
        "preuve": "25 jours de congés", "mots_cles": [["25"]],
    }, ensure_ascii=False) + "\n", encoding="utf-8")
    consigne = tmp_path / "consigne.txt"
    consigne.write_text(f"Réponds en une phrase.\nSinon, écris : « {REFUS} »\n", encoding="utf-8")
    evaluer = ["evaluer", "--questions", str(questions), "--documents-evaluation", str(documents),
               "--embeddings", "bge-m3", "--sans-appui", "--sans-controle"]
    cli.main([*evaluer, "--consigne", str(consigne)])
    assert consignes_recues == [f"Réponds en une phrase. Sinon, écris : « {REFUS} »"]
    assert f"consigne : {consigne}" in capsys.readouterr().err

    consignes_recues.clear()
    cli.main(evaluer)  # sans fichier : la consigne du programme
    assert consignes_recues == [CONSIGNE]

    consigne.write_text("Réponds en une phrase.", encoding="utf-8")  # sans la phrase de refus
    with pytest.raises(SystemExit, match="phrase de refus"):
        cli.main([*evaluer, "--consigne", str(consigne)])
    with pytest.raises(SystemExit, match="ne s'applique pas"):
        cli.main([*evaluer, "--consigne", str(consigne), "--citation-avant", "oui"])


# --------------------------------------------------- probabilité d'un verdict
def jetons(*morceaux, concurrents):
    """Les jetons d'une réponse ; les concurrents du dernier morceau écrit avant la fermeture du JSON."""
    ecrits = [{"token": m, "top_logprobs": [{"token": m, "logprob": 0.0}]} for m in morceaux]
    ecrits[-2]["top_logprobs"] = [{"token": t, "logprob": math.log(p)} for t, p in concurrents]
    return ecrits


def test_probabilite_du_oui():
    avant = ('{"phrase_dit": "oui, il dit non",', ' "justifiee"', ': "')
    assert probabilite_du_oui(jetons(*avant, "oui", '"}', concurrents=[("oui", .6), ("non", .2), ("peut", .2)]),
                              "justifiee") == pytest.approx(.75)
    # Le guillemet et le mot dans un même jeton, un mot commencé, une majuscule.
    assert probabilite_du_oui(jetons('{"justifiee":', ' "non', '"}', concurrents=[(' "non', .5), (' "OU', .5)]),
                              "justifiee") == pytest.approx(.5)
    assert probabilite_du_oui(jetons(*avant, "oui", '"}', concurrents=[("oui", .9)]), "absent") is None
    assert probabilite_du_oui(jetons(*avant, "oui", '"}', concurrents=[("peut", .9)]), "justifiee") is None
    assert probabilite_du_oui([], "justifiee") is None


def test_reponse_notee(monkeypatch):
    envois = []
    corps = {"message": {"content": '{"justifiee": "oui"}'},
             "logprobs": jetons('{"justifiee": "', "oui", '"}', concurrents=[("oui", .9), ("non", .1)])}
    monkeypatch.setattr(ollama.requests, "post", lambda url, json, **_: envois.append(json) or ReponseHttp(corps))
    texte, note = ClientOllama().repondre_note([], {"type": "object"}, "justifiee")
    assert texte == '{"justifiee": "oui"}' and note == pytest.approx(.9)
    assert envois[0]["logprobs"] is True and envois[0]["top_logprobs"] == 20
    # Un serveur qui ne donne pas les probabilités : le verdict seul.
    del corps["logprobs"]
    assert ClientOllama().repondre_note([], {"type": "object"}, "justifiee") == ('{"justifiee": "oui"}', None)
