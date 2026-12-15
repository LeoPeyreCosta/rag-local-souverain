"""Ligne de commande.

    rag-local verifier                 Ollama, modèles, index
    rag-local indexer                  indexe les documents de ./docs
    rag-local demander "question ?"    répond dans le terminal
    rag-local serveur                  interface web sur http://127.0.0.1:8000
    rag-local evaluer                  mesure la recherche et les réponses
"""

from __future__ import annotations

import argparse
import ipaddress
import sys
import time
from pathlib import Path

from .config import Reglages
from .documents import lire_documents
from .evaluation import (
    lire_questions,
    mesurer_controle,
    mesurer_recherche,
    mesurer_reponses,
    tableau_appuis,
    tableau_controle,
    tableau_prudence,
    tableau_controle_seul,
    tableau_recherche,
    tableau_reponses,
    tableau_valeurs_calculees,
)
from .index import RECHERCHES, Index
from .ollama import ClientOllama, est_installe
from .reponse import (
    PRUDENCES,
    VALEURS_CALCULEES,
    REFUS,
    avertissement,
    controler,
    est_un_refus,
    lire_consigne,
    motif_lisible,
    rechercher,
    repondre,
    sans_gras,
    signalement,
    valeurs_a_signaler,
    verifier,
)


def _reglages(args: argparse.Namespace) -> Reglages:
    reglages = Reglages()
    if getattr(args, "documents", None):
        reglages.dossier_documents = Path(args.documents)
    if getattr(args, "index", None):
        reglages.fichier_index = Path(args.index)
    return reglages


def _consigne(chemin: Path | None) -> str:
    try:
        return lire_consigne(chemin)
    except (OSError, ValueError) as erreur:
        sys.exit(f"Consigne illisible : {erreur}")


def _client(reglages: Reglages, embeddings: str | None = None) -> ClientOllama:
    client = ClientOllama(reglages.ollama_url, reglages.modele_llm, embeddings or reglages.modele_embeddings)
    if not client.disponible():
        sys.exit(f"Ollama est injoignable sur {reglages.ollama_url}. Lancez « ollama serve ».")
    return client


def _verifier(args: argparse.Namespace) -> None:
    reglages = _reglages(args)
    client = ClientOllama(reglages.ollama_url, reglages.modele_llm, reglages.modele_embeddings)
    disponible = client.disponible()
    print(f"Ollama      : {reglages.ollama_url} → {'OK' if disponible else 'injoignable (ollama serve)'}")
    if disponible:
        installes = client.modeles_installes()
        for role, modele in (("Modèle", reglages.modele_llm), ("Embeddings", reglages.modele_embeddings)):
            etat = "OK" if est_installe(modele, installes) else f"absent (ollama pull {modele})"
            print(f"{role:<11} : {modele} → {etat}")
    index = Index.charger(reglages.fichier_index)
    print(f"Index       : {reglages.fichier_index} → "
          + (f"{len(index.passages)} passages ({index.modele_embeddings})" if index else "à créer (rag-local indexer)"))


def _indexer(args: argparse.Namespace) -> None:
    reglages = _reglages(args)
    documents = lire_documents(reglages.dossier_documents) if reglages.dossier_documents.exists() else []
    if not documents:
        sys.exit(f"Aucun document .txt, .md ou .pdf dans {reglages.dossier_documents}.")
    index, bilan = Index.construire(
        documents, _client(reglages), Index.charger(reglages.fichier_index),
        reglages.taille_passage, reglages.chevauchement, reglages.en_tetes, reglages.recherche,
    )
    index.enregistrer(reglages.fichier_index)
    print(f"{bilan.documents} documents, {bilan.passages} passages → {reglages.fichier_index}")
    print(f"  recalculés : {len(bilan.recalcules)}, inchangés : {len(bilan.reutilises)}, retirés : {len(bilan.retires)}")


