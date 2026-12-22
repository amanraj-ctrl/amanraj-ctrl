# Setup

Python 3.9 or newer. No packages to install.

| Command | What it does |
|---|---|
| `GITHUB_TOKEN=$(gh auth token) python3 scripts/fetch_data.py` | Downloads public data and the avatar into `data/` |
| `python3 scripts/build.py` | Draws `assets/*.svg` and writes `README.md` |
| `python3 scripts/validate.py --links` | Checks the SVGs and every link |

`README.md` and `assets/` are generated. Edit `config/profile.json` (words, links, projects, tools) or `scripts/build.py` (drawings), then build again.

## Portrait

The frame shows the account's GitHub avatar. While that is GitHub's default pattern, the pattern is embroidered in the hoop. Once a photo is uploaded to GitHub, the next update shows the photo, unedited. To use a different picture, put a square JPEG or PNG of about 400 px in the repository and set `"portrait": "path/to/photo.jpg"`.

## Projects

Each project needs an `id`, a 760 px wide screenshot at `data/shots/<id>.jpg`, and optionally a 230 px wide phone one at `data/shots/<id>-phone.jpg`. Without a screenshot, the EVA drawing is used. Set `repo` to `null` when there is no public repository. The `facts` are typed by hand, so check them when a project changes.

## Contributions

The page shows the number any visitor sees. To count private work too, turn on "Private contributions" in the Contribution settings menu above the graph on your profile. The next update picks it up.

## Automation

- `update.yml` runs every Monday, on demand, and when `config/` or `scripts/` change on `main`. It commits only when the output differs. It uses the built-in token, so there are no secrets to add. If pushes are refused, allow "Read and write permissions" under Settings, Actions, General.
- `validate.yml` checks pull requests with read-only access.

## Limits

- Fonts are cut down to basic Latin letters, digits and a few symbols. Other characters fall back to a system font.
- GitHub shows images only, so text inside the drawings cannot be selected. The plain-text section under the page covers that.
