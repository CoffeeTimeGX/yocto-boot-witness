# Batteries de tests

Commencer par une ligne par fichier du diff et une exigence observable par changement de comportement. Choisir les contrôles applicables dans le tableau. Une exigence inconnue peut laisser le test d’intégration exécutable alors que le verdict fonctionnel reste ouvert.

| Batterie | Stimulus et observation attendue | Échec à localiser |
|---|---|---|
| Diff et sélection | Inclure les ajouts suivis ou explicitement sélectionnés, les renommages, suppressions et fichiers non suivis pertinents du périmètre. Pour une recette, relever la version et le fournisseur effectifs. Pour un append, vérifier qu’il correspond à la recette active pour cette machine. | Fichier ignoré, autre recette sélectionnée, override inactif. |
| Sources et patches | Vérifier la résolution du fichier par la recette. Pour un patch, contrôler l’application aux sources puis un comportement ciblé sur le défaut qu’il corrige. | Source homonyme sélectionnée dans une autre couche, patch présent dans la couche mais absent de la tâche. |
| Installation et paquetage | Après construction du paquet, identifier le chemin installé, le paquet propriétaire et sa présence dans le manifeste de l’image. Pour une suppression, vérifier le sort de l’ancien chemin dans la nouvelle image. | Oubli de `do_install`, chemin erroné, sous-paquet exclu. |
| Système de fichiers final | Examiner l’artefact exact en lecture seule ou son invité QEMU. Vérifier type, chemin, mode, propriétaire numérique et destination des liens lorsque l’exigence le demande. Pour une copie à l’identique, comparer les octets. Pour un fichier généré, comparer le contenu ou la valeur sémantique attendue. | Un manifeste présent peut masquer un fichier remplacé en post-traitement. Un nom seul masque une ancienne version. |
| Démarrage et unité | Capturer console et délai de disponibilité. Contrôler la politique de lancement attendue (au boot, à la demande, unité statique, etc.), le code de sortie, l’identité du processus si pertinente et un effet observable. | Une unité active peut publier une réponse erronée ; une unité oneshot peut avoir terminé correctement. |
| Configuration | Faire lire la configuration fournie par le vrai consommateur. Une commande de validation documentée couvre la syntaxe. Une valeur distinctive et une sortie indépendante couvrent la prise en compte effective. | Mauvais chemin, option CLI prioritaire, valeur par défaut utilisée en silence. |
| Contrat fonctionnel | Exercer le chemin utilisateur réel depuis un client pertinent et vérifier réponse, valeur ou effet attendu, avec un délai maximal et une assertion qui échouerait pour l’ancienne version. Distinguer test interne à l’invité et accessibilité depuis un client externe. | Service disponible sur loopback seulement, bonne valeur dans le fichier mais aucun effet. |
| Cas négatif | Dans l’invité jetable, soumettre une entrée invalide, une limite ou une dépendance absente lorsque ce cas a un comportement défini. Vérifier erreur ou repli attendu, puis un appel valide si la récupération fait partie du contrat. | Entrée invalide acceptée, succès silencieux ou service bloqué. |
| Redémarrage et persistance | Si pertinent, produire un état distinctif, relancer le service ou redémarrer **la même instance** puis relire l’état. Pour un premier démarrage, repartir d’un disque vierge. Borner l’attente de reconnexion. | Confusion entre redémarrage de service, reboot avec le même disque et création d’une VM neuve. |
| Dépendances matérielles | Exercer les chemins pris en charge par le modèle QEMU déclaré. Identifier les entrées simulées et les observations qui exigent un composant physique. | Un mock peut vérifier le traitement logiciel mais ne mesure pas un signal matériel. |
| Régression et correction | Rejouer l’assertion initialement en échec, les contrôles affectés et les cas voisins. Corréler à la nouvelle empreinte du build. | Attendu modifié après coup, ancienne VM, paquet installé à la main seulement. |

### Repères d’investigation

Pour une bibliothèque, un interpréteur ou un outil invoqué par un autre processus, utiliser [la matrice des consommateurs](consumer-compatibility.md). Pour les essais de défaut et de reprise sur disque ou dépendance de test, choisir [un protocole de dégradation](degradation.md) et identifier le témoin de fonctionnement nominal.

Dans l’environnement BitBake du projet, remplacer les paramètres par les cibles réelles. Les exemples supposent un seul contexte de build ; conserver le préfixe multiconfig et le répertoire de configuration du projet si nécessaire.

- `bitbake-layers show-appends` et `bitbake -e RECETTE` éclairent la sélection et les valeurs finales. Conserver uniquement les variables utiles dans le rapport.
- Après la construction, `oe-pkgdata-util find-path /chemin/exact` identifie le paquet revendiquant un chemin. Recouper avec le manifeste image et le système de fichiers réellement utilisé.
- Pour une unité systemd, interroger l’unité et ses drop-ins effectifs, `systemctl show UNITE`, le journal de ce boot et une sortie applicative. Adapter les commandes au système d’init effectif.
- Quand le projet utilise OEQA et a activé `testimage`, construire l’image puis lancer `bitbake -c testimage IMAGE`. Vérifier les noms des tests découverts et leur statut individuel dans les résultats. Une suite vide, un skip ou un test qui dépend d’un test non exécuté laisse l’exigence sans preuve.
- Pour une montée de version, distinguer l’essai de l’image neuve et le véritable chemin de mise à jour, en particulier pour les `CONFFILES`. N’ajouter l’essai de mise à jour que s’il fait partie du contrat.

[Manuel de test Yocto](https://docs.yoctoproject.org/test-manual/runtime-testing.html) · [Recherche avec pkgdata](https://docs.yoctoproject.org/dev-manual/debugging.html#viewing-package-information-with-oe-pkgdata-util)
