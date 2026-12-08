# LOOPR — RUNBOOK (version allégée ; la tâche lit ce fichier seul, rien d'autre sauf si besoin)

Chaîne LOOPR : clips ANGLAIS pour Content Rewards. TikTok @drmetrix via Buffer, canal `6b12ddd88541f09ecb44b9c7`, org `6afa0ec6b734c24f5af94d04`. Ne JAMAIS toucher aux autres canaux Buffer ni aux comptes Zernio. Réponses à Mathieu en français ; vidéos et légendes en anglais.

## Règles
- Sources AVEC dialogue (talk-shows, podcasts, streamers, créateurs). Sans parole : non. Pas de politique, religion, avortement, genre, immigration, trading/crypto.
- Un clip = un moment qui se comprend seul (réplique, retournement, chiffre choc). 20 à 60 s (ou durée de la campagne). Sous-titres fidèles, gros mots censurés (f*ck). Accroche facultative = citation EXACTE.
- Charte et habillage figés (`tools/brand.py`, `tools/make_loopr.py`) : NE PAS modifier. Si une campagne impose son habillage : `"brand": false, "end_card": false`.

## Chaque jour (3 vidéos)
1. Sources : release GitHub `sources` du dépôt. `gh api repos/shinkoco/loopr-videos/releases`, puis `curl -L -H "Accept: application/octet-stream" -H "Authorization: token $(gh auth token)" <asset.url>`. Ignorer les ids de `sources/done.txt`. Aucune source = répondre « LOOPR : plus de sources » et s'arrêter (écrire la note au hub). Ne jamais contourner l'anti-bot YouTube.
2. `pip install --break-system-packages faster-whisper opencv-python-headless`. Choisir le passage : lire `<id>.info.json` (champ `heatmap`) et ne transcrire/lire QUE autour des pics (`python3 tools/transcribe.py` sur le fichier, puis lire seulement ±90 s autour du pic, jamais tout le fichier). Plusieurs extraits sans recouvrement par source possibles.
3. Écrire `clips/AAAA-MM-JJ/<slug>.json` (format en tête de `tools/make_loopr.py` ; `"n"` = numéro du clip du jour) et rendre : `nohup python3 tools/make_loopr.py spec.json out.mp4` (2-5 min).
4. Contrôle : durée (ffprobe) + UNE seule planche de 6 images en petite taille (`ffmpeg … tile=3x2, scale=240:-2`), regardée une fois : sous-titres complets, visage non coupé.
5. Hébergement : branche orpheline `publish` (2 derniers jours seulement) : `git checkout --orphan publish-tmp`, `git rm -rfq --cached .`, `git add -f AAAA-MM-JJ/*.mp4`, commit, `git push -f origin publish-tmp:publish`, revenir sur main. URL `https://raw.githubusercontent.com/shinkoco/loopr-videos/publish/AAAA-MM-JJ/<slug>.mp4` (attendre 200).
6. Publication AUTOMATIQUE (jamais de brouillon) : Buffer `create_post`, 3 posts à **18:30, 21:30, 00:30** (Europe/Paris), customScheduled, schedulingType automatic, dueAt avec offset Paris, vidéo = URL raw. `list_posts` avant : pas deux posts au même créneau. Vérifier « scheduled ». Légende : 1 phrase accrocheuse + 3-5 hashtags (ceux de la campagne d'abord ; sinon #loopr + sujet). Jamais #fyp #viral.
7. Mettre à jour `published.json`, `sources/done.txt`, `hub/loopr.json`, puis UN commit + push sur main.

## Chaque lundi seulement (et si `sources/todo.txt` est vide)
Mettre à jour `sources/campaigns.md` (liste : https://contentrewards.com/c/discover/clipping , anglais, dialogue, CPM ≥ 1 $, budget restant) et remplir `sources/todo.txt` le mardi, jeudi et samedi (`id | lien | auto | auto`, ~4 par passage, 25 min max par vidéo). Recherche YouTube sans téléchargement : `yt-dlp --flat-playlist --print "%(id)s | %(duration)s | %(view_count)s | %(channel)s | %(title)s" "https://www.youtube.com/results?search_query=<requête>&sp=EgQIBBgD"`. Les autres jours : aucune recherche web.

## Soumission Content Rewards
Le lien du post doit être soumis dans les 30 min après publication ; je ne peux pas me connecter. Écrire la liste « à soumettre » (campagne + heure) dans `hub/loopr.json` > `notes`. Mathieu soumet depuis son téléphone.

## HUB (hub/loopr.json)
Format : HUB.md de studiomgi/studiomgi.github.io (exemple hub/tellr.json). Relire avant d'écrire. Chiffres via Zernio/Buffer, JAMAIS inventés (null). `alerts` = uniquement erreurs et blocages (préfixe « LOOPR : »), le reste dans `notes`.

## Réponse finale
UNE ligne « LOOPR : OK ». Erreur ou blocage : 2-3 phrases (quoi, ce que Mathieu doit faire).
