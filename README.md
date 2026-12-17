# Gary Kerber's digital business cards

One card per business, plus a "My cards" app for sharing them from a phone.

- `site/` is what goes live at https://surgency.cloud/cards/
  - `site/<business>/` is each card: the page, its contact file (.vcf), link-preview image and thumbnail.
  - `site/index.html` is the "My cards" app: pick one or more cards, then show a QR code or share a link. It can be added to an iPhone home screen.
  - `site/s/` is the page people open from a multi-card link or QR code, with one combined contact file for every combination in `site/s/v/`.
- `src/` rebuilds `site/`: `python3 src/build.py --out site` (all card details live in `src/build.py`).
- `publish.yaml` is the one-shot Hostinger Docker job that copies `site/` onto the server.
