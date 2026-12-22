# Setup

Python 3.9 or newer. No packages to install.

| Command | What it does |
|---|---|
| `GITHUB_TOKEN=$(gh auth token) python3 scripts/fetch_data.py` | Downloads public data and the avatar into `data/` |
| `python3 scripts/build.py` | Draws `assets/*.svg` and writes `README.md` |
| `python3 scripts/validate.py --links` | Checks the SVGs and every link |

`README.md` and `assets/` are generated. Edit `config/profile.json` (words, links, projects, tools, colours) or `scripts/build.py` (drawings), then build again.

## Portrait

The frame shows the account's GitHub avatar. While that is GitHub's default pattern, the pattern is redrawn in the page's colours. Once a photo is uploaded to GitHub, the next update shows the photo, unedited. To use a different picture, put a square JPEG or PNG of about 400 px in the repository and set `"portrait": "path/to/photo.jpg"`.

## Projects

Each project needs an `id` with a matching drawing in the `ART` table in `scripts/build.py`. The `facts` are typed by hand, so check them when a project changes.

## Automation

- `update.yml` runs every Monday, on demand, and when `config/` or `scripts/` change on `main`. It commits only when the output differs. It uses the built-in token, so there are no secrets to add. If pushes are refused, allow "Read and write permissions" under Settings, Actions, General.
- `validate.yml` checks pull requests with read-only access.

## Limits

- Fonts are cut down to basic Latin letters, digits and a few symbols. Other characters fall back to a system font.
- GitHub shows images only, so text inside the drawings cannot be selected. The plain-text section under the page covers that.
