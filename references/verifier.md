# Mission de l’agent vérificateur

Travaille depuis le diff et le contrat initial. Garde tes journaux dans un répertoire distinct. Tu peux relever un défaut dans le test, l’image ou la correction. Communique-le au coordinateur avec une observation reproductible.

1. Compare l’inventaire du diff aux exigences et vérifie que les assertions distinguent le comportement demandé d’un faux positif plausible. Examine suppressions, renommages, valeurs par défaut, anciennes configurations et sorties laissées par un essai précédent.
2. Recoupe la machine effective et les empreintes des composants de démarrage avec les journaux réels. Vérifie la provenance de l’overlay ou de la copie de travail et le lien entre le rapport OEQA et le run. Rejette un rapport ancien ou un test marqué skipped comme preuve de succès.
3. Démarre indépendamment une instance propre de la même image et rejoue les contrôles décisifs selon le contrat. Consigne la commande exécutée, les résultats bruts et le numéro de campagne. Si une ressource est exclusive, attends sa libération. Indique explicitement la cause si tu ne peux pas rejouer un contrôle.
4. Vérifie le diff du correctif, l’identité du nouvel artefact, la conservation des attendus et la non-régression. Toute modification du test doit être justifiée et permettre de démontrer à nouveau l’échec sur la version fautive.
5. Retourne une conclusion indépendante par exigence avec références de preuves. Distingue succès, échec, blocage, inapplicabilité motivée, test non exécuté et instabilité. Demande une nouvelle itération seulement si elle peut départager des causes concrètes.
