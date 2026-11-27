# Yocto Boot Witness

Un plugin peut être livré dans le bon paquet, se charger au démarrage et tout de même renvoyer une valeur fausse. **Yocto Boot Witness** est un skill Codex qui part d’un changement de couche et fait exercer le comportement attendu par son véritable consommateur, dans l’image construite pour la `MACHINE` du projet.

Un agent exécuteur prépare l’image et reproduit le scénario. Un agent vérificateur repart d’une copie propre de cette image, rejoue les assertions décisives et examine les preuves. Le résultat relie chaque exigence à une observation, un boot et un artefact identifiable.

## Première utilisation

Il faut Git et Python 3.10+ pour préparer une campagne. Pour les essais embarqués, il faut également le shell de build du projet, son BSP, une image amorçable sous QEMU pour la machine demandée et un moyen de communiquer avec l’invité. Les exemples fournis ciblent Yocto 5.0 Scarthgap. La revue indépendante requiert un hôte Codex capable de lancer deux agents.

```sh
git clone https://github.com/CoffeeTimeGX/yocto-boot-witness.git ~/.codex/skills/yocto-boot-witness
```

Dans un nouveau chat Codex ouvert sur **le projet Yocto**, essayer une demande comme celle-ci :

> $yocto-boot-witness Vérifie les modifications de meta-produit depuis origin/main. Garde notre MACHINE et notre image. Avec le nouveau plugin, la commande de mesure doit renvoyer 42 pour l’entrée 21. Si le plugin manque, elle doit rendre une erreur identifiable. Rejoue les deux cas avec un vérificateur indépendant.

Le mode par défaut vérifie les sources en lecture seule. Ajouter « corrige la couche et rejoue les tests » autorise la boucle de correction. Une configuration QEMU incompatible avec la machine demandée laisse le test d’exécution bloqué. Les preuves déjà recueillies pendant le build restent disponibles.

## Du diff à la preuve

```mermaid
flowchart LR
    A["Diff des couches"] --> B["Inventaire et contrat produit"]
    B --> C["Plan de contrôles"]
    C --> D["QA, ptests et suites existantes"]
    D --> E["Build de la MACHINE choisie"]
    E --> F["Empreintes du disque, du noyau et des entrées de boot"]
    F --> G["QEMU • copie A"]
    F --> H["QEMU • copie B"]
    G --> I["Preuves de l’exécuteur"]
    H --> J["Preuves du vérificateur"]
    I --> K["Rapport JSON et Markdown"]
    J --> K
```

L’inventaire suit ajouts, modifications, suppressions et renommages, couche par couche. Le planificateur utilise les chemins pour suggérer des contrôles. Le contenu du diff et les exigences produit permettent ensuite aux agents de choisir un stimulus et un résultat attendu précis. Un nom de fichier inconnu reste visible pour revue. [Utiliser le planificateur](references/planning.md)

### Réutiliser ce que Yocto vérifie déjà

| Preuve disponible dans le projet | Ce que la campagne doit encore établir, selon le changement |
|---|---|
| Les contrôles QA activés signalent par exemple certains fichiers installés mais non empaquetés, dépendances non satisfaites et liens de développement mal placés. | Une fois l’image assemblée, le bon consommateur ouvre la bonne ressource avec l’utilisateur, les droits et les chemins du service. |
| `shlibdeps` calcule des dépendances de paquets à partir des bibliothèques partagées détectées. | Un plugin sélectionné par sa configuration et ouvert par `dlopen` est disponible, expose l’interface attendue et produit la bonne valeur. |
| Un `ptest` ou un cas OEQA existant exerce déjà une partie du produit. | Réutiliser son résultat individuel s’il porte sur le bon artefact, le même stimulus et le même attendu. Ajouter le scénario d’intégration ou de reprise qui manque. |