def _demander(args: argparse.Namespace) -> None:
    reglages = _reglages(args)
    index = Index.charger(reglages.fichier_index)
    if index is None:
        sys.exit("Pas d'index. Lancez d'abord : rag-local indexer")
    client = _client(reglages, index.modele_embeddings)
    prudence = args.prudence or reglages.prudence
    if prudence not in PRUDENCES:
        sys.exit(f"RAG_PRUDENCE : {prudence!r}, attendu {', '.join(PRUDENCES)}")
    valeurs = args.valeurs_calculees or reglages.valeurs_calculees
    if valeurs not in VALEURS_CALCULEES:
        sys.exit(f"RAG_VALEURS_CALCULEES : {valeurs!r}, attendu {', '.join(VALEURS_CALCULEES)}")
    recherche = rechercher(args.question, index, client, reglages.nb_passages, reglages.contexte)
    texte = []
    print()
    consigne = _consigne(reglages.fichier_consigne)
    # Avec la prudence, la réponse n'est affichée qu'une fois vérifiée.
    if prudence != "non":
        print("Rédaction et vérification de la réponse…", end="", flush=True)
    for morceau in repondre(recherche, client, consigne):
        texte.append(morceau)
        if prudence == "non":
            print(sans_gras(morceau), end="", flush=True)
    reponse = "".join(texte)
    verification = verifier(args.question, recherche, reponse, client, index, prudence, consigne, valeurs,
                            args.seuil_juge)
    if prudence != "non":
        print("\r" + " " * 42 + "\r", end="")
        print(REFUS if verification.motif else sans_gras(reponse).strip(), end="")
    print("\n")
    if verification.motif:
        print(f"Réponse du modèle écartée : {motif_lisible(verification)}. "
              "Lisez les passages ci-dessous : la réponse y est parfois quand même.\n")
    elif not est_un_refus(reponse):
        appui = verification.appui
        if appui:
            passage = recherche.passages[appui.rang - 1][1]
            ou = f"{passage.source}{f' › {verification.section}' if verification.section else ''}"
            print(f"Phrase qui appuie la réponse [{appui.rang}] {ou} :\n  « {verification.cite} »\n")
            absents = controler(args.question, passage.texte, client) if args.controle else []
            if absents:
                print(f"Attention : {avertissement(absents)}\n")
            calculees = valeurs_a_signaler(verification, valeurs)
            if calculees:
                print(f"Attention : {signalement(calculees)}\n")
        else:
            print("Réponse non vérifiée : aucune phrase des passages n'a pu lui être rattachée.\n")
    else:
        print("Pas de réponse trouvée par le modèle : la réponse est parfois quand même dans les passages.\n")
    # Toujours, refus compris : le texte entier que le modèle a lu, pour vérifier la réponse.
    print("Passages lus par le modèle (du plus au moins proche) :")
    for rang, (score, passage) in enumerate(recherche.passages, start=1):
        print(f"\n[{rang}] {passage.source} (ressemblance {score:.2f})\n{passage.texte.strip()}")


def _serveur(args: argparse.Namespace) -> None:
    import uvicorn

    from .web import creer_application

    try:
        locale = ipaddress.ip_address(args.hote).is_loopback
    except ValueError:
        locale = args.hote == "localhost"
    if not locale:
        print(
            f"Attention : sur {args.hote}, toute personne qui atteint cette machine peut lire les "
            "documents et en ajouter. Il n'y a pas d'authentification.",
            file=sys.stderr,
        )
    print(f"Interface : http://{args.hote}:{args.port}")
    uvicorn.run(creer_application(_reglages(args)), host=args.hote, port=args.port, log_level="warning")


