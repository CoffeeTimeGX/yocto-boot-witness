---
name: yocto-boot-witness
description: Vérifier un diff Yocto/OpenEmbedded sur l’image construite pour la MACHINE demandée, démarrer cette image sous QEMU, tester les effets observables et orchestrer une correction avec revue indépendante. À utiliser pour qualifier une modification de couche, recette, paquet ou configuration de cible.
---

# Yocto Boot Witness

Partir du dépôt Yocto de l’utilisateur. Le dossier du présent skill contient les outils et la documentation. Accepter une base Git (par défaut HEAD pour un diff local), une recette image, la MACHINE attendue et le comportement à démontrer. Déduire les paramètres disponibles de l’environnement BitBake du projet. Si un attendu fonctionnel reste ambigu, terminer les contrôles indépendants puis demander la précision qui départage les comportements.

## Préparer la campagne

1. Dans chaque dépôt de couche concerné, lancer `python3 <skill>/scripts/inventory.py --repo <couche> --base <révision>`. Couvrir les dépôts imbriqués ou sous-modules modifiés individuellement. Figer le diff, les révisions et les fichiers non suivis pertinents avant le build. Pour une branche déjà commitée, utiliser la base de fusion avec la branche cible.
2. Générer les suggestions avec [le planificateur](references/planning.md) à partir des inventaires, des domaines fonctionnels révélés par le diff et des contrats explicites. Examiner chaque chemin non classé. Réutiliser les diagnostics QA, ptests et cas OEQA existants si le stimulus, l’attendu et l’artefact correspondent. Pour chaque risque couvert, conserver l’identifiant du contrôle existant et sa preuve.
3. Sélectionner dans [les batteries](references/batteries.md) et [la checklist](references/checklist.md) les assertions obligatoires, dont le vérificateur rejouera les contrôles d’exécution. Pour les dépendances optionnelles ou les défaillances d’environnement, choisir un cas du [guide de dégradation](references/degradation.md) et documenter le témoin, l’injection isolée et la transaction de reprise. Fixer les attendus avant la correction.
4. Par défaut, vérifier en lecture seule les sources du projet. En mode « vérifier et corriger », l’exécuteur peut appliquer des changements ciblés aux sources. Placer les résultats et disques temporaires dans un répertoire de campagne distinct. Respecter les commandes d’initialisation et limites de ressources du projet.

## Déployer les deux agents

Utiliser le mécanisme de sous-agents de l’hôte pour démarrer deux instances distinctes avec [la mission exécuteur](references/executor.md) et [la mission vérificateur](references/verifier.md). Transmettre à chacun le dépôt cible, la révision, le contrat, les chemins d’artefacts et son répertoire de résultats. Le coordinateur conserve le contrat initial. Le vérificateur examine le plan pendant la préparation du build. Séquencer ensuite les démarrages si les ports, les verrous BitBake ou les ressources QEMU sont partagés. Si la délégation manque, livrer les résultats accessibles et marquer la revue indépendante bloquée.

## Fermer la boucle

À chaque échec, conserver les preuves avant une nouvelle tentative. En mode correction, demander à l’exécuteur une hypothèse falsifiable et un changement durable, reconstruire et faire rejouer le même test. Limite par défaut de trois tentatives de correction ; arrêter plus tôt si l’échec se répète sans hypothèse nouvelle. Un succès intermittent garde un verdict instable. Pour un changement d’attendu, ouvrir une nouvelle version du contrat et expliquer pourquoi.

Générer les rapports avec [le format de campagne](references/report.md). Vérifier la couverture de la checklist et de toutes les exigences, joindre les résultats partiels même si le build ou le boot échoue. Rendre le verdict pour la configuration et les artefacts effectivement observés. Donner en tête la première rupture, le chemin de la preuve et l’état de la vérification indépendante.

Après correction d’un défaut d’exécution reproduit, lancer `scripts/compare_runs.py` avec le manifeste initial et le manifeste candidat. Conserver les fichiers des deux campagnes pour la relecture des empreintes. Examiner les assertions et les événements en échec qui ont changé ou disparu avant de déclarer le défaut corrigé.

Pour une panne intermittente, convenir du nombre de répétitions et figer les conditions avant le premier démarrage. Suivre le [protocole de répétabilité](references/repeatability.md) pour agréger les campagnes du même build et retrouver les boots en échec.
