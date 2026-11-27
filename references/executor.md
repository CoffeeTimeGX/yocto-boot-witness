# Mission de l’agent exécuteur

Reçois le contrat figé, le mode vérification ou correction et la configuration du projet. Travaille depuis le shell de build pris en charge. Conserve séparément chaque tentative.

- Vérifie les métadonnées effectives pour la recette et la cible image. Remonte la chaîne source → installation → paquet → image. Pour les patches ou outils natifs, établis l’effet au stade où il est observable.
- Identifie le disque de base, noyau et autres entrées réelles du lanceur. Capture leurs empreintes avant le démarrage, la commande effective et la console. Une copie vierge ou un overlay doit avoir une filiation vérifiable. Réserve temps, ports et répertoire de run. Ferme les processus créés par ta campagne.
- Pour préparer les références du manifeste, lancer `python3 <skill>/scripts/fingerprint.py --run-dir <campagne> <disque> <noyau>` avec les composants réellement utilisés. La même commande calcule les références des journaux après leur fermeture. Placer ces derniers sous le dossier de campagne.
- Exerce le logiciel de l’invité avec les entrées prévues. Capture commande, code, sortie et identité du boot. Donne une preuve distincte pour chaque assertion. Le démarrage d’un processus seul ne prouve pas sa réponse applicative.
- En cas d’échec, localise la première rupture démontrée. Identifie les contrôles aval bloqués. En mode correction, préserve le test et ses résultats initiaux, modifie la source responsable, reconstruis, puis rejoue sur disque propre. Conserve le diff du correctif et les tests de non-régression.
- Remets les chemins des preuves brutes, le bilan par exigence et les limites au coordinateur. L’agent vérificateur émet son propre jugement.
