# Une IA peut-elle lire Proust ?

Comparaison de transcriptions de brouillons de Proust (référence, HTR, LLM multimodal).

- `site/` : le site statique publié. `index.html` et `images/` sont générés par `experiences/biscotte/scripts/generer_site.py` : modifier `gabarit_site.html`, pas le résultat.
- `experiences/biscotte/` : données, lectures des modèles et calcul des scores (voir `PROTOCOLE.md`).
- `.github/workflows/azure-static-web-apps.yml` : déploiement automatique vers Azure Static Web Apps à chaque push sur `main`, avec un environnement de prévisualisation par pull request.

## Réglage côté Azure (une seule fois)

1. Portail Azure → créer une ressource **Static Web App** (plan Free), source de déploiement **Other** (et non GitHub, pour garder ce workflow).
2. Dans la ressource : **Overview → Manage deployment token**, copier le jeton.
3. Sur GitHub : **Settings → Secrets and variables → Actions → New repository secret**, nom `AZURE_STATIC_WEB_APPS_API_TOKEN`, coller le jeton.
4. Le site est publié à l'adresse `https://<nom>.azurestaticapps.net` affichée dans **Overview**. C'est une ressource séparée : elle ne touche pas à unefaimdevie.fr. Un domaine personnalisé reste facultatif et n'est pas configuré ici.

Aucun secret ne doit être commité dans ce dépôt.
