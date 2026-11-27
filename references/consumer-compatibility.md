# Qualifier les consommateurs d’une bibliothèque ou d’un outil

Commencer par identifier **qui appelle réellement le composant**. Une bibliothèque peut être liée à la compilation, chargée par nom depuis une configuration ou importée seulement à la première requête. Un outil peut être invoqué par un timer avec un environnement plus restreint que le shell interactif. Pour chaque consommateur affecté, retenir une entrée qui force le chemin modifié et un résultat calculé dont on connaît la valeur.

## Choisir les versions à croiser

| Versions exercées | Quand faire cet essai | Preuve à demander |
|---|---|---|
| Consommateur N et fournisseur N | Livraison normale | Exécuter la transaction nominale dans l’image assemblée et tracer le fournisseur effectivement chargé. |
| Consommateur N−1 et fournisseur N | La politique de mise à jour permet à l’ancien consommateur de rester installé | Utiliser le binaire N−1 déjà distribué et un exemple de donnée historique. Le recompiler avec les en-têtes N changerait le test d’ABI. |
| Consommateur N et fournisseur N−1 | Un déploiement partiel ou le rollback promis peut produire ce couple | Prouver le résultat compatible ou le refus explicite prévu. Conserver code, diagnostic et intégrité des données après refus. |
| Extension facultative absente | L’image minimale omet le module | Exercer le parcours qui demande cette extension, puis le parcours de base qui doit rester utilisable. |
| Deux fournisseurs installés | Le projet prend en charge des alternatives, des plugins par priorité ou une période de migration | Utiliser deux entrées discernables et montrer lequel a réellement traité la requête avec la configuration de livraison. |

Exécuter les combinaisons promises par le produit. Conserver la révision, l’empreinte et la configuration de chaque variante. Un paquet ajouté dans un overlay après le boot sert à explorer une combinaison ; déclarer cette variante dans les preuves et reconstruire l’état de livraison pour le verdict final.

## Où regarder quand le binaire existe mais échoue

| Symptôme | Hypothèses à départager | Expérience discriminante |
|---|---|---|
| La commande est présente, mais son lancement échoue avant le premier message | Interpréteur ELF ou shebang indisponible, dépendance transitive, mauvais variant multilib | Examiner le fichier exact de l’image avec le `readelf` adapté sur l’hôte. Relever interpréteur, `NEEDED`, `RUNPATH` et classe ELF, puis invoquer le consommateur dans l’invité. Conserver le diagnostic réel du lancement. |
| Le service démarre, mais la première opération sur un format précis échoue | Chargement différé d’un codec, d’une extension Python ou d’un plugin C++ | Soumettre un fichier témoin de ce format et vérifier le résultat décodé. Si le projet expose une trace du chargeur, relever le module choisi. |
| L’appel fonctionne dans le SDK ou sous root seulement | Bibliothèques du SDK, répertoire courant, HOME, PATH, locale ou groupes différents | Déclencher l’appel depuis le service lancé par l’init de l’image. Relever seulement les variables pertinentes et les droits effectifs. |
| Le script termine avec le code 0, mais son fichier de sortie est vide | Une option de l’applet BusyBox diffère de celle de GNU, ou un maillon de pipeline a échoué | Soumettre un petit fichier aux résultats connus. Capturer statut, stdout et stderr de l’outil appelé puis relire la sortie avec le consommateur suivant. |
| Une bibliothèque s’ouvre et exporte le symbole attendu, mais le résultat a changé | Convention d’appel, unité physique, échelle, désérialisation ou sémantique de retour modifiée | Rejouer un vecteur de référence avec une valeur non nulle, une borne et un ancien fichier. Mesurer le résultat métier avec une tolérance définie avant le test. |
| L’extension Python s’importe, mais le traitement échoue | Ressources de package absentes, import natif tardif, encodage de données incorrect | Exécuter la fonction publique dans le Python livré, avec une ressource fournie par le paquet et une donnée non ASCII connue. Vérifier la valeur ou les octets produits. |
| L’erreur d’un outil devient un succès chez son appelant | Code, format JSON, stdout/stderr ou texte localisé différent | Appeler l’outil depuis son vrai wrapper. Injecter une entrée invalide et vérifier le code reçu, le canal du diagnostic, l’état persistant et le succès de l’appel valide suivant. |

Les tâches QA de packaging et les dépendances automatiques fournissent déjà des indices structurels utiles. Réutiliser leurs résultats. Le lancement dans l’invité permet d’observer le chargeur et le consommateur sous les chemins, les versions et l’identité réellement livrés. [Dépendances de bibliothèques dans Yocto](https://docs.yoctoproject.org/5.0/overview-manual/concepts.html) · [Sonde exécutable de ce dépôt](../examples/runtime-probes.md)

## Exemple de fiche pour le vérificateur

| Champ | Exemple |
|---|---|
| ID | `decode.compat.v1` |
| Configuration promise | Outil 1.8 déjà distribué, nouvelle bibliothèque, même MACHINE, données encodées en version 1. |
| Témoin | Le fichier synthétique v1 représente trois échantillons connus, dont un négatif. Archiver son empreinte. |
| Attendu | Le consommateur retrouve les trois valeurs dans l’ordre et avec l’unité spécifiée. Une entrée tronquée donne le code d’erreur documenté et préserve le dernier résultat valide. |
| Preuves | Versions et empreintes des composants, identités des boots, entrée, résultat décodé, code de sortie et état après erreur. |
| Rejeu | Repartir de l’image identifiée, recréer les données de test, exécuter le même consommateur et relire le résultat dans un second invité. |
