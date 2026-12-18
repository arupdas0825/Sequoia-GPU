# Publish the Sequoia guide on Vercel

The [website](../website) is a static, bilingual photo guide. It includes a gallery, six screenshots of a sample shoot, installation instructions and the downloadable Codex skill. Visitors can read it on a phone and download the skill on their computer. No visitor photos are collected. The public site does not start a local process or run CUDA.

[Desktop preview](images/guide-desktop.jpg) · [বাংলা মোবাইল প্রিভিউ](images/guide-mobile-bn.jpg)

![Sequoia’s public guide with the Download skill and Explore guide buttons](images/guide-desktop.jpg)

## Deploy from GitHub

1. Open [Vercel New Project](https://vercel.com/new) and import **arupdas0825/Sequoia-GPU**.
2. Set **Root Directory** to **website**. Keep **Include source files outside of the Root Directory** off if shown.
3. Choose **Other** as the framework. Leave the install command, build command and output directory at their defaults. No environment variables or API keys are required.
4. Click **Deploy**. Open the production URL in a private window to verify that visitors can access it. Share the production domain shown under **Settings → Domains**.

Use only the website directory as the Vercel root. The local Python service is single-user software with access to private projects. Keep it on 127.0.0.1.

### বাংলা নির্দেশনা

[Vercel](https://vercel.com/new) থেকে GitHub-এর **Sequoia-GPU** ইমপোর্ট করুন। **Root Directory** হিসেবে `website` বেছে নিন। **Framework Preset** হবে **Other**। বাকি সেটিংস আগের মতো রেখে **Deploy** চাপুন। কাজ শেষ হলে প্রোডাকশন লিংকটি প্রাইভেট উইন্ডোতে খুলে ডাউনলোড পরীক্ষা করুন। তারপর লিংক শেয়ার করুন।

## Check a release

- Open the page at a mobile and a desktop width. Toggle বাংলা, reload, switch back to English and confirm the language persists.
- Open a screenshot, try both platform options and verify the copied prompt. Download the skill and its checksum. From the download folder use `sha256sum -c sequoia.zip.sha256` on Linux, `shasum -a 256 -c sequoia.zip.sha256` on macOS, or compare `Get-FileHash .\sequoia.zip` with the checksum on Windows.
- For local verification run `python -m http.server 8097 --bind 127.0.0.1 --directory website` from the repository root. Open <http://127.0.0.1:8097>. To run the browser checks in another terminal, install Playwright with `python -m pip install playwright`, run `python -m playwright install chromium`, then run `python scripts/guide_test.py`. The test also applies the content security policy from the Vercel config.

## Refresh the skill download

After changes to the app or skill, rebuild from a clean checkout with Python 3.12 and Node.js 22.12 or later.

```sh
npm --prefix frontend ci
npm --prefix frontend run build
python scripts/package_skill.py
```

The packager copies the skill instructions, launcher, backend, CUDA sources, prebuilt interface and licenses into a single folder in the ZIP. It skips the development environment, local database, preview files and compiled GPU libraries. Commit the ZIP and its SHA-256 file together with their source changes. Vercel serves those files directly.

The demo images come from [Unsplash](../website/assets/credits.txt). The fonts and icons are served locally with their [licenses](../website/assets/fonts).
