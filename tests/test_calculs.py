from rag_local.calculs import calculable, convertir, dates, quantites, valeurs_calculees, valeurs_non_retrouvees


def test_quantites_et_dates():
    assert quantites("8 semaines, puis **104,04 €** et deux ans") == {(8.0, "sem"), (104.04, "eur"), (2.0, "an")}
    assert quantites("le 12 mai 2026") == set()  # le jour d'une date n'est pas une durée
    assert quantites("un plafond de 3 428 euros") == {(3428.0, "eur")}
    assert (24.0, "mois") in convertir({(2.0, "an")}) and (2.0, "sem") in convertir({(14.0, "j")})
    assert dates("du 1er mars au 12/05/2026", 2026) == {(1, 3, 2026), (12, 5, 2026)}
    assert dates("le 3 juin") == {(3, 6, None)}


def test_calculable_en_une_ou_deux_operations():
    assert calculable(54, {60, 18, 3})  # 60 - 18 / 3
    assert not calculable(52, {60, 18, 3})
    assert calculable(0.75, {3, 4})
    assert not calculable(7, {2})


def test_valeur_calculee_retrouvee_ou_non():
    question = "J'ai effectué 18 ans de services actifs : à quel âge puis-je partir ?"
    phrase = "L'âge de départ de 60 ans est abaissé du tiers de la durée des services actifs."
    assert valeurs_non_retrouvees(question, "Vous pouvez partir à 54 ans.", phrase, phrase) == []
    assert valeurs_non_retrouvees(question, "Vous pouvez partir à 52 ans.", phrase, phrase) == ["52 ans"]
    # Une valeur écrite dans la fiche n'a pas été calculée.
    assert valeurs_non_retrouvees(question, "Vous pouvez partir à 52 ans.", phrase, "Cas particulier : 52 ans.") == []
    # Une valeur reprise de la question, ou convertie (2 ans = 24 mois), non plus.
    assert valeurs_non_retrouvees("J'ai travaillé 2 ans.", "Soit 24 mois de services.", "", "") == []
    # Un pourcentage tiré d'une fraction.
    assert valeurs_non_retrouvees("Quel traitement ?", "Vous percevez 75 % du traitement.",
                                  "L'agent perçoit les 3/4 de son traitement.") == []
    # Une valeur inventée, sans aucun calcul possible.
    assert valeurs_non_retrouvees("Salaire du maire ?", "Il gagne 3000 euros.",
                                  "Un agent a droit à 25 jours de congés annuels.") == ["3000 euros"]


def test_date_calculee_retrouvee_ou_non():
    question = "Mon arrêt a commencé le 10 avril 2026 : jusqu'à quand puis-je le prolonger ?"
    phrase = "La prolongation est possible pendant un mois."
    assert valeurs_non_retrouvees(question, "Jusqu'au 10 mai 2026.", phrase) == []
    assert valeurs_non_retrouvees(question, "Jusqu'au 9 mai.", phrase) == []  # « au plus tard la veille »
    assert valeurs_non_retrouvees(question, "Jusqu'au 1er juin.", phrase) == []  # premier jour du mois suivant
    assert valeurs_non_retrouvees(question, "Jusqu'au 12 mai.", phrase) == ["12 mai"]
    # Un mois sans jour ne se décale que de mois ou d'années entiers.
    assert valeurs_non_retrouvees("Je suis entré en mars 2024.", "Le 31 mars 2029.", "Au bout de 5 ans.") == []
    assert valeurs_non_retrouvees("Je suis parti en novembre 2026.", "Le 26 janvier 2027.",
                                  "Dans un délai de 8 semaines.") == ["26 janvier 2027"]
    # Une date de la question ou des documents n'a pas été calculée.
    assert valeurs_non_retrouvees("Je pars le 3 juin 2026.", "Votre départ du 3 juin est validé.", "") == []
    assert valeurs_non_retrouvees("Quand ?", "Le 1er janvier 2027.", "", "Applicable au 1er janvier 2027.") == []


def test_toute_valeur_calculee_par_le_modele():
    # Le contrôle strict : une valeur absente de la question et des documents a été calculée par le
    # modèle, même quand le code sait refaire le calcul.
    question = "J'ai effectué 18 ans de services actifs : à quel âge puis-je partir ?"
    fiche = "L'âge de départ de 60 ans est abaissé du tiers de la durée des services actifs."
    assert valeurs_non_retrouvees(question, "Vous pouvez partir à 54 ans.", fiche, fiche) == []
    assert valeurs_calculees(question, "Vous pouvez partir à 54 ans.", fiche) == ["54 ans"]
    assert valeurs_calculees(question, "Vous partez à 60 ans moins 6 ans, soit 54 ans.", fiche) == ["6 ans", "54 ans"]
    # Une valeur de la question ou des documents, ou une conversion exacte, n'est pas un calcul.
    assert valeurs_calculees(question, "L'âge de 60 ans est abaissé pour vos 18 ans de services.", fiche) == []
    assert valeurs_calculees("J'ai travaillé 2 ans.", "Soit 24 mois de services.", "") == []
    # Les dates aussi : celle de la question n'est pas calculée, celle qu'on en déduit l'est.
    question = "Mon arrêt a commencé le 10 avril 2026 : jusqu'à quand puis-je le prolonger ?"
    assert valeurs_calculees(question, "Jusqu'au 10 mai 2026.", "Pendant un mois.") == ["10 mai 2026"]
    assert valeurs_calculees(question, "Depuis le 10 avril.", "Pendant un mois.") == []
    assert valeurs_calculees("Quand ?", "Le 1er janvier 2027.", "Applicable au 1er janvier 2027.") == []
