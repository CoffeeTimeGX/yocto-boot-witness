# Tester le retour au service sous QEMU

Une recette change le client HTTP, un outil d’import ou le format de la base locale. Le premier démarrage peut réussir alors que le premier incident laisse le produit inutilisable. Choisir les expériences ci-dessous à partir du diff, des dépendances du consommateur et des garanties de la version livrée. Les valeurs chiffrées illustrent un contrat d’essai. Conserver les seuils propres au produit dès qu’ils sont connus.

## Partir des contrôles Yocto disponibles

| Preuve disponible | Question supplémentaire à poser sur cette image |
|---|---|
| La QA de paquet examine entre autres les chemins de liaison et certaines dépendances de fichiers. | Quand le consommateur s’exécute avec son identité de service et rencontre une erreur, que reçoit son client ? [Contrôles QA de Scarthgap](https://docs.yoctoproject.org/5.0.16/ref-manual/qa-checks.html) |
| Un `ptest` peut déjà exercer le mode dégradé d’un paquet. | Lire ses assertions et son résultat individuel. Compléter uniquement ce qui dépend du déploiement, du paramétrage ou d’une autre application de cette image. [Tests de paquets](https://docs.yoctoproject.org/5.0.16/test-manual/ptest.html) |
| `testimage` lance les suites OEQA sélectionnées sur l’image démarrée. | Chercher d’abord un cas existant couvrant le même stimulus, la même identité et le même attendu. L’utiliser comme preuve si ces conditions correspondent. [Tests d’exécution](https://docs.yoctoproject.org/5.0.16/test-manual/runtime-testing.html) |

## Déroulement d’une expérience

1. **Définir l’invariant.** Écrire ce qui doit tenir pendant la panne, le signal destiné au client et le délai de reprise. Exemple : « un import dont l’écriture échoue renvoie une erreur, l’ancien jeu de données reste lisible et un nouvel import réussit après libération de l’espace ».
2. **Préparer le témoin.** Démarrer sur une copie propre du disque identifié. Exécuter une transaction nominale identifiée par un marqueur propre à la campagne. Conserver sa réponse et l’état persistant correspondant.
3. **Isoler le défaut.** Utiliser un répertoire, montage, jeu de données, endpoint ou processus réservé à l’essai dans l’invité. Garder disponible la console de la VM. Borner la durée depuis le contrôleur et le nombre d’opérations. Vérifier que le défaut atteint réellement la dépendance du service.
4. **Observer le client et les données.** Rejouer la transaction pendant la panne. Capturer l’état, les codes, les journaux de ce boot et les effets persistants. Repérer un succès trompeur, une donnée tronquée, une opération répétée ou un blocage.
5. **Retirer le défaut et vérifier la reprise.** Garder le même disque pour les scénarios de persistance. Exercer à nouveau le service avec un marqueur neuf. Compter les opérations réellement validées. Comparer les données anciennes et nouvelles.
6. **Rejouer indépendamment.** Transmettre au vérificateur la séquence, les délais, les données synthétiques et l’identité d’image. Il recommence depuis une copie indépendante. Si l’injection ou le témoin échoue, joindre les traces et marquer l’assertion aval bloquée.

## Choisir la batterie

| Changement concerné | Stimulus borné dans l’invité | Assertion et preuve de récupération |
|---|---|---|
| Client d’un service HTTP | Orienter un client de test vers une dépendance locale qui renvoie deux réponses 503, puis une réponse 200 avec un marqueur. | Comparer les délais et le nombre d’appels à la politique du client. Contrôler l’effet fonctionnel de la réponse finale et le nombre de transactions validées. Conserver les journaux des deux côtés. |
| Dépendance réseau absente au boot | Dans la configuration jetable, lancer le consommateur avant son fournisseur local, puis démarrer le fournisseur. Fixer une échéance pour chacune des deux étapes. | Observer le signal d’indisponibilité, puis une opération réussie avec le fournisseur. Exiger une reprise automatique seulement si le produit la promet. |
| Résolution de nom | Configurer le résolveur dédié à l’application avec un nom de test à durée de cache connue. Lui faire rendre une réponse négative puis l’adresse locale attendue. | Vérifier l’absence de succès anticipé et une nouvelle résolution après le délai contractuel, cache compris. Conserver les réponses du résolveur et une preuve de connexion au bon endpoint. |
| Outil qui écrit ou exporte | Assigner la destination de ce seul outil à un petit volume de test. Réserver un espace suffisant pour le témoin. Consommer le reste avec un fichier borné puis tenter l’export. | Vérifier la condition ENOSPC sur **ce volume**, le code d’échec et la validité du fichier précédemment publié. Libérer la réservation, relancer puis relire le résultat avec le vrai consommateur. |
| Système de fichiers en lecture seule | Sur un montage dédié, préparer la donnée, le remonter en lecture seule, puis lancer l’opération avec l’identité prévue. | Relever l’erreur d’écriture et comparer les empreintes initiales. Repasser le même montage en lecture-écriture et contrôler la première écriture réussie. |
| Permissions, utilisateur ou groupes | Préparer un fichier appartenant à l’utilisateur de service puis retirer à cet utilisateur un droit nécessaire sur la copie de test. Exécuter l’outil avec les groupes, capacités et restrictions effectifs de la cible. | Prouver le refus observable et la conservation de la donnée. Rétablir le droit requis et vérifier le résultat sous la même identité. Une exécution de diagnostic sous root demande un nouveau test avec l’identité effective. |
| Écriture atomique, base ou migration | À un point d’arrêt reproductible avant validation de la transaction, interrompre uniquement le processus de démonstration. Relancer le même programme sur le même état. | Vérifier l’invariant de transaction, la lisibilité de l’ancien ou du nouvel état attendu et l’absence de double migration. Sans point de synchronisation observable, inscrire la limite de l’expérience. |
| Accès concurrent et verrou | Avec une synchronisation explicite, faire tenir le verrou par un premier client de test puis lancer un second client avec un délai maximal. Libérer le verrou. | Selon le contrat, observer attente bornée ou refus explicite, puis succès après libération. Relire les valeurs finales et compter les mises à jour. Un simple lancement simultané ne démontre pas que les opérations se sont chevauchées. |
| Rejeu d’une requête déjà validée | Réutiliser le même identifiant d’opération et le même contenu après un acquittement, sur une instance jetable offrant un mécanisme de déduplication documenté. | Identifier les deux réponses et compter les effets persistants. Une opération idempotente respecte son invariant même si la réponse est resservie depuis un cache. Envoyer ensuite une nouvelle opération avec un identifiant neuf. |
| Rotation de journaux ou réouverture | Faire écrire un marqueur, appliquer la procédure de rotation réellement prise en charge puis écrire un second marqueur. Limiter le volume produit. | Rechercher les deux marqueurs dans les destinations prévues, contrôler le comportement du service et sa reprise. Si nécessaire, comparer les descripteurs ouverts avant/après. |
| Arrêt propre et reboot | Créer une donnée persistante et un témoin éphémère, arrêter l’application comme en exploitation, puis redémarrer l’invité avec le **même** disque de travail. | Après reboot, vérifier l’identité du nouveau boot, retrouver l’état persistant avec le consommateur et vérifier le renouvellement de l’état éphémère. Garder les preuves des deux boots. |
| Mise à niveau N−1 → N | Démarrer une copie de la version prise en charge, y créer configuration personnalisée et données, puis appliquer le mécanisme de mise à jour réellement livré. Utiliser des paquets ou bundles de test locaux. | Identifier les versions, relire les données avec N et vérifier le sort attendu de la configuration locale. Si le retour arrière est promis, exercer ce chemin et contrôler la compatibilité des données avec la version restaurée. |
| Limites de concurrence ou de ressources | Soumettre un nombre fixé de travaux au composant testé, avec le plafond prévu par le contrat. Introduire puis résorber la file d’attente. | Observer acceptation, refus ou régulation selon le contrat, puis retour à une file vide et succès d’une requête indépendante. Relever les mêmes métriques sur le témoin et après récupération. |

Pour une coupure de courant, préciser le modèle d’arrêt du processus QEMU et du stockage. Un redémarrage ordonné, l’arrêt brutal d’un processus applicatif et la disparition physique de l’alimentation éprouvent des mécanismes différents. Qualifier seulement l’événement effectivement reproduit.

## Exemple exécutable de dépendance intermittente

Le [serveur HTTP de démonstration](../examples/resilience/http_recovery_fixture.py) s’exécute avec Python 3 dans le même espace réseau que le client à tester. Il écoute sur la boucle locale, conserve un compteur en mémoire et imprime un événement JSON par requête visant `/dependency`. La réponse finale contient `ready-42`. Il peut être lancé dans une variante d’image déjà équipée de Python. Enregistrer cette variante si elle diffère de l’image de livraison.

```sh
python3 http_recovery_fixture.py --fail-first 2 --requests 3 --seconds 30
```

Le premier événement donne l’URL choisie. Configurer le consommateur vers cette URL, puis déclencher la transaction prévue. Utiliser `--port` si le client exige un port connu avant le lancement. Réserver toutes les requêtes à ce client pour que les essais manuels ne consomment pas la séquence de pannes. Régler le nombre d’essais et leur durée selon le contrat du client. Le contrôleur applique également sa propre échéance à l’expérience.

Le serveur termine avec le code 0 s’il a traité au moins une requête pendant la phase de reprise, et 2 si cette phase n’a jamais été atteinte. Figer dans les preuves la séquence 503, 503, 200, la sortie du consommateur et son effet observable. Le verdict applicatif dépend de ces trois éléments. Pour vérifier uniquement le fonctionnement du serveur depuis la racine du dépôt :

```sh
python3 -m unittest discover -s examples/resilience -v
```
