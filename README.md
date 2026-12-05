# Pinterest Menu

Pinterest Menu is a desktop tool that lets you find and download Pinterest images from a simple interface. Describe a style or paste a Pinterest link, preview the images, pick the ones you like, and download them.

Everything is in a single program: searching, downloading, session management and settings.

## Features

- **Two ways to search**
  - **Describe a style** (e.g. "cozy bedroom, beige tones, warm light"). With an optional AI key, your description is turned into several varied searches for better results.
  - **Paste a Pinterest link** (`pinterest.com/...` or `pin.it/...`).
- **Preview and select**: browse the results in a grid, zoom on any image, then select all, none, or invert the selection.
- **Choose how many images** you want (1 to 1000).
- **Clean downloads**: duplicates are skipped, advertising pins are ignored, and images are saved in the best quality available.
- **Organized folders**: every download goes into a new folder (`1st`, `2nd`, `3rd`...). Old folders are never deleted.
- **Pinterest session manager** built in (log in, test, import, delete).
- **Automatic updates** from GitHub Releases.

## Installation

1. Go to the [Releases](https://github.com/realqor/Pinterest-Auto-Downloader-v1/releases) page.
2. Download **Pinterest-Menu.exe**.
3. Put it in a folder where you can write files (Desktop, Documents...), **not** in `Program Files`.
4. Run it. No installation is required.

**Requirement:** Microsoft Edge or Google Chrome must be installed on your PC.

> Some antivirus programs may flag packaged `.exe` files by mistake. This is a common false positive with this kind of program.

## Usage

### 1. Log in to Pinterest (recommended)

Without an account, Pinterest only shows a limited number of images (around 25). To get more:

1. Open the **Session** tab and click **Log in / renew**.
2. A browser window opens on Pinterest. Log in normally.
3. Come back to Pinterest Menu and click **I'm done**.

Your session is saved locally in `pinterest_session.json`. Your password is never asked for or stored by the program.

### 2. Search

1. Open the **Search** tab.
2. Choose **Describe a style** or **Paste a link**.
3. Pick the number of images and click **Search**.
4. Select the images you want and click **Download**.

The number of images found depends on what Pinterest makes available, its restrictions, and your session status.

### 3. Settings

- **AI search (optional)**: add an Anthropic API key to improve searches by description. Without a key, your description is searched as it is.
- **Show the browser** during searches (useful if Pinterest blocks or asks for a check).
- **Output folder**: open the folder where your downloads are saved.
- **Updates**: check for updates manually or turn off the check at startup.

## Updates

When a new version is published on GitHub, Pinterest Menu shows a banner with a **Update** button. One click downloads the new version, installs it and restarts the program.

- Updates are only downloaded from GitHub.
- If an update fails, your current version keeps working.
- If you have an older version without the updater, download the latest release once. After that, updates are automatic.

## Files created next to the program

| File / folder | Purpose |
| --- | --- |
| `pinterest_session.json` | Your saved Pinterest session (**confidential**) |
| `anthropic_api_key.txt` | Your AI key, if you added one (**confidential**) |
| `pinterest_studio.json` | Your settings |
| `1st`, `2nd`, `3rd`... | Your downloaded images |

## Security and Privacy

The session file and the API key file give access to your accounts and must be treated as private.

- Never share these files, send them to someone, or upload them to a public repository.
- If you use Git, add them to your `.gitignore`:

  ```
  pinterest_session.json
  anthropic_api_key.txt
  ```

- The API key is stored as plain text on your computer. Delete it from the Settings tab if you no longer want it saved.
- Delete the session from the **Session** tab when you no longer want to keep it.

Everything runs locally on your computer. The program only contacts Pinterest, GitHub (for updates) and, if you added a key, the Anthropic API (for AI search).

## Running from source (advanced)

```
pip install playwright
python -m playwright install chromium
python Pinterest-Menu.py
```

To build the `.exe`:

```
pip install pyinstaller
pyinstaller --onefile --noconsole --clean --name Pinterest-Menu --collect-all playwright Pinterest-Menu.py
```

## Important Information

- A Pinterest session may expire. If so, renew it from the **Session** tab.
- The tool depends on Pinterest and may stop working if Pinterest changes its website.
- Some content may be private, unavailable or restricted.
- Use this tool in accordance with Pinterest's Terms of Service, copyright laws and the rights of content creators.