def _evaluer(args: argparse.Namespace) -> None:
    reglages = _reglages(args)
    questions = lire_questions(Path(args.questions))
    documents = lire_documents(Path(args.documents_evaluation))
    deplacees = lire_questions(Path(args.deplacees)) if args.deplacees else []
    fichier_consigne = Path(args.consigne) if args.consigne else reglages.fichier_consigne
    if fichier_consigne and args.citation_avant != "non":
        sys.exit("--consigne remplace la consigne du mode habituel (réponse, puis citation) : "
                 "elle ne s'applique pas avec --citation-avant.")
    consigne = _consigne(fichier_consigne)
    recherches, reponses, controles = [], [], []
    # Le journal va sur la sortie d'erreur : les tableaux, sur la sortie standard, restent seuls dans
    # un fichier quand on redirige celle-ci (rag-local evaluer ... > resultats.txt).
    journal = None if args.silencieux else lambda ligne: print(ligne, file=sys.stderr, flush=True)
    for modele in args.embeddings.split(","):
        client = _client(reglages, modele)
        if journal:
            journal(f"Index : {len(documents)} documents, embeddings {modele}…")
        depart = time.perf_counter()
        index, _ = Index.construire(documents, client, None, reglages.taille_passage, reglages.chevauchement,
                                    args.en_tetes == "oui", args.recherche)
        if journal:
            journal(f"Index : {len(index.passages)} passages en {time.perf_counter() - depart:.0f} s")
        recherches.append(mesurer_recherche(questions, index, client, reglages.nb_passages, args.hybride))
        if deplacees:
            controles.append(mesurer_controle(questions, deplacees, index, client))
        if not args.sans_reponses:
            if journal:
                journal(f"Réponses : {len(questions)} questions, modèle {client.modele_llm}, "
                        f"contexte {args.contexte} caractères, citation avant la réponse : {args.citation_avant}, "
                        f"consigne : {fichier_consigne or 'celle du programme'}, prudence : {args.prudence}, "
                        f"valeurs calculées : {args.valeurs_calculees}, seuil du juge : {args.seuil_juge}")
            reponses.append(mesurer_reponses(questions, index, client, reglages.nb_passages,
                                             not args.sans_appui, not args.sans_controle, args.contexte, journal,
                                             args.citation_avant, consigne, args.prudence, args.valeurs_calculees,
                                             args.seuil_juge))
    avec = sum(1 for q in questions if q["preuve"])
    print(f"{len(questions)} questions ({avec} avec réponse dans les documents), "
          f"{len(documents)} documents, {len(index.passages)} passages\n")
    print(tableau_recherche(recherches, reglages.nb_passages))
    if reponses:
        print()
        print(tableau_reponses(reponses))
        for mesure_reponses in reponses:
            print(f"Preuve dans ce que lit le modèle ({mesure_reponses.modele}, contexte {args.contexte}) : "
                  f"{mesure_reponses.preuves_lues}/{mesure_reponses.avec_reponse}")
        if not args.sans_appui:
            print()
            print(tableau_appuis(reponses))
            if not args.sans_controle:
                print()
                print(tableau_controle(reponses))
        if args.prudence != "non":
            print()
            print(tableau_prudence(reponses))
            print()
            print(tableau_valeurs_calculees(reponses))
    if controles:
        print(f"\nContrôle seul : {len(deplacees)} questions déplacées\n")
        print(tableau_controle_seul(controles))
    if args.details:
        for mesure in recherches:
            if mesure.rates:
                print(f"\nRecherche ({mesure.modele}), passage absent des {reglages.nb_passages} premiers :")
                print("\n".join(f"  - {r}" for r in mesure.rates))
        for mesure_controle in controles:
            if mesure_controle.details:
                print(f"\nContrôle seul ({mesure_controle.modele}) :")
                print("\n".join(f"  - {d}" for d in mesure_controle.details))
        for mesure_reponses in reponses:
            if mesure_reponses.erreurs:
                print(f"\nRéponses ({mesure_reponses.modele}) :")
                print("\n".join(f"  - {e}" for e in mesure_reponses.erreurs))
            if mesure_reponses.appuis:
                print(f"\nAppuis ({mesure_reponses.modele}) :")
                print("\n".join(f"  - {a}" for a in mesure_reponses.appuis))


