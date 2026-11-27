# Générer le rapport

Le coordinateur fige `required_tests` et `expectations` avant la construction. Chaque agent conserve son propre répertoire de preuves. Une itération de correction produit un nouveau manifeste. L’ancien manifeste, ses logs et les empreintes correspondantes restent consultables.

```sh
python3 <skill>/scripts/report.py RUN/manifest.json --json RUN/report.json --markdown RUN/report.md
```

Python 3.9+ suffit. Sans `--json`, la sortie standard contient le JSON. Pour conserver les preuves, choisir des chemins de sortie neufs. Code 0 pour PASS, 1 pour FAIL ou INSTABLE, 2 pour toute autre issue, entrée invalide ou erreur d’écriture.

### Manifeste UTF-8 de version 1

Voici le schéma par l’exemple. Remplacer chaque texte entre chevrons par une valeur réelle. Dans cet exemple, le lanceur emploie un noyau intégré au disque. Déclarer également chaque entrée de boot externe réellement chargée (noyau, DTB, initramfs, firmware, paramètres de lancement pertinents). Désigner le support du système par `disk`, `rootfs`, `initramfs` ou `bundle`. Identifier la base immuable en cas d’overlay privé par run.

```json
{
  "version": 1,
  "build": {
    "machine": "ma-machine",
    "image": "mon-image",
    "artifacts": {"disk": {"path": "/deploy/image-resolue.wic", "sha256": "<sha256 disque>"}}
  },
  "required_tests": ["service.reponse"],
  "expectations": {"service.reponse": "GET /status répond 200 avec ready=true après le boot."},
  "runs": {
    "executor": {
      "agent_id": "<identité de l’agent exécuteur>",
      "run_id": "exec-001",
      "boot_id": "<UUID lu dans /proc/sys/kernel/random/boot_id>",
      "machine": "ma-machine",
      "image": "mon-image",
      "artifacts": {"disk": "<sha256 disque>"},
      "launch": {"path": "exec/boot.log", "sha256": "<sha256 log>"},
      "tests": {"service.reponse": {
        "status": "PASS",
        "observed": "HTTP 200, ready=true",
        "evidence": {"path": "exec/probe.log", "sha256": "<sha256 preuve>"}
      }}
    },
    "verifier": {
      "agent_id": "<identité de l’agent vérificateur>",
      "run_id": "review-001",
      "boot_id": "<UUID lu après le démarrage indépendant>",
      "machine": "ma-machine",
      "image": "mon-image",
      "artifacts": {"disk": "<sha256 disque>"},
      "launch": {"path": "review/boot.log", "sha256": "<sha256 log indépendant>"},
      "tests": {"service.reponse": {
        "status": "PASS",
        "observed": "HTTP 200, ready=true",
        "evidence": {"path": "review/probe.log", "sha256": "<sha256 preuve indépendante>"}
      }}
    }
  }
}
```

Le journal de lancement doit permettre de retrouver la commande QEMU complète, la machine sélectionnée et les artefacts de base effectivement chargés. Les champs `artifacts` des runs viennent de cette observation. Les logs de test contiennent la commande ou le cas OEQA, le code de retour, la sortie et l’identité du run. Les instructions de vérification et les extraits du rapport n’ont pas valeur de preuve d’exécution.

Les chemins d’artefacts peuvent être absolus. Les chemins de preuves sont relatifs au répertoire du manifeste et doivent rester dedans. Les SHA-256 sont des chaînes hexadécimales minuscules de 64 caractères. Le rapporteur relit les fichiers, compare machine, image et ensemble exact d’empreintes, exige deux identités d’agents, de runs et de boots différentes, et rejette toute preuve partagée entre les deux runs (liens physiques compris). Les agents peuvent employer des commandes qui produisent la même sortie. Le vérificateur contrôle dans les journaux que les déclarations correspondent à ce qui a réellement été lancé. Le rapporteur ne peut établir, à partir d’une identité déclarée, qui a physiquement émis une commande.

### Statuts et résultats partiels

