# Repérer une panne intermittente

Un service échoue au premier démarrage et réussit au suivant. Pour déterminer si le résultat varie dans des conditions comparables, organiser une **série de campagnes sur la même construction**. Chaque campagne comporte un démarrage exécuteur et un démarrage vérificateur. Préparer le nombre de répétitions avant la collecte, conserver tous les essais dans l’ordre, y compris les campagnes bloquées.

## Figer le profil de l’essai

Créer un fichier de profil décrivant le modèle QEMU, les vCPU et la mémoire, l’accélération, les options du lanceur susceptibles d’affecter l’essai, l’état initial du disque, les dépendances externes, la procédure et les données d’entrée, le budget d’attente, et la version du code des tests. Garder la même copie immuable pour la série. Si une graine ou un scénario de charge varie volontairement, lancer une série par profil.

Ajouter `test_profile` à `build.artifacts` dans chaque manifeste, en plus du disque et des autres artefacts de démarrage. Lui donner le chemin du profil et son empreinte calculée avec `scripts/fingerprint.py`, puis renseigner ce rôle dans les empreintes relevées par chaque agent dans `runs.<rôle>.artifacts`. Les journaux doivent permettre au vérificateur de recouper le profil déclaré avec le lancement réel. Conserver les UUID de boot, les ports éphémères et les horodatages dans les journaux propres à chaque exécution. [Format des manifestes](report.md)

## Analyser la série

```sh
python3 scripts/repeatability.py run-01/manifest.json run-02/manifest.json run-03/manifest.json
```

Le programme relit les artefacts et les preuves des manifestes d’origine. Il exige la même machine, la même recette image, tous les mêmes rôles et empreintes d’artefacts, les mêmes assertions obligatoires et attendus, ainsi que des UUID de boot distincts pour toute la série. Si l’un de ces contrôles échoue, le résultat conserve les observations campagne par campagne et indique la cause de l’incomparabilité.

Pour une série comparable, `checks` contient une carte des occurrences par assertion. Chaque observation est rattachée à son numéro de campagne (l’ordre des arguments commence à 1), son rôle et son boot. Par exemple, trois PASS et un FAIL sur deux campagnes donnent un résultat intermittent. Une panne reproductible sur un autre test reste visible à sa propre ligne. Les détails et chemins des preuves restent accessibles dans `campaigns`.

| Verdict global | Interprétation | Code |
|---|---|---|
| `ALL_PASSED` | Tous les contrôles ont réussi sur les boots observés. | 0 |
| `INTERMITTENT` | Au moins un contrôle alterne succès et échec, ou porte un constat INSTABLE documenté dans une campagne complète. | 1 |
| `REPRODUCIBLE_FAILURE` | Au moins un contrôle échoue sur tous les boots observés, les autres ont un résultat stable et la série est complète. | 1 |
| `INCONCLUSIVE` | Série incomplète ou incompatible, contrôle non exécuté ou bloqué, ou événement de campagne demandant une revue. Les statuts disponibles figurent dans le détail. | 2 |

Les décomptes s’appliquent aux boots observés avec ce profil. Conserver les limites de la campagne lors de la qualification. Une série de quatre succès permet d’annoncer quatre réussites et de donner leurs conditions de reproduction ; elle ne suffit pas à quantifier la fiabilité du produit en exploitation.