def main(argv: list[str] | None = None) -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(prog="rag-local", description="Interroger ses documents avec un modèle 100 % local.")
    commun = argparse.ArgumentParser(add_help=False)
    commun.add_argument("--documents", help="dossier des documents (défaut : docs)")
    commun.add_argument("--index", help="fichier de l'index (défaut : index.json)")
    sous = parser.add_subparsers(dest="commande", required=True)

    sous.add_parser("verifier", parents=[commun], help="vérifier Ollama, les modèles et l'index").set_defaults(f=_verifier)
    sous.add_parser("indexer", parents=[commun], help="indexer les documents").set_defaults(f=_indexer)
    p = sous.add_parser("demander", parents=[commun], help="poser une question")
    p.add_argument("question")
    p.add_argument("--controle", action="store_true",
                   help="contrôler les mots de la question (essai, voir le README ; désactivé par défaut)")
    p.add_argument("--prudence", choices=list(PRUDENCES),
                   help="écarter les réponses non vérifiées (défaut : RAG_PRUDENCE, voir le README)")
    p.add_argument("--valeurs-calculees", choices=list(VALEURS_CALCULEES),
                   help="réponse qui donne une valeur calculée par le modèle : l'accepter si le calcul est refait, "
                        "la signaler ou l'écarter (défaut : RAG_VALEURS_CALCULEES, voir le README)")
    p.add_argument("--seuil-juge", type=float, default=Reglages().seuil_juge,
                   help="probabilité que le juge doit donner à son « oui » (défaut : RAG_SEUIL_JUGE)")
    p.set_defaults(f=_demander)
    p = sous.add_parser("serveur", parents=[commun], help="lancer l'interface web")
    p.add_argument("--hote", default="127.0.0.1")
    p.add_argument("--port", type=int, default=8000)
    p.set_defaults(f=_serveur)
    p = sous.add_parser("evaluer", help="mesurer la recherche et les réponses")
    p.add_argument("--questions", default="corpus/developpement/questions.jsonl",
                   help="un fichier de questions, ou plusieurs séparés par des virgules")
    p.add_argument("--documents-evaluation", default="corpus/documents")
    p.add_argument("--embeddings", default="bge-m3,nomic-embed-text", help="modèles d'embeddings à comparer")
    p.add_argument("--sans-reponses", action="store_true", help="mesurer la recherche seulement (rapide)")
    p.add_argument("--sans-appui", action="store_true", help="ne pas vérifier les réponses par une citation")
    p.add_argument("--sans-controle", action="store_true", help="ne pas contrôler les mots de la question")
    p.add_argument("--en-tetes", choices=["oui", "non"], default="oui" if Reglages().en_tetes else "non",
                   help="passages précédés du fil des titres (défaut : RAG_EN_TETES)")
    p.add_argument("--contexte", type=int, default=Reglages().contexte,
                   help="caractères lus par le modèle autour de chaque passage (défaut : RAG_CONTEXTE)")
    p.add_argument("--citation-avant", choices=["non", "oui", "verifiee"], default="non",
                   help="essai : le modèle recopie la phrase qui tranche avant de répondre ; « verifiee » : il dit "
                        "aussi si elle couvre le cas posé (voir HISTORIQUE.md)")
    p.add_argument("--consigne", metavar="FICHIER",
                   help="essai : consigne lue dans un fichier texte, à la place de celle du programme ; elle doit "
                        "contenir la phrase de refus (défaut : RAG_CONSIGNE)")
    p.add_argument("--prudence", choices=list(PRUDENCES), default=Reglages().prudence,
                   help="écarter les réponses sans phrase d'appui retrouvée (« appui »), ou dont la phrase ne "
                        "couvre pas le cas posé (« couverture ») ; défaut : RAG_PRUDENCE")
    p.add_argument("--valeurs-calculees", choices=list(VALEURS_CALCULEES), default=Reglages().valeurs_calculees,
                   help="réponse qui donne une valeur calculée par le modèle : l'accepter si le calcul est refait, "
                        "la signaler ou l'écarter ; défaut : RAG_VALEURS_CALCULEES")
    p.add_argument("--seuil-juge", type=float, default=Reglages().seuil_juge,
                   help="probabilité que le juge doit donner à son « oui » ; plus haut, moins d'erreurs et plus de "
                        "refus (défaut : RAG_SEUIL_JUGE)")
    p.add_argument("--recherche", choices=list(RECHERCHES), default=Reglages().recherche,
                   help="« combinee » : par le sens et par les mots, titres compris ; « sens » : l'ancienne recherche, "
                        "par le sens du passage seul (défaut : RAG_RECHERCHE)")
    p.add_argument("--hybride", action="store_true",
                   help="essai, avec --recherche sens : mesurer la fusion par les rangs (voir HISTORIQUE.md)")
    p.add_argument("--deplacees", help="questions déplacées : mesurer le contrôle seul (voir corpus/README.md)")
    p.add_argument("--details", action="store_true")
    p.add_argument("--silencieux", action="store_true",
                   help="ne pas afficher le journal question par question (sortie d'erreur)")
    p.set_defaults(f=_evaluer)

    args = parser.parse_args(argv)
    args.f(args)


if __name__ == "__main__":
    main()
