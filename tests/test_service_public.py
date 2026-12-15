"""Le convertisseur des fiches service-public.gouv.fr et le corpus réel."""

import importlib.util
import json
import sys
import zipfile
from pathlib import Path

import pytest

from rag_local.documents import decouper
from rag_local.evaluation import lire_questions
from rag_local.reponse import normaliser

RACINE = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("service_public", RACINE / "outils" / "service_public.py")
assert _spec and _spec.loader
service_public = importlib.util.module_from_spec(_spec)
sys.modules["service_public"] = service_public  # pour ses dataclasses
_spec.loader.exec_module(service_public)

FICHE = """<?xml version="1.0" encoding="UTF-8"?>
<Publication xmlns:dc="http://purl.org/dc/elements/1.1/" ID="F99" spUrl="https://exemple/F99">
<dc:title>Congé d'essai dans la fonction publique</dc:title>
<dc:description>Une fiche fictive.</dc:description>
<dc:date>modified 2026-11-30</dc:date>
<FilDAriane><Niveau ID="N1">Accueil</Niveau></FilDAriane>
<DossierPere ID="N19978"><Titre>Congés</Titre></DossierPere>
<Introduction><Texte><Paragraphe>Voici les règles :</Paragraphe></Texte></Introduction>
<ListeSituations><Situation><Titre>FPE</Titre><Texte>
  <Chapitre><Titre><Paragraphe>Durée</Paragraphe></Titre>
    <Paragraphe>Le congé dure <MiseEnEvidence>3 jours</MiseEnEvidence>, le 1<Exposant>er</Exposant> étant payé.</Paragraphe>
    <BlocCas><Cas><Titre><Paragraphe>Contractuel</Paragraphe></Titre><Paragraphe>Un jour de moins.</Paragraphe></Cas></BlocCas>
    <Liste><Item><Paragraphe>Premier point</Paragraphe></Item><Item><Paragraphe>Second point</Paragraphe></Item></Liste>
    <Tableau><Rangée><Cellule><Paragraphe>Âge</Paragraphe></Cellule><Cellule><Paragraphe>Durée</Paragraphe></Cellule></Rangée>
      <Rangée><Cellule><Paragraphe>Moins de 25 ans</Paragraphe></Cellule><Cellule><Paragraphe>14 jours</Paragraphe></Cellule></Rangée></Tableau>
    <ASavoir><Titre>À savoir</Titre><Paragraphe>Il est rémunéré.</Paragraphe></ASavoir>
    <Inattendue>Texte gardé.</Inattendue>
  </Chapitre></Texte></Situation>
<Situation><Titre>FPT</Titre><Texte><Paragraphe>Si une délibération le prévoit.</Paragraphe></Texte></Situation></ListeSituations>
<Reference URL="https://legifrance"><Titre>Code</Titre></Reference>
<Definition ID="R1"><Titre>Jour ouvré</Titre><Texte><Paragraphe>Glossaire.</Paragraphe></Texte></Definition>
</Publication>"""


def test_conversion_d_une_fiche():
    inconnus: set[str] = set()
    fiche = service_public.convertir(FICHE.encode(), inconnus)
    assert (fiche.identifiant, fiche.dossier, fiche.date) == ("F99", "N19978", "2026-11-30")
    texte = fiche.texte
    assert texte.startswith("# Congé d'essai dans la fonction publique\n\nUne fiche fictive.\n\nVoici les règles :")
    assert "## Fonction publique d'État (FPE)\n\n### Durée\n\nLe congé dure 3 jours, le 1er étant payé." in texte
    assert "#### Cas : Contractuel\n\nUn jour de moins." in texte
    assert "- Premier point\n- Second point" in texte
    assert "| Âge | Durée |\n|---|---|\n| Moins de 25 ans | 14 jours |" in texte
    assert "**À savoir** : Il est rémunéré." in texte
    assert "## Fonction publique territoriale (FPT)\n\nSi une délibération le prévoit." in texte
    assert "Glossaire" not in texte and "legifrance" not in texte and "Accueil" not in texte
    assert texte.rstrip().endswith("fiche F99 (DILA, Licence Ouverte), mise à jour du 2026-11-30.")
    assert "Texte gardé." in texte and inconnus == {"Inattendue"}
    assert service_public.nom_de_fichier(fiche) == "F99-conge-d-essai-dans-la-fonction-publique.md"


def test_selection_par_dossier(tmp_path):
    archive = tmp_path / "vosdroits.zip"
    autre = FICHE.replace('ID="F99"', 'ID="F7"').replace('DossierPere ID="N19978"', 'DossierPere ID="N1"')
    with zipfile.ZipFile(archive, "w") as zf:
        zf.writestr("F99.xml", FICHE)
        zf.writestr("F7.xml", autre)
        zf.writestr("N19978.xml", "<Publication/>")
    sortie = tmp_path / "documents"
    service_public.main([str(archive), "--dossiers", "N19978", "--sortie", str(sortie)])
    assert [p.name for p in sortie.iterdir()] == ["F99-conge-d-essai-dans-la-fonction-publique.md"]


JEUX_REELS = [("service-public", nom) for nom in ("developpement", "controle", "controle-2", "controle-3")] + [
    ("fonction-publique", nom) for nom in ("developpement", "controle", "controle-2", "controle-3", "controle-4", "controle-5")]


@pytest.mark.parametrize("corpus, nom", JEUX_REELS, ids=lambda v: v)
def test_questions_du_corpus_reel(corpus, nom):
    """Chaque preuve figure, d'un seul tenant, dans un passage de sa fiche."""
    dossier = RACINE / "corpus" / corpus
    questions = lire_questions(dossier / "questions" / f"{nom}.jsonl")
    assert len({q["id"] for q in questions}) == len(questions)
    for q in questions:
        if q["preuve"] is None:
            assert q["source"] is None and q["mots_cles"] is None
            continue
        texte = (dossier / "documents" / q["source"]).read_text(encoding="utf-8")
        assert any(normaliser(q["preuve"]) in normaliser(p) for p in decouper(texte)), q["id"]
        assert q["mots_cles"] and all(q["mots_cles"])
    assert json.dumps(questions, ensure_ascii=False)  # lisible
