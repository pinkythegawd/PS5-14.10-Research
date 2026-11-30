Place per-title cheat databases here as <TITLE_ID>.json, e.g. CUSA12345.json:

{
  "title": "CUSA12345",
  "version": "1.00",
  "entries": [
    {"name": "Infinite Health", "addr": "0x0000000000000000",
     "type": "i32", "value": 999, "freeze": true}
  ]
}

The zetaHEN daemon pulls http://<host-ip>/zeta/cheatdb/<TITLE_ID>.json
automatically when a game with a DB entry launches (profiles auto-trainer).
Community-submitted DBs from the Discord go in this folder.
