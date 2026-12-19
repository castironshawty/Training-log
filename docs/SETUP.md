# Put Training log on your phone as a web app

About 15 minutes, all free. You need a GitHub account and the "Workout Log" Google Sheet.

## 1. Host it on GitHub Pages

1. Create a GitHub repo (private is fine if your plan supports Pages on private repos, otherwise public, see the note on the Sheet ID in the README).
2. Upload everything in this folder to the repo's main branch.
3. Repo Settings, Pages, "Deploy from a branch", branch `main`, folder `/ (root)`, Save.
4. After a minute the app is live at `https://<you>.github.io/<repo>/`.
5. On your phone, open that link, then Share (iPhone) or the menu (Android) and choose "Add to Home Screen".

## 2. Connect your Google Sheet

1. Open your "Workout Log" sheet. Extensions, Apps Script.
2. Replace the contents of `Code.gs` with `apps-script/Code.gs` from this repo.
3. Change `SECRET` on the first line to a long random string. Save.
4. Deploy, New deployment, type "Web app". Execute as: **Me**. Who has access: **Anyone**. Deploy and approve the permissions prompt.
5. Copy the Web app URL (ends in `/exec`).
6. In the app, scroll to the bottom of Train, open "Sheet sync and backup", paste the URL and the same secret, tap Save, then Test connection.
7. Tap "Import history from Sheet" once. Your past sessions load, so the generator, recovery map and charts start from your real numbers.

From then on, "Finish and send to Sheet" appends the session through the script. Each session is written once, so tapping Retry never duplicates rows.

## Things to know

- Your log is stored in the phone's browser. Use "Export backup" now and then, because clearing site data deletes it. "Restore backup" loads it back.
- The Apps Script link plus secret is the only thing protecting write access to your Sheet through that URL. Don't share either.
- If you edit the app, change `CACHE` in `sw.js` (for example `trainlog-v2`) so phones pick up the new version.
- Changing a lift's name in `LIB` breaks importing old rows for it, because the Sheet stores names.

## New phone (or reinstalled icon)

Fastest: on the old phone, open "Sheet sync and backup" and tap **Copy setup link**. Paste it into a private note. On the new phone, open that link in the browser, then Add to Home Screen. The app fills in the Apps Script link and secret and imports your history from the Sheet by itself. The link also carries your Plan tab settings (days per week and equipment), so those come across too.

Without the setup link: open the app, paste the Apps Script link and secret, Save, then tap "Import history from Sheet". The app also imports automatically whenever it opens empty and a link is saved.

The setup link contains your secret. Anyone who has it can add rows to your Sheet, so keep it private. The secret sits after the `#` in the link, which is never sent to the web host.


## After an update

Upload the new `index.html` and `sw.js` to the repo (Add file, Upload files, Commit changes). Open the app twice on your phone: the first open shows the old version while the new one downloads, the second shows the new one. Your logs and settings stay on the device.