- **PASS** exige un PASS des deux agents pour chaque assertion obligatoire, avec preuves et provenance valides.
- **FAIL** enregistre une violation observée. Deux résultats PASS/FAIL contradictoires pour la même assertion donnent **INSTABLE**. Un résultat explicitement INSTABLE conserve l’intermittence observée. Un échec stable sur une autre assertion reste prioritaire pour le verdict global.
- **NOT_RUN**, **NA**, **SKIP**, **BLOCKED** et **INSTABLE** demandent aussi `reason` et une preuve (journal de collecte, diagnostic d’environnement ou attestation de la limite). NA signifie « hors domaine », NOT_RUN « aucune exécution ». Pour écarter durablement une assertion obligatoire, revoir et versionner le contrat. Une campagne comprenant un obligatoire hors domaine ne reçoit pas PASS.
- Si le vérificateur est indisponible, omettre `runs.verifier` et consigner le motif dans les événements. Le rapport affiche les observations vérifiables de l’exécuteur, le contrôle absent et un verdict global BLOCKED. Une incohérence d’identité ou une preuve altérée bloque aussi la validation.
- Pour un test hors du plan, conserver sa ligne dans `runs.<role>.tests`. Un FAIL hors plan est affiché et fait échouer une campagne dont la provenance est vérifiable. Tout autre ajout hors plan empêche un PASS implicite.
- Avant qu’une image ou un boot soit disponible, ajouter un tableau `events` au manifeste pour conserver la première rupture ainsi que les contrôles déjà réussis. Chaque événement comprend `stage`, `status`, `expected`, `observed`, `evidence` et, pour les statuts autres que PASS/FAIL, `reason`. Par exemple, consigner la tâche BitBake en échec, le code de retour et son log. Les événements sont conservés même si `build` ou les runs sont encore absents. Le verdict global reste BLOCKED lorsque l’image et deux observations indépendantes ne peuvent pas être qualifiées.
- Conserver un manifeste par itération. À l’intérieur d’un même manifeste, un événement FAIL représente une exigence encore en échec. Un succès après correction se documente dans le nouveau manifeste. Reporter en INSTABLE une alternance de succès et d’échecs à artefacts et stimuli inchangés.

Le JSON conserve les empreintes, les identifiants, les attendus et les observations. Le Markdown résume les écarts, les attendus, les preuves et les cas hors plan. Pour une campagne volumineuse, joindre l’inventaire et la matrice de couverture décrite dans la checklist.

### Comparer deux itérations

Depuis le dépôt, lancer `python3 scripts/compare_runs.py avant/manifest.json apres/manifest.json`. Le comparateur relit et valide les pièces originales des deux manifestes. Garder les anciens artefacts sous des chemins immuables ; un lien de déploiement qui pointe désormais sur la candidate empêche de revalider le premier build.

Le JSON donne, pour chaque ID, le verdict initial et le verdict candidat. La preuve d’une correction fonctionnelle demande deux observations initiales FAIL concordantes pour au moins une assertion prévue, puis une candidate PASS. Les tests initialement planifiés gardent leur identifiant et leur attendu. Les échecs et intermittences des événements initiaux demandent un événement PASS de même étape et de même attendu. Un échec hors plan exige d’abord la formalisation d’un contrat. Les ajouts d’assertions sont permis sur la candidate.

Les deux campagnes doivent conserver la MACHINE, la recette image et les rôles des artefacts, avec au moins une empreinte différente et des boots distincts. Le composant modifié peut être le noyau, un DTB ou le disque : vérifier lequel portait le correctif. L’outil compare les observations et les identités déclarées. Le vérificateur relit les tests, leurs stimuli, les conditions d’essai et le diff du produit pour établir la cause.

Codes de sortie : 0 pour `VERIFIED_CHANGE`, 1 pour `STILL_FAILING`, 2 pour `INCONCLUSIVE`. Une panne avant boot ou une intermittence sans reproduction stable peut rester documentée dans les rapports individuels sans permettre de certifier la correction par ce comparateur.
