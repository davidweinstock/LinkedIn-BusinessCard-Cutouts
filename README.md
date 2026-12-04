# LinkedIn Business Card Stickers for Recruiters

Free sticker sets for the back of your LinkedIn business card, made for TA, recruiting and RecOps people. Built by Advantage Talent Advisors (ATA) in Nashville.

![All sticker sets](preview.png)

![A finished card back for TA](preview-card.png)

![A finished card back for HR](preview-card-hr.png)

![A finished card back for Sales](preview-card-sales.png)

![Every finish on the generic set](preview-finishes.png)

## The sets

| Set | Stickers |
|---|---|
| `hr` | Employee Handbook v12_FINAL, Open Enrollment Survivor, Org chart, Per my last email |
| `sales` | Closed Won gong, Quota 112%, End of Q4 calendar, Cold Call |
| `generic` | Phone Screen, Req #4471 mug, Candidate Ghosted Post-it, HIRED! stamp, Leaky Pipeline |
| `ata` | ATA monogram, ATA logo, Free Career Site Audit seal |
| `promptmates` | PM tile, PromptMates wordmark, AI Recruiting Builders |
| `recfest-usa` | RecFest Nashville badge (Oct 6-7 2027), tent |
| `recfest-uk` | RecFest Knebworth badge (8 July 2027), tent |
| `recops-con` | RecOps Con badge |
| `fraud-squad` | Fraud Squad badge, Fraud Squad mark |

Every sticker comes in four finishes, each in its own folder inside the set. All four have been tested in the LinkedIn app.

| Finish | Folder | What it looks like |
|---|---|---|
| Cut-out | `cutout/` | The object on plain white. LinkedIn adds its own white border. Tested, and the safest pick. |
| Bubble | `bubble/` | The art inside a speech bubble in the set's brand color. Tested: LinkedIn keeps the tail. |
| Patch | `patch/` | An embroidered patch with a stitched edge. Tested: LinkedIn keeps it as one clean sticker. |
| Holo | `holo/` | A holographic foil sheen over the art. Tested: the sheen survives the cut-out. |

Each set's `preview.png` shows every sticker in every finish.

## Add a sticker to your LinkedIn card

[LinkedIn Business Card](https://members.linkedin.com/business-card) is mobile only, in English, on the latest app (iOS 9.1.588+, Android 4.1.1271+). People share it from their profile, lock screen or Apple Wallet, so your stickers show up right when someone asks to connect.

1. Save the PNG you want to your phone's photos. On GitHub, open the file, tap **Download**, then save the image.
2. In the LinkedIn app, open your business card and tap the pencil to edit it.
3. Tap the sticker button. It's the last icon in the bottom toolbar.
4. Under **Cut-outs**, tap **+** and pick the image from your photos.
5. Drag and resize the sticker on the card, then tap **Save**.

### Turn on card swapping

Do this once. Turn it on and anyone whose card you scan gets yours back automatically. Neither of you has to share twice.

1. Open your business card in the LinkedIn app.
2. Tap **···** at the top right to open **Sharing settings**.
3. Switch on **Swap cards when you scan**.

People you share with can store your card. To pull it back from everyone at once, use **Remove your card from everyone's collections** on the same screen.

Tips:

- Use two to four stickers. A full card gets busy and nothing reads.
- Don't upload art that already has a white border. LinkedIn adds its own, and you'll get a doubled, lumpy edge.
- People see your card when you're meeting and connecting. Pick stickers that say who you are and what you're part of.
- Only use a conference sticker if you're actually going to or speaking at that event.

## Build them yourself

You need Node with Playwright and Python 3.

```bash
npm install
pip install -r requirements.txt
npm run build
```

`scripts/render.js` renders every drawn sticker in `templates/*.html` to `build/raw/`. `scripts/build.py` composes the logo stickers from `brand-assets/`, then exports every set into `sets/`.

To add a sticker, draw it as a `<div class="s" id="your-sticker">` holding a 900x900 SVG in a template, or add a logo sticker in `logo_stickers()`. Then list it under a set in `SETS` in `scripts/build.py`. [`skills/card-back-stickers/SKILL.md`](skills/card-back-stickers/SKILL.md) has the full rules.

## Make your own card back

Use the Claude skill in [`skills/card-back-stickers/`](skills/card-back-stickers/SKILL.md). It starts with your company logo, adds a role sticker, a personal sticker and an optional community sticker, and then shows you the finished card back before you upload anything.

The two scripts behind it also work on their own:

```bash
# company logo from a website or a file -> stickers in every finish
python3 scripts/logo_intake.py https://yourcompany.com --name yourco --set me

# a photo of your mug, dog or bike -> sticker (needs: pip install "rembg[cpu]")
python3 scripts/photo_cutout.py my-dog.jpg --name dog --set me

# preview the back of your card with up to four stickers
python3 scripts/card_preview.py --color "#0b3a6e" --out my-card.png yourco-logo phone-screen candidate-ghosted
```

`logo_intake.py` pulls from Brandfetch first if you set `BRANDFETCH_CLIENT_ID` (you get one from a free Brandfetch developer account). Otherwise it reads the logo off the website. Always check the logo it picks, because sites sometimes put a parent company or sponsor logo first.

## Repo layout

```
brand-assets/    source logos
templates/       drawn stickers (SVG in HTML)
scripts/         render.js, build.py, logo_intake.py, photo_cutout.py, card_preview.py
sets/<set>/      cutout/, bubble/, patch/, holo/, preview.png
skills/card-back-stickers/
  SKILL.md       the card-back interview and rules
  packs/         role packs: TA/recruiting, HR/People, Sales, plus a template
  communities.md conference and group logos, with sources
```

## Brand assets

The RecFest, RecOps Con, Fraud Squad and PromptMates names and logos belong to their owners. They're here so members and attendees can show they're part of those communities. They aren't endorsements, and they aren't licensed for any other use. If you own one of these brands and want it changed or removed, open an issue.

The code is MIT licensed. The ATA stickers and the generic set are free to use.
