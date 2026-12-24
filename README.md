# US Stocks and ETFs list

## GitHub (once)
1. Create a **public** repository named `us-stocks`.
2. Upload `scripts/fetch.py`, `index.html` and `README.md`, keeping the folder structure.
3. Add file > Create new file, name it `.github/workflows/update.yml`, paste in that file's content.
4. Actions tab > Daily US stock list > Run workflow. A `data.json` file should appear.

## Hostinger (once)
1. In `index.html`, replace `YOUR_USERNAME` with your GitHub username.
2. hPanel > File Manager > `public_html` > upload `index.html`.
   If the site already has a home page, rename this file to `us-stocks.html` first.

The page reads the latest data.json from GitHub, so no daily upload is needed.

## Notes
- The workflow runs daily at about 7:00 AM IST (GitHub may start it late).
- GitHub can disable schedules in a public repo after 60 days without activity; check the Actions tab if the date stops changing.
- Prices are the latest close, from Nasdaq's screener (an unofficial API that can change or block requests).
- Company info comes from Yahoo Finance through `yfinance` (also unofficial). It fills 600 symbols per run, largest first, so full coverage takes about 3 weeks. Entries refresh after 90 days. Run the workflow by hand to speed it up.
- Click a symbol on the page to see its company info.
