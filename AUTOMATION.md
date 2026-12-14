# Vidéo quotidienne automatique (8:10, Montréal)

Chaque matin, GitHub Actions :

1. choisit un script dans `daily/scripts/` (rotation par jour de l'année) ;
2. génère la voix (ElevenLabs), l'aligne, monte la musique et les effets ;
3. construit 8–11 plans animés (blocky 3D) d'environ 30 s ;
4. rend la vidéo en 8 morceaux sur 8 machines, puis les recolle (900 images, 30 s) ;
5. dépose le MP4 dans une *release* GitHub (URL publique) ;
6. publie sur YouTube, TikTok et Instagram (si les secrets sont configurés).

Workflow : `.github/workflows/daily-short.yml` — projet généré : `blocky-studio/projects/daily/`.
Fuseau : deux crons UTC (12:10 et 13:10) et une garde `TZ=America/Toronto` : un seul des deux s'exécute, à 8 h 10 heure de Montréal, été comme hiver.

## 1. Secrets à ajouter (obligatoire pour publier)

GitHub → le dépôt → **Settings → Secrets and variables → Actions → New repository secret**.

| Nom | Obligatoire | Rôle |
| --- | --- | --- |
| `ELEVENLABS_API_KEY` | oui, pour la voix | clé ElevenLabs |
| `ELEVENLABS_VOICE_ID` | non | voix précise ; sinon Roger. Pour la voix du short : `TX3LPaxmHKxFdv7VOQHJ` |
| `YOUTUBE_CLIENT_ID` | YouTube | OAuth Google |
| `YOUTUBE_CLIENT_SECRET` | YouTube | OAuth Google |
| `YOUTUBE_REFRESH_TOKEN` | YouTube | jeton longue durée |
| `IG_USER_ID` | Instagram | id du compte Instagram Business |
| `IG_ACCESS_TOKEN` | Instagram | jeton Meta longue durée (~60 jours) |
| `TIKTOK_ACCESS_TOKEN` | TikTok | jeton d'accès (24 h) |
| `TIKTOK_CLIENT_KEY` | non | rafraîchit le jeton TikTok |
| `TIKTOK_CLIENT_SECRET` | non | rafraîchit le jeton TikTok |
| `TIKTOK_REFRESH_TOKEN` | non | rafraîchit le jeton TikTok |

Tant qu'un service n'a pas ses secrets, son étape affiche `SKIP` : la vidéo est quand même produite,
la publication de ce service est simplement ignorée.

**Important :** la clé ElevenLabs a déjà circulé en clair. Crée une nouvelle clé dans ElevenLabs,
supprime l'ancienne, et mets la nouvelle dans `ELEVENLABS_API_KEY`.

## 2. YouTube (le plus simple)

1. Google Cloud Console → nouveau projet → activer **YouTube Data API v3**.
2. Écran de consentement OAuth : **External**, ajoute ton compte comme *test user*, puis passe le
   statut de publication à **In production** (sinon le jeton expire après 7 jours).
3. Identifiants → **Créer des identifiants → ID client OAuth → Application de bureau** →
   télécharge le JSON sous le nom `client_secret.json` dans `blocky-studio/scripts/`.
4. Sur ton ordinateur :
   ```bash
   pip install google-auth-oauthlib
   python blocky-studio/scripts/get_youtube_refresh_token.py
   ```
   Une page s'ouvre, autorise l'accès. Le script affiche les trois valeurs à copier dans les secrets.

## 3. Instagram (Reels)

Prérequis : compte **Professionnel** (Business/Creator) relié à une page Facebook, et une app Meta.

1. developers.facebook.com → créer une app → ajouter le produit **Instagram Graph API**.
2. Récupérer l'`IG_USER_ID` :
   ```bash
   curl "https://graph.facebook.com/v21.0/me/accounts?access_token=VOTRE_JETON"
   # puis, avec l'id de la page :
   curl "https://graph.facebook.com/v21.0/PAGE_ID?fields=instagram_business_account&access_token=VOTRE_JETON"
   ```
3. Générer un **jeton longue durée** (60 jours) via l'explorateur Graph API avec les permissions
   `instagram_basic`, `instagram_content_publish`, `pages_show_list`, `pages_read_engagement`.
   Le mettre dans `IG_ACCESS_TOKEN`.
4. Instagram exige une **URL publique** : le workflow crée une release `daily-AAAA-MM-JJ` et utilise
   `https://github.com/.../releases/download/daily-AAAA-MM-JJ/out_full_video.mp4` (dépôt public requis).
5. Le jeton expire après ~60 jours : le régénérer et mettre à jour le secret.

## 4. TikTok (le plus contraignant)

1. developers.tiktok.com → créer une app → demander la permission **Content Posting API / Direct Post**.
2. Autoriser ton compte, récupérer `TIKTOK_ACCESS_TOKEN` (valide 24 h) et éventuellement
   `TIKTOK_REFRESH_TOKEN` + `TIKTOK_CLIENT_KEY` + `TIKTOK_CLIENT_SECRET` (le script rafraîchit le jeton).
3. Le jeton de rafraîchissement change à chaque utilisation et n'est pas réécrit dans les secrets :
   tant que l'app n'est pas auditée/approuvée, il faudra parfois recoller un jeton à la main.
   C'est une limite de TikTok, pas du workflow.

## 5. Lancer un essai

1. Pousse ces fichiers sur `main` (fait).
2. GitHub → onglet **Actions** → **daily-short** → **Run workflow** (déclenchement manuel ignoré par la garde d'heure).
3. Vérifie l'artefact `daily-video`, la release du jour, puis les logs des étapes de publication.

En local (sans publier) :
```bash
cd blocky-studio
set -a; . ./.env; set +a
SCRIPT_INDEX=0 bash scripts/prepare_daily.sh   # script, voix, plans, montage
npx remotion render src/index.ts Final out/test.mp4 --props=projects/daily/final_noao.json --gl=swangle
```

## 6. Ajouter ou changer un sujet

Dépose un fichier `daily/scripts/mon_sujet.txt` :

```
TITLE: Le titre de la vidéo
Le texte à raconter, 75 à 79 mots, en anglais, une seule phrase par idée.
```

Le texte doit faire ~75–79 mots pour tenir en 30 s ; s'il dépasse, le script accélère légèrement
la voix (`atempo`). Le premier acteur montre le sujet, `shadow` peut apparaître selon les plans.

## Notes

- Format : 720×960 (vertical 3:4), 30 images/s, H.264 + AAC, exactement 30,0 s. Les trois plateformes
  l'acceptent ; si l'une recadre, on passera à 1080×1920 plus tard.
- Le rendu coupe l'occlusion ambiante et le MSAA (`SAMPLES=1`) pour tenir dans les minutes gratuites.
- Les scripts de publication sont dans `blocky-studio/scripts/publish_*.py` ; ils ne font rien sans secrets.
