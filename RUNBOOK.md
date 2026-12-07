# LOOPR — RUNBOOK de la tâche quotidienne

Chaîne : LOOPR | Clips généralistes en **anglais** (US/UK/CA/AU) pour le programme **Content Rewards** (contentrewards.com : on est payé au millier de vues sur les campagnes de marques). Slogan « Watch it again. ». Bio : « Clips worth a second watch. New every day. »
TikTok : compte @drmetrix (ex-OUTRATL ; l'identifiant devient @loopr après le 1/1), via **Buffer**, canal `6b12ddd88541f09ecb44b9c7`, organisation `6afa0ec6b734c24f5af94d04`.
Ne JAMAIS toucher aux autres canaux Buffer ni aux comptes Zernio. Réponses à Mathieu toujours en français ; contenu publié en anglais.

## Principe
Content Rewards = campagnes avec **vidéos sources fournies par la marque** (lien Drive/YouTube dans la fiche de campagne) + règles (durée, hashtags, mention). On découpe, recadre en 9:16, sous-titre en anglais, on publie sur le compte, puis on **soumet le lien du post** à la campagne dans les 30 min après publication (1 post par campagne ; pas de botting ; ne jamais acheter de vues).
Hors campagne (compte LOOPR « vitrine ») : clips de talk-shows/podcasts/créateurs à fort potentiel, mêmes règles de montage.

## Règles éditoriales
- Priorité aux sources **avec dialogue** (talk-shows, streamers, créateurs, podcasts) : sous-titrables et jugeables par la transcription. Les sources sans parole (gaming, musique) demandent un contrôle visuel : seulement si la campagne paie bien.
- Un clip = un moment qui se comprend seul (réplique, retournement, chiffre choc, fou rire). Durée finale **20 à 60 s**, ou celle imposée par la campagne. Couper les temps morts du début.
- Sous-titres anglais FIDÈLES (corriger la transcription, censurer les gros mots : f*ck). Accroche optionnelle = citation EXACTE avec *mot clé*.
- Pas de politique, religion, avortement, genre/identité, immigration, ni sujets sensibles (signalements, démonétisation). Respecter les règles/mentions de la campagne (hashtags obligatoires, pas de logo concurrent, etc.).
- Charte LOOPR figée (voir tools/brand.py : bleu #1654FF, marine, blanc, glace ; Montserrat 800 ; alignement à gauche). NE PAS modifier. Si la campagne impose un habillage : `"brand": false, "end_card": false` dans la spec.

## Sources
Cloud sans accès à YouTube : le Mac de Mathieu télécharge (yt-dlp) et monte dans la release GitHub `sources` de ce dépôt.
1. Campagnes : la tâche lit `sources/campaigns.md` (liste tenue à jour : nom, CPM, durée, lien source, règles, statut) et écrit les liens à télécharger dans `sources/todo.txt` (`id | lien | auto | auto`).
2. Mathieu double-clique sur le script Mac sources (mardi, jeudi, samedi) : vidéos entières + `<id>.info.json` dans la release `sources`.
3. La tâche lit la release : `gh api repos/shinkoco/loopr-videos/releases`, puis `curl -H "Accept: application/octet-stream" -H "Authorization: token $(gh auth token)" <asset.url>`. Elle NE PEUT PAS supprimer d'asset : elle ajoute l'id dans `sources/done.txt` quand la source est épuisée.
Recherche YouTube sans téléchargement autorisée : `yt-dlp --flat-playlist --print "%(id)s | %(duration)s | %(view_count)s | %(channel)s | %(title)s" "https://www.youtube.com/results?search_query=<requête>&sp=EgQIBBgD"`. Ne jamais remettre un id déjà dans done.txt. Ne JAMAIS contourner le contrôle anti-bot YouTube.

## Production (chaque jour, 3 vidéos)
1. `pip install --break-system-packages faster-whisper opencv-python-headless yt-dlp` ; ffmpeg présent.
2. Pour chaque source : `python3 tools/transcribe.py <fichier> > mots.txt`, lecture de `<id>.info.json` (`heatmap` = passages les plus revus), choix du meilleur passage. Plusieurs extraits sans recouvrement par source possibles ; noter chacun dans `published.json`.
3. Écrire `clips/AAAA-MM-JJ/<slug>.json` (format en tête de `tools/make_loopr.py` ; mettre `"n"` = numéro du clip du jour ; habillage « loop » : anneau de progression, sous-titres mot par mot en majuscules avec le mot prononcé surligné en bleu), puis `nohup python3 tools/make_loopr.py spec.json out.mp4` (2-5 min).
4. Contrôle : durée (ffprobe) et UNE planche de 6 images (ffmpeg tile) : sous-titres complets, pas de visage coupé, rien dans les zones TikTok.
5. Hébergement : branche `publish` orpheline (vidéos des 2 derniers jours seulement) : `git checkout --orphan publish-tmp`, `git rm -rfq --cached .`, ajouter `AAAA-MM-JJ/*.mp4`, commit, `git push -f origin publish-tmp:publish`, revenir sur main. URL : `https://raw.githubusercontent.com/shinkoco/loopr-videos/publish/AAAA-MM-JJ/<slug>.mp4` ; attendre 200.

## Publication (TOUT EN AUTOMATIQUE, jamais de brouillon)
- TikTok (Buffer, canal 6b12ddd88541f09ecb44b9c7) : 3 posts par jour à **18:30, 21:30 et 00:30 heure de Paris** (= heures de pointe US/UK) via `create_post`, customScheduled, schedulingType automatic, dueAt avec offset Europe/Paris. Avant d'envoyer, `list_posts` : jamais deux posts sur le même créneau. Vérifier « scheduled ».
- Légende en anglais : 1 phrase accrocheuse avec mot-clé naturel + 3-5 hashtags (ceux imposés par la campagne d'abord ; sinon #loopr + sujet). Jamais #fyp #viral.
- Mettre à jour `published.json` (date, source, campagne, passage, slug, heures, ids de posts, lien du post si connu), commit + push sur main.

## Soumission Content Rewards (étape qui demande Mathieu)
Pour chaque post lié à une campagne : le lien TikTok du post doit être soumis dans les 30 min après publication. La tâche ne peut pas se connecter à Content Rewards. Elle écrit dans `hub/loopr.json` > `notes` la liste « à soumettre » (campagne + heure de publication) ; tant qu'aucune automatisation navigateur n'est en place, Mathieu soumet depuis son téléphone.

## Communication
Réponse finale = UNE ligne « LOOPR : OK ». Seulement en cas d'erreur ou blocage : 2-3 phrases en français. Cas fréquent : plus de sources → « LOOPR : plus de sources, lance le script Mac sources ».

## HUB (https://studiomgi.github.io)
Après la publication, écrire `hub/loopr.json` (format : HUB.md de studiomgi/studiomgi.github.io, exemple hub/tellr.json de TELLR) : name « LOOPR », headline, summary, kpis TikTok (vues 7 j), followers (goal 1000), today, upcoming, trend, videos, notes, analyses (bilan chaque lundi). Chiffres via Zernio ou Buffer, JAMAIS inventés : null si inconnu. SILENCE : `alerts` (préfixées « LOOPR : ») = uniquement erreurs et blocages non résolus ; le reste dans `notes`. Relire le fichier avant d'écrire.
