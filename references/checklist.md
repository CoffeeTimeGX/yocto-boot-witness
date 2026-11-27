# Feuille de vérification

Dupliquer cette liste dans le dossier de résultats du run. Pour chaque ligne, noter le résultat observé et la preuve, ou le motif d’inapplicabilité. Utiliser la terminologie des verdicts du skill. Un contrôle impossible garde une exigence ouverte.

### Avant la construction

- [ ] Fixer la base de comparaison, le diff réellement testé (y compris l’état non commité) et le contrat attendu. Associer chaque fichier concerné à sa recette et à un ou plusieurs tests.
- [ ] Identifier la branche Yocto, les révisions de couches et, pour tout layer modifié, son diff. Relever cible image, `MACHINE`, distribution, overrides et éventuel multiconfig dans l’environnement BitBake effectif.
- [ ] Vérifier que le BSP et le lanceur existants permettent de démarrer cette image avec les artefacts et le modèle QEMU de cette machine. Si un prérequis manque, identifier le premier élément bloquant.
- [ ] Fixer les assertions, la valeur attendue, les délais et la liste des tests obligatoires avant le premier essai. Choisir l’état initial du disque approprié.

### Construction, déploiement et tests

- [ ] Relier les contrôles Yocto déjà exécutés aux exigences qu’ils couvrent. Pour une bibliothèque ou un plugin, vérifier le chemin emprunté par le consommateur et une sortie calculée. Pour un outil, vérifier aussi les codes de retour et les canaux exploités par ses appelants.
- [ ] Pour une expérience de dégradation, consigner le témoin, la preuve que la panne atteint le composant, les limites de temps et d’espace, l’état durable et le résultat du premier nouvel appel après reprise.

- [ ] Construire dans l’environnement du projet. Relever recette, tâche et journal si le build s’arrête. Contrôler les appends et les overrides concernés.
- [ ] Identifier le paquet propriétaire, sa présence dans le manifeste et le contenu intégré à l’image. Pour les fichiers de build uniquement, contrôler leur effet pendant la tâche appropriée.
- [ ] Enregistrer les chemins résolus et SHA-256 du disque/rootfs, du noyau et le cas échéant DTB, initramfs, firmware et fichier `qemuboot.conf`. Conserver le journal qui identifie les arguments effectifs du lancement et l’identité du disque de base si un overlay est utilisé.
- [ ] Borner l’attente du boot et la durée des tests. Enregistrer console et identifiant du run, attendre la disponibilité de l’application et identifier les sorties attendues.
- [ ] Pour chaque exigence, conserver la commande ou l’ID de test, la cible exacte, le code de retour, l’observation et son emplacement dans les journaux. Rendre explicites les tests ignorés, interrompus et nécessitant une vérification matérielle.
- [ ] Fermer l’instance lancée par le test et préserver les journaux, le manifeste et la configuration de reproduction.

### Revue et éventuelle correction

- [ ] Le vérificateur recoupe l’identité de l’image avec le lancement et la machine demandée, ainsi que le nombre et les identifiants des tests exécutés avec la liste prévue.
- [ ] Le vérificateur rejoue le contrôle décisif sur une instance identifiable de l’image, avec une observation indépendante du résumé de l’exécuteur.
- [ ] En cas d’échec, conserver le premier échec et localiser l’étape fautive. Consigner le diff du correctif et le nouvel artefact. Vérifier que le changement agit sur la cause observée.
- [ ] Rejouer le même contrôle et les régressions pertinentes sur le nouvel artefact. Rendre les limites de QEMU visibles et séparer les contrôles restant ouverts.
- [ ] Pour la livraison, joindre le verdict par exigence, l’historique des essais et le chemin des preuves.
