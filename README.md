The website of Old Castle Fansubs, https://oldcastle.moe.

Development: `just dev` (migrates `app/db.sqlite3` and serves on
localhost:8000)
Test: `just test`

## Releases

A release is scheduled by its date: `manage.py add_release` (which
`release` in the tools repository runs) stores it with its torrent, and
the site shows it from its release date on, as it does news from their
publication date. Moving a release or calling it off is a matter of its
date in the admin, or deleting it there before then.

On nebula, `oldcastle-publish.timer` runs `manage.py publish_due` every
minute, which posts each release that has come out to nyaa.si as the
account in `/srv/oldcastle/release.env`. The units are in `deploy/`;
install them with

    sudo install -m 644 deploy/oldcastle-publish.* /etc/systemd/system/
    sudo systemctl daemon-reload
    sudo systemctl enable --now oldcastle-publish.timer

and follow them with `journalctl -u oldcastle-publish`.