Consulter les contrôles actifs et les exemptions de la branche utilisée. Un test ignoré ou une simple liste de paquets laisse ouverte l’exigence fonctionnelle correspondante. [QA de Scarthgap](https://docs.yoctoproject.org/5.0.15/ref-manual/classes.html#insane) · [Dépendances automatiques](https://docs.yoctoproject.org/5.0/overview-manual/concepts.html) · [Tests d’exécution Yocto](https://docs.yoctoproject.org/scarthgap/test-manual/runtime-testing.html)

## Quels défauts rechercher ?

Le [catalogue exploitable en JSON](references/catalog.json) propose **45 contrôles dans 18 domaines**. Les [batteries](references/batteries.md) expliquent comment choisir les preuves. Le tableau donne des exemples d’assertions à adapter au produit. Les deux démonstrations OEQA et le serveur HTTP fournissent du code exécutable ; les autres scénarios demandent les données et la configuration du projet.

| Composant modifié | Panne qui peut passer le build | Observation décisive |
|---|---|---|
| Bibliothèque, chargeur, plugin | Mauvais plugin choisi, symbole absent, version d’ABI rejetée, résultat silencieusement erroné | Invoquer le consommateur livré avec un vecteur connu. Contrôler valeur, code de sortie et diagnostic des cas dégradés. |
| Outil CLI ou script | Se lance avec `--help` mais échoue sur ses entrées réelles, accepte un débordement ou écrit les erreurs sur stdout | Exercer l’entrée nominale, les deux bornes, une entrée invalide et les arguments manquants. Comparer séparément stdout, stderr et code de retour. |
| BusyBox ou utilitaires GNU | Un script dépend d’une option que l’applet de l’image ne fournit pas | Exécuter le vrai script avec le PATH de son service et une entrée qui emprunte cette branche. Vérifier le fichier ou le flux produit. |
| Python, extensions et ressources | L’import initial réussit ; le premier appel charge une extension native, un modèle ou une table de données absents | Appeler la fonction depuis l’environnement Python livré, avec la locale et une entrée accentuée représentatives. Vérifier la valeur et les octets émis. |
| Service, configuration, droits | Unité active mais ancien réglage en vigueur ; outil fonctionnel sous root seulement | Demander une opération au service démarré avec son identité effective. Vérifier l’effet visible par le client et les données produites. |
| Réseau et dépendances | Une dépendance arrive tard, répond temporairement 503 ou garde une mauvaise adresse en cache | Enregistrer la séquence reçue par le client, le délai de reprise et le nombre réel d’opérations validées. |
| Certificats et horloge | Le client échoue au premier boot avant la mise à l’heure ou utilise un magasin de confiance incomplet | Présenter la chaîne TLS de test au véritable client avec une horloge connue. Observer sa décision, puis répéter après synchronisation. |
| Écriture, stockage et concurrence | Export tronqué après manque d’espace, migration en double, verrou jamais libéré | Provoquer le défaut sur un volume ou un jeu de données réservé à l’essai. Relire l’ancienne donnée, retirer la panne, puis réussir une nouvelle écriture. |
| Reboot, mise à niveau et retour arrière | Tout fonctionne sur disque neuf, mais une mise à jour perd une configuration ou rend les données illisibles | Mettre à niveau une copie peuplée de N−1. Redémarrer ce même disque et interroger les données avec le consommateur de N. |
| Noyau, horloge et périphériques | Un service dépend d’une horloge initialisée ou d’un événement périphérique absent au premier démarrage | Identifier l’événement réellement fourni par QEMU puis exercer son arrivée tardive si elle est reproductible. Consigner ce qui reste à observer sur carte. |

### Exemple complet : une bibliothèque change sous un outil livré

Si une mise à jour peut laisser un ancien consommateur installé, conserver son binaire déjà distribué et l’exercer avec la nouvelle bibliothèque. La matrice détaille aussi les extensions facultatives, les variantes minimales et les outils appelés depuis un service. [Qualifier la compatibilité des consommateurs](references/consumer-compatibility.md)

Le dépôt contient une recette qui installe un CLI, une bibliothèque partagée et un plugin. La sonde appelle la fonction du plugin et vérifie le résultat calculé. Les tests savent distinguer un fichier manquant, un module chargeable sans le bon symbole et une ABI incompatible. [Recette et scénarios reproductibles](examples/runtime-probes.md)

```mermaid
flowchart TD
    CLI["qemu-check-probe 21"] --> LIB["libqemucheck.so.1"]
    LIB --> OPEN{"Ouverture du plugin"}
    OPEN -->|Absent| E3["Code 3 • chargement impossible"]
    OPEN -->|Chargé| ENTRY{"Symbole d’entrée disponible"}
    ENTRY -->|Non| E4["Code 4 • entrée manquante"]
    ENTRY -->|Oui| ABI{"ABI compatible"}
    ABI -->|Non| E5["Code 5 • ABI incompatible"]
    ABI -->|Oui| CALL["Appel de la fonction"]
    CALL --> OUT["Code 0 et stdout scaled=42"]
```

Pour un premier essai plus court, le [scénario systemd](examples/README.md) montre comment injecter un défaut dans une copie jetable de la couche. Le fichier installé contient toujours `green`, mais le programme écrit `indicator=amber`. Le contrôle de présence réussit et le contrôle fonctionnel détecte le défaut.

## Tester la dégradation et la reprise

Une campagne de résilience a besoin d’un **témoin avant la panne** et d’une **transaction neuve après sa disparition**. Pour vérifier un client HTTP, le serveur de démonstration rend successivement 503, 503 puis 200. Sa trace indique ce que la dépendance a servi. La preuve de reprise vient du client du produit, par exemple un seul enregistrement persistant avec le marqueur attendu. [Treize scénarios de dégradation et leurs preuves](references/degradation.md)

```mermaid
sequenceDiagram
    participant E as Exécuteur
    participant A as Application dans QEMU
    participant D as Dépendance locale
    E->>A: Déclencher une transaction identifiée
    A->>D: Premier appel
    D-->>A: 503
    A->>D: Nouvelle tentative
    D-->>A: 503
    A->>D: Dernière tentative prévue
    D-->>A: 200 avec le marqueur
    E->>A: Relire le résultat par le chemin utilisateur
    A-->>E: Valeur et nombre de transactions validées
```

## Exécuter une campagne

Les commandes suivantes s’exécutent dans le projet Yocto. Remplacer `meta-produit`, `origin/main` et le contrat par ceux du projet. Le répertoire de campagne conserve le plan figé et les preuves.

```sh
SKILL="$HOME/.codex/skills/yocto-boot-witness"
RUN="$(mktemp -d)"
BASE="$(git -C meta-produit merge-base HEAD origin/main)"
python3 "$SKILL/scripts/inventory.py" --repo meta-produit --base "$BASE" > "$RUN/diff.json"
python3 "$SKILL/scripts/plan_checks.py" --inventory "produit=$RUN/diff.json" \
  --domain library --domain cli \
  --contract 'probe.scale=La commande livrée avec 21 renvoie le code 0 et scaled=42.' \
  --output "$RUN/plan.json"
```

1. **Figer le contrat.** Examiner les chemins sans classification, sélectionner les contrôles et compléter les valeurs, délais et observations attendues. Le JSON du plan propose des tests. Les agents inscrivent les assertions retenues dans le manifeste.
2. **Construire et exercer.** Utiliser le shell BitBake habituel et les suites définies pour cette image. Conserver le manifeste des paquets, les identités des entrées de boot, les journaux et l’ID de chaque invité. Un reboot du même disque teste la persistance ; un boot sur copie neuve teste le premier démarrage.
3. **Vérifier et rendre le verdict.** Le vérificateur rejoue les assertions obligatoires sur une seconde instance. Le rapporteur relit les fichiers de preuves, vérifie leurs empreintes et rapproche les observations. [Checklist de clôture](references/checklist.md) · [Manifeste complet et codes de sortie](references/report.md)

```sh
python3 "$SKILL/scripts/report.py" "$RUN/manifest.json" \
  --json "$RUN/report.json" --markdown "$RUN/report.md"
```

**Lire le résultat.** `PASS` demande deux résultats concordants sur toutes les assertions obligatoires. `FAIL` désigne un écart observé. `INSTABLE` conserve une intermittence ou un désaccord succès/échec. `BLOCKED` permet par exemple de remettre les observations de l’exécuteur quand le vérificateur manque. Les contrôles non exécutés et les exclusions motivées restent visibles. Les agents examinent le contenu des journaux et le résultat métier ; l’empreinte permet d’identifier le fichier qu’ils ont examiné.

## Prouver une correction

Conserver les deux manifestes, les logs et les artefacts de chaque itération sous des chemins stables. Corriger la couche, reconstruire et redémarrer. La comparaison relit les deux campagnes et signale une assertion disparue, un attendu changé, une autre machine, un invité réutilisé ou un jeu d’artefacts identique.

```sh
python3 "$SKILL/scripts/compare_runs.py" avant/manifest.json apres/manifest.json
```

`VERIFIED_CHANGE` exige au moins un défaut initial reproduit par les deux agents, un jeu d’artefacts de boot modifié et une campagne candidate réussie. `STILL_FAILING` indique une campagne comparable qui échoue encore. `INCONCLUSIVE` détaille les preuves manquantes ou les écarts entre les campagnes. Le vérificateur relit aussi le diff des tests pour repérer une assertion affaiblie malgré un libellé inchangé. [Règles de comparaison](references/report.md#comparer-deux-itérations)

### Et si la panne ne se produit qu’un démarrage sur cinq ?

Figer l’image et le profil d’essai, conserver chaque manifeste puis agréger les campagnes. Le profil décrit les ressources QEMU, l’état initial, les délais et les stimuli. Choisir le nombre de démarrages avant l’expérience pour éviter d’arrêter la campagne au premier passage vert. Le bilan indique les occurrences par assertion et les boots concernés. [Mesurer la répétabilité](references/repeatability.md)

```sh
python3 "$SKILL/scripts/repeatability.py" run-01/manifest.json run-02/manifest.json run-03/manifest.json
```

## Tester le dépôt lui-même

Depuis la racine du **skill** :

```sh
python3 -m unittest discover -s tests -v
python3 -m unittest discover -s examples/resilience -v
# Sous Linux, avec GNU Make et un compilateur C
CC=gcc python3 examples/check-runtime-probes.py
```

Ces commandes exercent les outils de campagne, le serveur de dégradation et la sonde native. Les essais embarqués requièrent le build Scarthgap et le démarrage effectif de l’image. Les procédures fournissent les cas OEQA à sélectionner et les résultats à recueillir dans l’invité. [Service au démarrage](examples/README.md) · [Chargeur, bibliothèque et CLI](examples/runtime-probes.md)

| Vérification de cette version | Résultat |
|---|---|
| Tests du planificateur, des rapports, de la comparaison, de la répétabilité et de l’inventaire | 40 tests réussis sous Windows et Linux. |
| Dépendance HTTP de démonstration | 2 tests réussis sous Windows et Linux. |
| CLI, bibliothèque et plugins compilés sous Alpine Linux avec GCC | 20 invocations réussies avec contrôle des codes et des sorties. |
| Recettes Scarthgap et cas OEQA embarqués | 5 cas pour le service et 7 pour le CLI. Le build BitBake et le rejeu dans l’image QEMU du projet restent à effectuer. |
