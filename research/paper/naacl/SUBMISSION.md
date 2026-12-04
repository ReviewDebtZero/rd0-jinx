# NAACL 2027 System Demonstrations — submission package

| Item | File / value |
|---|---|
| Title | Jinx: Explainable Duplicate Warnings for Pull Requests from Coding Agents |
| Paper PDF | `research/paper/naacl/main.pdf` (ACL format, 7 pages: 5 main + limitations/ethics + references) |
| Abstract (paste into OpenReview) | `research/paper/naacl/abstract.txt` |
| Demo video (≤2:30) | `research/paper/naacl/jinx_demo_final.mp4` (2:28, 1920×1080, H.264/AAC, presenter narration, captions burned in) |
| Video link | https://drive.google.com/file/d/1tmFgqIymPChamtY_97sn7B7a9pKOZYUo/view (Google Drive, anyone with the link can view; also in the paper's Availability paragraph and the README) |
| Video, permanent copy | https://github.com/ReviewDebtZero/rd0-jinx/blob/main/research/paper/naacl/jinx_demo_final.mp4 |
| Code | https://github.com/ReviewDebtZero/rd0-jinx (MIT) |
| Package | `pip install rd0-jinx` — https://pypi.org/project/rd0-jinx/ (v0.1.3) |
| Archive | DOI 10.5281/zenodo.24715749 (v0.1.3) |
| Action reference | `ReviewDebtZero/rd0-jinx@v0.1.3` |

## Authors (submission order)

| Author | Email | OpenReview |
|---|---|---|
| Harshul Jain | harshuljain1393@gmail.com | `~Harshul_Jain1` |
| Saurabh Yergattikar | saurabh.ssy@gmail.com | `~Saurabh_Yergattikar1` |
| Tanya Sah | tanyasah20@gmail.com | `~Tanya_Sah1` |
| Parv Khatri | khatriparv@gmail.com | `~Parv_Khatri1` |

Confirm each ID resolves at `https://openreview.net/profile?id=<ID>` while signed in; a wrong ID silently creates a different co-author.

## Steps

1. If the video changes, re-upload it to the same Drive file so the link stays valid.
2. On OpenReview, create the submission: title, `abstract.txt`, authors above, `main.pdf`, video link, code link.
3. Check the venue's anonymity policy before submitting; the PDF is currently camera-ready style with author names and emails. If the track is anonymous, rebuild with the anonymous option first.

## Reproducing the artifacts

- Paper: `cd research/paper/naacl && latexmk -pdf -interaction=nonstopmode main.tex`
- Numbers: `research/paper/scripts/make_paper_tables.py` writes `research/paper/generated/numbers*.tex`
- Video: `python research/paper/naacl/video/build_video.py --voice research/paper/naacl/video/human`
- Demo recorded live on this repository: issues #49/#50, PRs #51/#52; raw output in `video/live_demo/`
